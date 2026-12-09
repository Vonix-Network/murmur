# Ingest precedence, shadowing, and integrity gates

Runnable depth for the ingest contract in SKILL.md. Everything here was executed against a
live Postgres corpus (one table per pack corpus, `tenant_id` + `pack_slug` on every row).

## 1. Discover the real conflict keys — never guess them

The unique index defines what "the same fact" means per table. Read it:

```sql
SELECT tablename, indexdef FROM pg_indexes
 WHERE tablename IN ('velt_mc_drops','velt_mc_tooltips','velt_mc_guidebook','velt_mc_curios',
                     'velt_mc_quests','velt_mc_tags','velt_mc_spawns','velt_mc_advancements',
                     'velt_mc_config','velt_mc_changes')
   AND indexdef ILIKE '%unique%' ORDER BY tablename;
```

Mirror those exact expressions in the loader's upsert. Note that several are COALESCE'd
(`coalesce(source_id,'')`, `coalesce(page,-1)`) because NULLs are not equal in a unique
index — a loader that compares raw columns misses every nullable key.

## 2. Add the layer rank

```sql
ALTER TABLE <t> ADD COLUMN IF NOT EXISTS layer_rank integer NOT NULL DEFAULT 1;
UPDATE <t> SET layer_rank = CASE
    WHEN lower(coalesce(<stage_col>,'')) LIKE '%kubejs%'   THEN 3
    WHEN lower(coalesce(<stage_col>,'')) LIKE '%datapack%' THEN 2
    ELSE 1 END
 WHERE layer_rank IS DISTINCT FROM ( ...same CASE... );
```

`<stage_col>` is whatever records provenance per corpus: a `jar` column for jar-sourced
tables, `source_file` for quests/curios/spawns, `file` for config/kubejs changes. Ranks:
**kubejs 3 > datapack 2 > jar 1** — this is the runtime load order, last wins.

## 3. Shadow after insert, then verify idempotency

The loader's order for a ranked table is: `COPY` to staging → `INSERT … ON CONFLICT DO
NOTHING` → **then** delete shadowed target rows.

```sql
-- per-key shadowing
DELETE FROM <t> t USING <staging> s
 WHERE <key match: t.k = s.k AND …>
   AND s.layer_rank > t.layer_rank;

-- loot tables shadow WHOLE-TABLE: an override replaces the table, it does not merge
DELETE FROM velt_mc_drops t
 USING (SELECT table_id, max(layer_rank) AS r FROM <staging> GROUP BY 1) s
 WHERE t.table_id = s.table_id AND t.layer_rank < s.r;
```

Deleting before the insert is a self-defeating bug: the same load re-inserts what was just
removed. Measured — 3,068 shadowed rows came back and 4 loot tables ended up holding both
layers.

Verification (all three must be true):

```sql
-- a) rank distribution is plausible, not all-1
SELECT count(*) FILTER (WHERE layer_rank=3) AS kubejs,
       count(*) FILTER (WHERE layer_rank=1) AS jar FROM <t> WHERE pack_slug='<pack>';
-- b) no table holds two layers
SELECT count(*) FROM (SELECT table_id FROM velt_mc_drops WHERE pack_slug='<pack>'
   GROUP BY 1 HAVING count(*) FILTER (WHERE layer_rank=3)>0
                 AND count(*) FILTER (WHERE layer_rank=1)>0) x;   -- must be 0
-- c) reload the same file twice; the row count must not move
```

## 4. Referential-integrity gate

Cheap, exhaustive, and it catches the whole silent-drop class in seconds:

```sql
WITH refs AS (
  SELECT lower(item_id) AS id FROM <drops>  WHERE pack_slug='<pack>' AND item_id IS NOT NULL
  UNION SELECT lower(item_id) FROM <quests> WHERE pack_slug='<pack>' AND item_id IS NOT NULL
  UNION SELECT lower(item_id) FROM <curios> WHERE pack_slug='<pack>' AND item_id IS NOT NULL
  UNION SELECT lower(registry_id) FROM <tooltips> WHERE pack_slug='<pack>' AND registry_id IS NOT NULL
), missing AS (
  SELECT DISTINCT r.id FROM refs r
   WHERE r.id NOT IN (SELECT lower(registry_id) FROM <items> WHERE pack_slug='<pack>'))
SELECT 'distinct missing: '||count(*)
    ||' | vanilla: '||count(*) FILTER (WHERE id LIKE 'minecraft:%')
    ||' | modded: '||count(*) FILTER (WHERE id NOT LIKE 'minecraft:%')
  FROM missing;
```

Read the result before acting on it. A large vanilla share means the **item registry is
incomplete**, not that the other corpora are dirty: server packs do not ship
`assets/minecraft/lang`, and vanilla items appear in loot and quests whether or not a recipe
row ever registered them.

Backfill (never delete the referencing rows):

```sql
INSERT INTO <items> (tenant_id, pack_slug, modid, registry_id, kind, display_name, lang_name, search_text)
SELECT '<tenant>', '<pack>', split_part(m.id,':',1), m.id, 'item',
       coalesce(<lang name for m.id>, initcap(replace(split_part(m.id,':',2),'_',' '))),
       <lang name for m.id>,
       initcap(replace(split_part(m.id,':',2),'_',' '))||' '||m.id
  FROM missing m
ON CONFLICT DO NOTHING;
```

Then re-run the gate — every corpus must report 0 — and probe the retrieval tool with two of
the backfilled ids to confirm `sources`/`quest_refs` now populate. An item row that exists
but carries no sources is the failure mode the gate is designed to catch.

## 5. Presentation cleanup that belongs in SQL, not in the prompt

- Quest titles carry MiniMessage formatting for the in-game book. Strip it where the title
  is selected: `regexp_replace(quest_title, '<[^>]*>', '', 'g')`. Do this in every query
  that returns a title — the quest tool and the item-search facet are separate code paths
  and both leak independently.
- Derived display names (`initcap(replace(path,'_',' '))`) are acceptable for backfilled ids
  but mark them as derived somewhere; do not let a derived name outrank a lang-file name
  later.

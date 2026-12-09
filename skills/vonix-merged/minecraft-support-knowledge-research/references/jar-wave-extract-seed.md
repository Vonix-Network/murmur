# Jar-wave extract → seed (2026-07-09)

Authoritative live-jar path for scaling VeltSupport/Nyx KB with verified mod items, sample recipes, and worldgen lists.

## Why this exists

Web scrape / stub markdown cannot answer "how do I craft X" reliably. Operator directive: jars exist for all modpacks; **borrow in waves**, inspect, **cleanup local copies** after seed. Prefer local staging/volumes when present.

## Scripts

All under `/opt/veltsupport/scripts/`:

- `extract_mods.py` — stdlib zip/json; writes `/tmp/extract/mods.json`
- `gen_seed.py` — pack-aware SQL seed (wiki + FAQ)
- `wave_borrow_extract.py` — pterolib multi-wave download → extract → seed → rmtree local
- `export_llm_wiki.py` — approved `velt_wiki_articles` → Hermes llm-wiki markdown (`/opt/veltsupport/wiki`)

## Schema (do not re-discover the hard way)

### `velt_wiki_articles`
`tenant_id, slug, title, body_markdown, related_mc_server_id, status, version, created_at, updated_at, updated_by`  
- Unique: `(tenant_id, slug)`  
- **No `is_public`** — public via `status='approved'`  
- UPSERT: `ON CONFLICT (tenant_id, slug) DO UPDATE SET ... version=version+1`

### `velt_faq_entries`
`tenant_id, category, question, answer, tags, search_keywords, is_public, created_at, updated_at, updated_by`  
- **No unique on question** → `WHERE NOT EXISTS`  
- **No `needs_research` / `status`** → use `tags` array

## Sanctioned jar acquisition (operator directive)

Only these three routes may be used to obtain pack jars:

1. **Operator provides the server pack archive** — most accurate, because it is the exact
   served version. Precedent: Linggango KB was built from a local
   `linggangoserverpack-slim-6.6.5b4` download.
2. **Panel SFTP** download.
3. **Panel API script** download — the `wave_borrow_extract.py` / `pterolib` lane described
   below (`servers/{sid}/files/download` → signed URL → plain HTTP GET to disk).

**Do not declare jars unobtainable from the MCP capability list.** That list exposes no
bulk-download tool and reports `sftp.configured:false` plus `archive_sftp_rsync` unsupported,
which invites the false conclusion that the panel cannot supply jars. The API-script lane
needs neither, and `read_server_file` being UTF-8-bounded is irrelevant because jars are
fetched whole through a signed URL rather than read through the file API. Check the
pterolib lane before reporting a blocker — verified 2026-10-18 after an incorrect
"panels can't hand me 640 jars" claim.

## Pack inventory sources (example snapshot)

| Pack | Source | Notes |
|------|--------|-------|
| HTTYD / Isle of Berk | `/root/DEV/berk-staging/mods` | also live panel short id `a0b7f085` |
| Linggango | `/root/staging/lingg-6.5/mods` | |
| Stoneblock 4 | `/root/staging/ftb-stoneblock-4-1.16.0/server/mods` | |
| FTB Architects Exodus | `/root/staging/ftb-architects-exodus/server/mods` | reference-only AGENTS.md may exist |
| Liminal / Backrooms | volume under `/var/lib/pterodactyl/volumes/*/mods` | fingerprint motd |
| Sunlit Cobblemon | local volume with Cobblemon jars | |
| Better MC 5 | remote ptero short `58bc95ef` | wave download |
| OtherWorld [DND] | remote ptero short `bbd71a5e` | wave download |
| Cobblemon Journeys | remote ptero short `fd02e4d8` | may share Sunlit mc_servers id if no dedicated row |

Map ptero short ids → `mc_servers.id` via `sudo -u postgres psql -d venary_beta -c "SELECT id,name FROM mc_servers"`.

## pterolib / panel quirks

- `discover_panels()` from mcp_servers config; env loaded from Hermes `.env` without printing secrets.
- List servers: `api_get(panel, "", params={"per_page":100})` — path `servers` 404s on these panels.
- List mods: `api_get(panel, f"servers/{sid}/files/list", params={"directory":"/mods"})`
- Download: `api_get(panel, f"servers/{sid}/files/download", params={"file": f"/mods/{name}"})` → signed URL → HTTP GET body to disk.
- MCP `list_files` / `get_file_download_url` also work with **short** server ids (`a0b7f085`), not only full UUIDs.
- Wave defaults that worked: `--wave-size 30-40 --workers 6-8`; multi-GB packs need long timeouts (or background).

## mods.toml parser pitfalls

- Only exact line `[[mods]]` opens a mod block. `[[dependencies.modid]]` lines also start with `[[` and contain `modId=` — must set `in_mods=False` for any other `[[...]]`.
- Strip trailing `# comments` outside quoted strings.
- Multi-line `description='''...'''` must accumulate until closing `'''`.
- `${file.jarVersion}` → `Implementation-Version` in `META-INF/MANIFEST.MF`.
- Ignore captured modId in `{minecraft,forge,fml,javafml}`.

## Cleanup contract

| Allowed | Forbidden |
|---------|-----------|
| `rm -rf /tmp/borrow/<pack>` after seed | Deleting jars under remote `/mods` |
| Drop local wave copies | Mutating live player state / packs for "testing" |

## Post-seed dual export

After SQL seed succeeds:

```bash
python3 /opt/veltsupport/scripts/export_llm_wiki.py
chown -R veltsupport:veltsupport /opt/veltsupport/wiki
```

Bot answers still use Postgres FTS immediately; markdown export is for Hermes `llm-wiki` / Obsidian / optional AnythingLLM ingest. See `references/agent-wiki-and-web-stack.md`.

## Item/recipe/worldgen INDEX (separate from wiki+FAQ seed)

`gen_seed.py` (run by `wave_borrow_extract.py`) seeds **wiki + FAQ only**. The lookup
tables `velt_mc_items` / `velt_mc_recipes` / `velt_mc_worldgen` are populated
**separately** by `build_item_recipe_index.py --pack <key>` (PACKS dict maps key→dirs/slug/name).

- These index tables key on **`pack_slug`/`pack_name`**, NOT server UUID.
- After a wave-borrow with `--keep-local`, add the pack to the PACKS dict pointing at
  `/tmp/borrow/<pack-slug>`, then run `build_item_recipe_index.py --pack <key>`.

### LOADER pitfall (system python has no psycopg2 AND no pip under PEP 668)
The inline `LOADER` in `build_item_recipe_index.py` tries `pip install psycopg2-binary`
→ fails ("No module named pip") → "load failed" AFTER the extract JSON is already written
to `/opt/veltsupport/research/generated/extracts/<pack>-full.json`. Fixed 2026-07-11:
`load_payload()` now falls back to dollar-quoted SQL via peer `psql -f` (`_emit_payload_sql`).
Standalone equivalent: `load_index_psql.py <extract-full.json> <pack_slug> "<pack_name>"`.
So a "load failed" run is recoverable — just run the psql loader on the written JSON.

### NeoForge 1.21 recipe dir (SB4/BMC5)
1.21 packs store recipes in **singular** `data/<ns>/recipe/`; older packs use plural
`recipes/`. `extract_mods.py` regex must be `data/[^/]+/recipes?/.+\.json$`. Symptom of
the bug: a pack with 30k+ items but ~19 recipes. HTTYD (1.18) correctly uses plural.

## VERIFY THE RIGHT DATA — join keys, not slug guesses (operator caution 2026-07-11)

Per-pack counts by **slug LIKE** are a TRAP and give false zeros:
- Wiki slugs are `mod-<modid>` (e.g. `mod-isleofberk`, `mod-better-mc-5-clumps`) — there is
  **no reliable pack-name prefix**. HTTYD mod pages have no `httyd-` prefix at all.
- ALWAYS count wiki coverage by the real FK: `related_mc_server_id = mc_servers.id`:
  ```sql
  SELECT s.name, count(w.id) FROM mc_servers s
  LEFT JOIN velt_wiki_articles w ON w.related_mc_server_id=s.id GROUP BY s.name;
  ```
- Index tables (items/recipes/worldgen) count by `pack_slug`/`pack_name` (their real key).
- Multi-subquery single-row `SELECT (SELECT count..),(SELECT count..)` can mis-align columns
  in tAc output — when a number looks wrong (e.g. wiki jumped 2772→3561), re-run each count
  as its OWN query. Authoritative: `SELECT count(*) FROM velt_wiki_articles` (+ GROUP BY status).

## Verification

```sql
-- pack bucket counts
SELECT left(slug, 20), count(*) FROM velt_wiki_articles
WHERE updated_by='jar-extract' GROUP BY 1 ORDER BY 2 DESC LIMIT 20;

-- FTS (bot path)
SELECT slug FROM velt_wiki_articles
WHERE to_tsvector('english', title||' '||body_markdown)
  @@ plainto_tsquery('english','limestone') LIMIT 5;
```

Then signed MCP battery (`scripts/mcp_verify.js`) with single-concept queries. Reindex embeddings optional.

## Follow-ups (not in v1 pipeline)

- Full shaped-recipe ingredient graphs (not just result + type sample)
- BookStack bulk import + nginx cutover from Wiki.js (content source = Postgres, not Wiki.js's thin mirror)
- AnythingLLM workspace ingest of `/opt/veltsupport/wiki`
- Content-mod-only deep pages vs overview for pure library jars

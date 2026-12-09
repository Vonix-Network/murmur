# Deep research for a Minecraft support agent (pack corpus playbook)

**When:** a support bot answers "what is this item / where does it drop / what quest needs
it / why can't I craft it" with hedging. The cause is almost never the model — it is that
the corpus holds NAMES, and names cannot answer a gameplay question. This playbook builds
the corpora that can, and states what each one is allowed to claim.

Measured on Linggango 6.6.5b4 (404 jars, 811 MB, Forge 1.20.1): question-to-answer time
went from hedging/45 s to a direct cited answer in 5-10 s once the corpora below existed.

## The coverage matrix — what each corpus can and cannot answer

| Player question | Corpus | Where it lives in the pack | Silent failure |
|---|---|---|---|
| what does this item DO | tooltips | `assets/<mod>/lang/en_us.json` keys `.tooltip*`, `.desc`, `.description`, `.info` | extractor emits whole jars' worth of nothing |
| how do I get X | loot tables | `data/<mod>/loot_tables/**` (entities/blocks/chests/gameplay) | absent ≠ unobtainable |
| which quest needs X | quests | `config/ftbquests/quests/**` (often ENCRYPTED — see ftb reference) | encrypted files read as "no quests" |
| what slot is it | curios | `data/curios/tags/items/<slot>.json` + `data/*/curios/slots/*.json` | tag file is the ONLY item→slot source |
| what changed in this pack | kubejs/datapack | `kubejs/data/**` recipe overrides, `removed` lists, loot modifiers | invisible: item exists, recipe does not |
| what are the real numbers | configs | `config/*.toml`, `defaultconfigs/*.toml` | proc chances are NOT in tooltips |
| where does this mob spawn | biome modifiers | `data/<mod>/forge/biome_modifier/*.json` | 23 mods declare spawns in Java only |
| is it in this pack at all | mods + lang map | `META-INF/mods.toml`, all `en_us.json` | pack-gated items missing from the registry |
| how do I progress | guidebooks | Patchouli `data/<mod>/patchouli_books/**` | page titles/body stay untranslated keys |

## Absence semantics (the rule that keeps the agent honest)

- `sources: null` means **"no drop is recorded in this pack"**, never "cannot be obtained".
  State which facets were checked (`sources`, `quest_refs`, `pack_changes`) in one line.
- A loot-table miss can be CORRECT. Ghost Steel Ingot was absent from all 15k tables by
  design: the item is registry-only (no drop code), its only recipe is 9↔1 block
  conversion, and its real status is creative-only. Absence was the answer, not a gap.
- Never let the model guess a mob drop because the item "looks like" a mob material.

## Extraction traps that produced wrong or empty corpora

1. **Tooltip keys carry a trailing line number**: `tooltip.<mod>.<slug>1`, `…<slug>4`. Any
   slug matcher must strip `[0-9]+$` or the entire item's tooltip stays unmapped (this is
   why an item's own description was "missing" while sitting in the table).
2. **Uneven lang coverage is invisible in row counts.** First pass emitted 11,508 rows, yet
   **104 of 288** lang-bearing jars contributed ZERO — whole families dropped, notably
   `enchantment.*.desc` (170 keys). Broaden the key filter and resolve display names, then
   recount per jar, not just in total.
3. **Unresolved lang keys look like prose.** 909/5,036 guidebook rows had a translation KEY
   as their body (`book.<mod>.entry.<x>.page.1`); 906 resolve from the same jar's lang file.
   Resolve at extract time and assert `text !~ '^[a-z0-9_]+\.[a-z0-9_.]+$'` afterwards.
   The pack-level form of this trap is worse: some packs ship the ENTIRE string table
   outside the server pack (client `overrides/kubejs/assets/*/lang/`), so 100% of keys are
   unresolved until that artifact is fetched — see `datapack-json-quest-engines.md`.
4. **Loot double-counting**: a table present as both a jar file and a `kubejs/data` override
   is emitted twice (163 tables / 3,141 phantom rows). The kubejs copy replaces the jar copy
   at runtime — dedupe on (table, item, weight) and prefer the override.
5. **Configs are where the numbers are.** 5,292 gameplay numbers across 1,913 files; proc
   chances are frequently absent from BOTH tooltip and config, in which case the honest
   answer is "chance-based, percentage not exposed" — never invent one.
6. **Java-only content is a real wall.** 23 mods (alexsmobs, cataclysm, goety,
   mowziesmobs…) declare spawn tables in code. Say so instead of fabricating.

## Ingestion discipline

- One table per corpus, each with a stored (`GENERATED`) `fts` column plus a trigram index;
  never `to_tsvector()` inline in a query — that is a seq scan (measured 20.1 s and
  20.8 s per lookup before indexing).
- Loader: `COPY` into a staging table → `INSERT … ON CONFLICT DO NOTHING` → report
  `parsed / bad / table_rows`. Idempotent by construction, safe to re-run after a fix.
- **Own the table as the APPLICATION role, not `postgres`.** New tables created by a
  superuser returned `permission denied` to the service and surfaced as HTTP 500. Every
  existing `velt_mc_*` table is owned by the app role (`venary`); match it.
- Pick the unique key by MEANING: a lang key is unique per pack as `(tenant, pack, key)`,
  not `(tenant, pack, registry_id, key)` — the latter lets a mapped and an unmapped row
  coexist and silently doubles rows.

## Serving the corpus to the model

- Fold facets into ONE already-allowed tool rather than adding tools: allowlists, trust
  gates and tool budgets all have to change for a new tool, and every extra tool costs a
  round trip. `vonix_item_search` gained `effects`, `curio_slot`, `sources`, `quest_refs`,
  `pack_changes` as correlated subqueries (16-29 ms per call, indexed).
- **But a corpus with NO tool at all is unreachable, and folding cannot fix that.** 5,963
  decrypted quest rows sat in a table while every exposed tool read items/recipes/wiki, so
  "list the quest chapters" was answered from prose with a hedge. Adding a tool is the
  correct move here, and it is a four-place delivery: handler, tool registry, per-tool flag
  (jsonb `tool_flags`), and the MODEL side (schema + allowlist). Restart both services and
  call it through the signed probe before believing it is live. Prefer one tool that answers
  both shapes (no args → index with counts; args → filtered rows) over one tool per question.
- **Document the fields in the tool SCHEMA.** Fields the model cannot see are fields it
  cannot use — a name-only description produced "the tooltip only says a chance" while the
  tooltip text was already in the response.
- Rank exact matches first. Without it, `wooden sword` returned a wooden DIE and
  `alexscaves:pearl` returned block variants; score `registry_id` exact, `display_name`
  exact, then normalized name, then FTS.
- Backfill identities the registry missed: items the pack gates or removes have no recipe
  row and therefore no item row (3,556 backfilled). Vanilla names need a fallback because
  `assets/minecraft/lang` does not ship in a server pack — derive titles from the pack's
  own kubejs references.
- Raise the tool-result cap when rows carry evidence (2,500 → 5,000 chars): too small and
  the cap severs the fact the answer needed, and the reply reads as a hedge.

## Verification that actually catches defects

Run an INDEPENDENT verifier per corpus (fresh context, reads jars itself, recounts). Each
of these was found only that way: uneven per-jar coverage, untranslated guidebook keys,
jar/override loot duplication, and two rows truncated mid-word at a 600-char limit. A
single-pass extractor self-reports success; only an independent recount finds the holes.

Verifier brief that works: recount from source into a NEW file, diff counts, spot-check a
seeded random sample against raw jar reads, then state a verdict plus the defects. Expect
`PASS-WITH-ISSUES` to be the normal outcome on a first pass, not `FAIL`.

## Cost discipline

Rounds, not search speed, dominate: same five questions, one provider used 68 tool calls
and another 53 — 23 % fewer for identical answers. Prefer a tool that returns all facets in
one call over one that requires a follow-up per facet.

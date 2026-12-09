# Item / recipe / worldgen index

Verified 2026-07-09 for Nyx industry-grade Q&A.

## Goal

Answer craft / obtain / find questions from **live jar data**, not freestyle lore.

## Tables

| Table | Purpose |
|-------|---------|
| `velt_mc_items` | registry_id, display_name, kind, modid, pack_slug |
| `velt_mc_recipes` | result + ingredients_text + ingredients_json + pattern/key |
| `velt_mc_worldgen` | structure/biome name hits from jar datapacks |

## Build

```bash
# HTTYD-only smoke
python3 /opt/veltsupport/scripts/build_item_recipe_index.py --pack httyd

# Prefer CSV load if psycopg2 unavailable:
# 1) extract → extracts/<pack>-full.json
# 2) build_payload + dedupe registry_id
# 3) \copy via sudo -u postgres psql
# 4) GRANT SELECT ON velt_mc_items, velt_mc_recipes, velt_mc_worldgen TO venary_beta;
```

### Payload pitfalls

- **Dedupe items** by `registry_id` before INSERT (unique constraint).
- **Result may be a dict** (`{"item": "mod:id"}`) — coerce to string.
- **Ingredients** may be tags (`#forge:ingots/iron`) — keep as text.
- NeoForge 1.21 packs may need extra recipe path globs if counts look absurdly low.

## MCP

Module: `/var/www/VenaryService/server/modules/velt-mcp/tools/items-recipes.js`  
Registry: `tools/index.js` with `requires_flag`.

```js
// CORRECT
const rows = await db.all(sql, params);
// WRONG — throws "db.query is not a function"
const rows = await db.query(sql, params);
```

Tools: `vonix_item_search`, `vonix_recipe_search`, `vonix_where_find`.

Enable flags:

```sql
UPDATE velt_mcp_config
SET tool_flags = tool_flags
  || '{"vonix_item_search": true, "vonix_recipe_search": true, "vonix_where_find": true}';
```

Also allowlist in:

- `hermes_home/plugins/trust-gate-public` `_DEFAULTS.allowed_tools` **and** any config override list (full replace)
- `hermes_home/plugins/vonix-minecraft` TOOLS tuples

## Smoke (HMAC)

Signed POST `/mcp/velt/tool/vonix_recipe_search` with body `{"query":"limestone","limit":2}`  
Expect ingredients containing calcite + quartz for HTTYD Archipelago limestone.

## Display names: never leave a raw id in `result_display`

Measured on the live table: **28,515 of 115,177 recipes (24.8%)** had
`result_display = result_id`, so a player reading an answer saw
`minecraft:dried_kelp` instead of "Dried Kelp". Extraction writes whatever the
recipe JSON names; it does not resolve a pretty name. Fix in two tiers, item name
first:

```sql
UPDATE velt_mc_recipes r
SET result_display = b.new_display
FROM (
  SELECT r.id,
         COALESCE(i.display_name,
                  initcap(replace(split_part(r.result_id, ':', 2), '_', ' ')),
                  initcap(replace(r.result_id, '_', ' ')),   -- bare id, no namespace
                  r.result_id) AS new_display
  FROM velt_mc_recipes r
  LEFT JOIN velt_mc_items i
         ON i.registry_id = r.result_id AND i.pack_slug = r.pack_slug
  WHERE r.result_display = r.result_id
) b
WHERE r.id = b.id AND b.new_display IS NOT NULL AND b.new_display <> r.result_id;
```

Four pitfalls, all found by read-back rather than by the update succeeding:

- **`split_part(x, ':', 2)` returns an EMPTY STRING, not NULL, for a bare id.** Ids
  like `bone`, `rotten_flesh`, `enchanted_book` carry no `minecraft:` namespace, so
  the split yields `''`, `COALESCE` accepts it as non-NULL, and the update BLANKS
  the display. Always put a whole-id humanise fallback BEFORE the raw id in the
  COALESCE chain.
- **Test for emptiness as well as NULL after the write.** A
  `count(*) FILTER (WHERE result_display IS NULL)` check reports 0 while rows are
  blank. Count `IS NULL OR = ''` together.
- Join on `registry_id` **and** `pack_slug`: one registry id exists in several packs
  and `display_name` is per-pack.
- Take a pre-image first (`CREATE TABLE _bak_... AS SELECT id, result_display ...
  WHERE result_display = result_id`) so the change reverses in one statement.

Verify through the bot's own tool, not only the table: call `vonix_recipe_search`
and assert every `result_display` is a name (no `:`) while retired-pack rows still
come back `live:false`. Expect a mix — indexed mod items resolve to their real name
(`mekanism:nugget_refined_gl` → "Refined Glowstone Nugget"); vanilla ids fall
through to the humanised form (`minecraft:shroomlight` → "Shroomlight").

## Cleanup

Local borrow dirs only (`/tmp/borrow/...`). Never delete remote panel jars.

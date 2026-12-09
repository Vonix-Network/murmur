# Datapack-JSON quest engines (non-FTB progression)

**When:** a pack ships quests as JSON under `kubejs/data/` or `data/` instead of FTB Quests
SNBT. Load this *instead of* `ftb-quests-progression-extract.md` — the SNBT parser and the
`LGQ1:` decryption path do not apply, and looking for `config/ftbquests/` will find nothing
and read as "this pack has no quests".

Measured on Integrated Boogaloo 1.1.4 (AntOS engine): 587 quests, 18 categories, 459 edges.

## Where the data lives

| Purpose | Path (under `kubejs/data/<namespace>/` or an equivalent datapack root) |
|---|---|
| quests | `computer/task/**/*.json` |
| category definitions | `computer/category/*.json` |
| quest groups | `computer/group/*.json` |
| weighted reward tables | `computer/reward_pool/*.json` |
| guidebook/archive articles | `computer/entry/**/*.json` |
| UI display strings | `computer/display/**/*.json` |
| mail / in-game narrative | `antmail/message/**/*.json` |
| shop catalogue | `antazon/product/**/*.json` |

The engine name is only a hint — read the directory names and the `type` fields rather than
assuming a fixed layout.

## The load-bearing surprise: the server pack has NO pack text

A server pack ships quest **structure**. Every `title` / `description` / objective goal is a
translation key (`task.integrated_boogaloo.<id>.title`), and the string table that resolves
them is **not in the server pack at all** — it lives in the client pack at
`overrides/kubejs/assets/<namespace>/lang/en_us.json`.

Measured: the server pack's jars supplied 47,876 lang keys and resolved **0 of 3,789**
pack-referenced keys. After merging the client pack's overrides (+5,996 keys) the count was
**3,789 / 3,789, zero missing.** Without the client pack a "wiki" is a list of dot-notation
identifiers.

So acquire both artifacts. The client pack is anonymously downloadable from the same CDN as
the server pack — check the authoritative filename via the website API (see
`minecraft-modpack-server` → step 1), because the listing's display name is not the CDN name.

Merge order: jar lang first, client overrides second (`setdefault` semantics — do not let an
override key silently replace a mod's own key unless that is what the pack intends).

This is the pack-level form of "unresolved lang keys look like prose"
(`pack-deep-research-playbook.md` trap 3): there, individual keys were missing; here, the
entire string table is missing. Always assert `title !~ '^[a-z0-9_]+\.[a-z0-9_.]+$'` and
count unresolved keys as a hard gate before writing any page.

## Traps that produce wrong counts and unreadable pages

1. **Ids must be path-relative, or every edge is dangling.** `requires: ["ns:big_bertha/big_bertha"]`
is relative to the quest root, but the file's natural id after stripping `.json` is
`computer/task/<...>`. Without stripping that prefix, the first run reported **461 dangling
references** that did not exist and a computed `max_depth` of 0. Strip the tree prefix when
loading, then verify dangling == 0 *and* depth > 0 — a whole-graph validation that returns
perfect scores with depth 0 is telling you the joiner is broken, not that the data is clean.

2. **Not every JSON under `task/` is a quest.** Measured 617 files, of which 18 were category
definitions, 3 were groups and 9 were weighted reward tables → **587 real quests**. Filter by
path family, then reconcile: quest count + non-quest count must equal file count.

3. **Objectives carry a second, human-readable field.** Besides `type`/`target`, each
objective has its own `description` translation key holding the actual instruction ("Break a
Lucky Block"), plus a separate `stat_type` for stat objectives. Reading only `type`/`target`
emitted `stat — goal ×1` for 1,878 objectives; resolving `description` gave proper sentences
for 1,798 of them (95%). Also carry `optional` and `sticky` flags — they change what a player
must actually do.

4. **`</>` is the universal close tag.** Rich-text markup (`<red>`, `<yellow>`, `<dim>`,
`{item:ns:path, green:false}` inline sprites) closes with a bare `</>`, so a regex listing
tag names leaves literal `</>` all over the output. Strip `</>` explicitly before the
named-tag pass, then assert zero residual markup across all generated pages.

5. **Inline item sprites duplicate the sentence.** `…the Infinity Gauntlet {item:ns:infinity_gauntlet}`
renders as "Infinity Gauntlet Infinity Gauntlet" when the sprite is replaced by the item
name. Drop the sprite when the preceding words already name the item.

6. **Reward pools are loot tables, not quests.** `item_pool` rewards reference
`reward_pool/<name>` files with weighted `entries`; resolve their item display names too, or
the rewards column reads `item_pool` and nothing else.

## Verification set (all cheap, all catch real defects)

- unresolved titles: `sum(title matches key-pattern) == 0`
- `dangling == 0` **and** `max_depth > 0` **and** `cyclic == 0` (topological sort completes)
- every quest has a non-empty description
- every relative Markdown link across generated pages resolves, including `#anchor` — compute
  anchors with the same `[^a-z0-9]+ → '-'` normalisation the renderer uses
- README/index counts equal the recomputed dict counts (a hand-written summary drifts first)

## Rendering

One Markdown page per category, plus an index with a count table and graph stats. Order
within a page by `(depth, sort_order, id)` so prerequisites read before their dependents;
link prerequisites across pages as `[title](../quests/<category>.md#<slug>)`. Keep the
machine-readable layer (`tasks.json`, `graph.json`, resolved `lang.json`) beside the pages so
the site can be re-rendered without re-parsing the pack.

Make the extractor re-runnable from the extracted packs alone — no network, no mutation of
the source trees — so a pack update is a one-command rebuild.

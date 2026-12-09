# Full pack list pipeline (200+ verified mods)

Deliverable: `MODLIST.md` (curated, grouped by role) + `modlist.csv` (authoritative for the manifest stage).
Build order is fixed: **harvest → verify files → curate with pinned slugs → audit → emit**. Every stage writes to disk; nothing is curated from terminal output.

## 1. Harvest

Many narrow category queries, each with the version + loader + project_type facets, merged by slug into one JSON:

```
search?query=<theme>&facets=[["versions:1.21.1"],["categories:neoforge"],["project_type:mod"]]&limit=50&index=downloads
```

Query vocabulary that covers a full pack: technology, magic, adventure, rpg, combat, world generation, biome, structure, dungeon, boss, dragon, mob, farming, food, decoration, furniture, storage, backpack, transport, utility, performance, optimization, library, quest, map, audio, lighting, spell, skill, level, dimension, villager, npc, economy, trading, weapon, armor, enchant, mining, exploration, archaeology, seasons, weather, building, redstone, automation, inventory, cooking, fishing, alchemy.

Plus a hand-written anchor list of canonical mods the sweeps miss (the big tech/magic pillars, and anything the owner named). Resolve anchors with a direct project lookup — a search query for a famous name often ranks an addon above it.

## 2. Verify a real file per candidate

```
project/<slug>/version?game_versions=["1.21.1"]&loaders=["neoforge"]
```

Sort by `date_published` descending, keep the newest, store `version_number`, `version_id`, `date_published`, `files[0]`, plus project-level `downloads`, `license`, `client_side`, `server_side`. Candidates with zero matching files are not in the list.

**Run this at low concurrency with 429 backoff.** At ~8 workers the API rate-limits and the failed rows simply do not appear in the output — real, well-known mods then look non-existent. Use a retry that sleeps and retries on 429, and afterwards treat "missing" as *missing data*, not absence.

## 3. Curate with pinned slugs

Curated JSON shape — a section per role, one entry per mod:

```json
{"name": "Tinkers' Construct", "slug": "tinkers-construct", "role": "tool forging", "status": "new", "risk": "..."}
```

Rules:
- `role` is what the mod lets the player DO, in a few words. It is what the owner reads.
- `status` is `in pack now` or `new` — it drives the report's ordering and the counts.
- `risk` carries the real caveat (unofficial port, mutually-exclusive engine, overlaps another entry), not a generic "may conflict".
- Entries with no catalog build get `cf_only: true` and a note saying what to resolve at manifest stage.

## 4. Audit, then pin — this is the integrity step

Score every resolved row with `difflib.SequenceMatcher` on `slugify(entry name)` vs `slugify(matched project title)`. Anything under ~0.62 gets eyeballed and probed by hand.

Why: name-based resolution returns confidently wrong projects. Observed wrong matches at this scale:

| curated name | wrong resolution | correct |
|---|---|---|
| Tinkers' Construct | `tinkers-bounce-pad` | no official 1.21.1 NeoForge build → CF-only/drop |
| Alex's Mobs | `mowzies-mobs` | unofficial port only → CF-only |
| FTB Quests | `ftb-quests-optimizer` | FTB ships on CurseForge → CF-only |
| Apothic Attributes | `spell-power` | `apothic-attributes` |
| Artifacts | `l2artifacts` | `artifacts` |
| Explorer's Compass | `natures-compass` | `explorers-compass` |
| Pufferfish's Attributes | `spell-power` | `attributes` |
| Traveler's Backpack | `resource-backpacks` | `travelersbackpack` |
| Silent Gear | `silent-lib` | `silent-gear` |

Pattern: an *addon* or *sibling* project of the same family wins the match, because it scores highest on token overlap. Nothing about the finished row looks wrong — only the audit catches it.

One more trap: a mod's own slug is sometimes a single common word (`skills` for Pufferfish's Skills, `attributes` for Pufferfish's Attributes, `jei`). Accept those, but only after the version probe confirms the title.

## 5. Emit

`MODLIST.md` sections, in this order:

1. Header: MC version, loader, release channel, build date, and one line stating that every row was checked for a real file and that the catalog is a data source only.
2. Counts: verified total, in-pack vs new, CF-only count, first-party project count.
3. One section per role, each row `[IN PACK]`/`[ADD]`, name, slug, role, pinned file version, downloads, risk.
4. **CurseForge-only** — separate, explicitly excluded from the verified total.
5. **Unresolved** — only if non-empty; the build should keep this at zero before delivery.
6. **Dropped during verification** — wanted but no build for this stack, with the reason, so it is not re-proposed.
7. **Conflict rules** — the mutually-exclusive pairs and family-overlap warnings (recipe browser, combat engine, death-recovery, biome family, backpack system, storage tiers, terrain overhaul).
8. **First-party projects** — the owner's own mods, each as its own catalog project.
9. **Wave-2 shortlist** — high-download unlisted projects, labelled raw/uncurated, showing the runway to the target count.
10. **Still to prove** — manifest resolution, per-wave boot gate, RAM/launch budget, quest labour, tag/ore unification.

`modlist.csv` carries every column the manifest stage needs (section, mod, slug, role, status, pinned version, filename, downloads, risk, license, side) so the next step never re-derives it.

## Sanity checks before sending

- `verified + cf_only + 0 unresolved == curated entry count`; print the three counts, not just the total.
- Spot-read one middle section of the report — a wrong match hides best in the sections nobody re-reads.
- Confirm the pinned file version is the one for the target MC, not the project's newest across versions.
- Re-probe anything added by a probe/backfill pass whose `downloads` is 0; a zero means the project record was never fetched and the row may be a stub.

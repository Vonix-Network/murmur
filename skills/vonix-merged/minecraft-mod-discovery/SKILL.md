---
name: minecraft-mod-discovery
description: Use when asked for MC mods by version, loader, or theme.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-mod-discovery sha256:6164088805bd8fbc; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft mod discovery

Use when the ask is *"give me a list of mods that <theme>"*, *"what mods work on <version>"*, *"find me mods for <loader>"*, or *"build me a modpack around <idea>"*. The deliverable is a **curated, version-verified shortlist** — not a dump and not a memory recital.

Scope boundary: this skill **finds and vets candidates**. Verifying one chosen artifact's mechanism, mixins, and world-write safety on a live server is `minecraft-mod-adoption-review`. Installing/hosting is `minecraft-modpack-server`. Discovery output is a *shortlist*; it is not install authorization.

## The governing rule

**Search results are candidates, not facts. The only version claim that counts is a published file for that exact version + loader.**

A project page badge, a search-result snippet, and an aggregator row all routinely say "1.18.2" (or omit versions entirely) while the project's actual version list starts two releases later. Confirm every entry against a real file listing before it goes in the answer. This is cheap and it is the difference between a list the owner can install and one that wastes their evening.

Corollary: two points of evidence per entry — the project's `loaders`/`game_versions` **and** at least one actual version entry whose `game_versions` contains the target. Project-level support does not imply per-file support.

## Procedure

### 1. Pin the constraints before searching

Extract or state explicitly: **target MC version**, **loader** (Forge / NeoForge / Fabric / Quilt), client-vs-server side, and whether the theme is literal (a Viking mod) or atmospheric (biomes/furniture/ships that sell the vibe). If the version is ambiguous, ask — a list for the wrong version is worthless.

### 2. Search Modrinth's API — it is the queryable catalog

```bash
curl -s "https://api.modrinth.com/v2/search?query=viking&facets=%5B%5B%22versions%3A1.18.2%22%5D%2C%5B%22project_type%3Amod%22%5D%5D&limit=25&index=downloads"
```

Facets are a JSON array-of-arrays, URL-encoded: inner = OR, outer = AND. Useful facets: `versions:<mc>`, `categories:<loader>`, `project_type:mod|modpack|datapack|resourcepack`.

Run **many narrow queries, not one broad one**, then merge by slug. Theme vocabulary that reliably surfaces adjacent content: the literal theme word, mythology/character names, the aesthetic nouns (biomes, ships, furniture, food, drink, structures), and mechanic words (runes, combat, brewing).

```bash
cd /tmp && for q in viking norse nordic longship rune valhalla odin draugr; do
  enc=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$q")
  curl -s -o "mr_$q.json" "https://api.modrinth.com/v2/search?query=$enc&facets=%5B%5B%22versions%3A1.18.2%22%5D%2C%5B%22project_type%3Amod%22%5D%5D&limit=25"
done
```

Then filter in code, never by eye — long hit lists truncate in terminal output. See `references/mod-discovery-probes.md` for the merge/verify scripts.

### 3. Verify each candidate against real published files

The only step that makes the list trustworthy. One call per slug:

```bash
curl -s "https://api.modrinth.com/v2/project/<slug>/version" -o /tmp/v.json
```

Filter the returned array for `'<mc>' in v['game_versions']` and print the newest matching entry's `version_number`, `loaders`, `date_published`, and `files[0].filename`. A slug with zero matching files is **cut from the list** — do not soften it to "should work". A slug whose matching entries all sit far behind the project's latest release is a **stale branch**: usable, but say so, because the author has effectively moved on.

`references/mod-discovery-probes.md` carries the ready-made verification loop.

### 4. Sweep the atmosphere categories, not just the literal theme

A themed list containing only mods with the theme in the *name* is thin and reads as padded. The owner asking for a vibe usually wants the vibe **buildable**: run additional queries across building/decor, food/drink, transport/ships, biomes/worldgen, combat, and structures. Flag which entries are literal-theme and which are atmosphere.

### 5. CurseForge

CurseForge hosts a large share of literal-theme Minecraft mods (the small MCreator ones especially) that never reach Modrinth. Access it through the **`curseforge` MCP tool**, which uses the operator-configured key — the raw `api.curseforge.com` REST endpoints are a separate credential/endpoint path and can reject with 403 even while the MCP tool is working. Do not spend turns debugging the raw REST key: if it 403s, take catalog data from the MCP tool and the Modrinth API and move on.

CurseForge project pages sit behind Cloudflare and frequently 403 automated fetches, so a CurseForge-only mod's exact version list is often **unverifiable** from here. Handle that in the report, do not hide it: list those separately as **unverified, needs a manual check**, or drop them. Never mix an unverified entry into the verified list.

### 6. Report in the owner's shape

- **Group by what the mod lets you DO**, not by download count or alphabetically — combat/gear, building/settlement, ships/sea, food/drink, magic/runes, atmosphere/flavor. A themed list is a shopping list for a playstyle.
- **Label each entry**: name, loader, and the specific verified version/build that exists for the target.
- **Lead with a one-line scope statement**: which loader and version the list is verified against, and where the loader split falls (theme-specific content is very often Forge-only, so a Fabric owner loses the core of a list like this).
- **Include an explicit "these do NOT work on this version" section** naming the near-misses that surface in searches but have no target build. It prevents the owner re-researching them and shows the verification actually happened.
- **State the research method and its limits in one short honest note** — what was verified at file level, what could not be, and which catalog was used. See Pitfalls: do not let a tooling limitation get upgraded into a claim about the world.
- **Close with one bounded offer** (install-ready manifest with exact filenames + hashes, or a variant list for the other loader). Not five questions.

### 7. Building a full pack list (200+ mods) — pin slugs, never fuzzy-match

When the ask is a whole pack list rather than a shortlist, the deliverable is two files: a `MODLIST.md` (curated, grouped by role) and a `modlist.csv` (the authoritative machine list for the manifest stage). Build it in this order:

1. **Harvest candidates with many narrow category queries**, not one broad one — tech, magic, combat, worldgen, structures, dungeons, bosses, mobs, dragons, farming, decoration, storage, quests, audio, performance, plus a hand-written anchor list of canonical mods that category sweeps miss. Append to a JSON file; never curate from terminal output.
2. **Verify every candidate against a real file** (step 3 above) and persist `version_number`, `version_id`, `files[0]`, downloads, license, side into that JSON. That file is the evidence base for everything downstream.
3. **Curate into a sectioned JSON with an explicit `slug` per entry.** Never let the builder resolve a mod by its display name.
4. **Audit the resolution, then pin.** Run a title-similarity audit over every resolved row and low-similarity matches get probed by hand. This is not optional polish — fuzzy title matching confidently returns the *wrong* project, and every wrong match looks plausible in a finished list.
5. **Emit report + CSV from the curated JSON**, with a status column (`in pack now` / `add`), a separate CurseForge-only section, an explicit dropped list with reasons, and a raw wave-2 shortlist of high-download unlisted projects showing the path to the target count.

At 200+ entries a per-row gate is impossible to fake by reading; make the builder **fail loudly** — unresolved entries are printed, never silently dropped, and `verified + cf_only + unresolved` must equal the curated entry count.

`references/mod-list-verification.md` has the pipeline shape, the resolution/audit rules, and the failure signatures. `scripts/verify_mod_slugs.py` probes explicit slugs (with 429 backoff) and audits resolved rows for wrong matches.

## Pitfalls

- **Do not resolve a mod by its display name — pin the slug.** Title matching at scale produced a bounce-pad mod for Tinkers' Construct, Mowzie's Mobs for Alex's Mobs, and FTB Quests Optimizer for FTB Quests: all high-similarity, all wrong. If a curated entry has no explicit slug, it is not an entry yet.
- **A slug that resolves is not a slug that matches, and a miss is not a rename.** Verify a resolved project's `title` and download magnitude against what was asked for before using it — a lookup for a well-known quest mod answered with an unrelated optimization project (bare `project-<id>` title, a few hundred downloads) because the real mod had been **renamed** and its slug moved. Separately, when a mod appears to have no build for the target version, check whether the project was renamed or transferred: files move with the project id, so absence under the slug you remember is not absence from the catalog. Search by author or by the jar's own `modId` before reporting a version as unsupported.
- **Do not read an HTTP 429 as "this mod doesn't exist".** Parallel version checks rate-limit and the failed rows vanish from the candidate set, so real, well-known mods appear absent. Re-resolve every missing entry by SEARCH, then verify the returned slug; only then decide it is CF-only or genuinely unavailable.
- **Distinguish three different "no build" outcomes before reporting anything.** (a) no file for this version+loader on the catalog but the mod exists on another catalog → CF-only, resolve by CF file id; (b) only an *unofficial port* exists → not shippable in a curated pack without an explicit decision, because unofficial ports are a known source of silent render/model breakage; (c) the project genuinely has no build for this stack → drop it and list it under "dropped" with the reason so it is not re-proposed.
- **Do not present a search-listing version claim as verified.** Confirm against a published file entry for the exact version+loader. The listing is a candidate; the file is the fact.
- **Do not answer from memory.** Mod version support shifts constantly and trained-in knowledge is stale on exactly this axis. Query, then verify.
- **Do not report a CurseForge 403 as a fact about the project.** "The project page is fetch-blocked from here" and "the project does not support 1.18.2" are different claims. Only the first is known. Search snippets are not file listings — a snippet claiming a version proves nothing.
- **Do not let one dead catalog endpoint become a dead end.** A 403 on the raw REST path does not mean the catalog is unreadable — the MCP tool carrying the configured key is the working path. Find the path that answers instead of reporting the domain unreachable.
- **Do not pad a list with a famous mod that merely fits loosely.** Every entry should earn its place. If the honest answer for a narrow theme on an older version is six mods, deliver six — a themed list padded to twenty reads as unreliable.
- **Do not omit the loader split.** Mixing Forge-only, Fabric-only, and multi-loader entries without labelling them produces a list the owner cannot act on in one load order.
- **Flag atmospheric Fabric/Quilt-only entries when the rest of the list is Forge.** A biome or decor mod that only ships Fabric/Quilt cannot be installed alongside a Forge-first themed list; label it rather than dropping it silently.
- **Do not recommend a specific artifact for installation.** Discovery shortlists candidates. Loading a specific jar onto a live server is `minecraft-mod-adoption-review` plus separate owner authority.

## References

- `references/companion-mod-portfolio.md` — deciding whether pack content becomes separately published
  mods: how platform reward programmes and anti-gaming policy actually work, the split-by-system test,
  and the branding/IP constraint. Load before proposing a companion-mod split to an owner.
- `references/pack-core-coexistence.md` — deciding whether two core mods can share one pack: stage both pinned jars, probe for a real mixin conflict vs. a boot-clean behavioural one, enumerate the duplicate display-name/entity/keybind ledger, read spawn rules and biome tags as data, and read a dependency cluster's version ranges together. Load this before planning any pack built around two overlapping content cores.
- `references/mod-discovery-probes.md` — copy-pasteable search/merge/verify scripts, facet syntax, the theme-vocabulary sweep list, and the CurseForge access note.
- `references/mod-list-verification.md` — full-pack-list pipeline: harvest → verify → pin slugs → audit → emit, with the wrong-match and 429 failure signatures, and the section/status/dropped report shape.
- `scripts/verify_mod_slugs.py` — probe explicit slugs for a real file on a target MC+loader (429-aware), audit resolved rows for low-similarity matches, and backfill downloads for probe-added records.

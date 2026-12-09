---
name: minecraft-container-saveddata-forensics
description: Use when world-save contents vanish or entities pile up.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-container-saveddata-forensics sha256:b82a16baca5dbe0e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft container / SavedData forensics

Diagnose reported container-content loss (chests, Sophisticated Backpacks, Sophisticated Storage) from a **world backup**, without touching the live server.

## Rule 0 — establish the access surface before choosing the deliverable

A hosted game server frequently offers only a web panel: no shell, no Python, no
Java, no file download. A scanner script is then **undeliverable** however well it
is verified, and presenting one as the fix wastes the owner's time. Establish
the surface early, then pick the shape that matches it:

- **Panel only** → deliver pasteable console commands and read persisted NBT with
  `execute as @e[...] run data get entity @s <Key>`. No file access needed.
- **File access to a copy** → the region-file scanner in `scripts/` applies.
- **Panel commands need loaded chunks.** Entities in unloaded chunks are discarded
  and `@e` returns nothing, so a census without `forceload` reports a false zero
  that looks like "nothing is there". Force-load the box, count, then remove it.

Related depth for population/pile-up work lives in the
`minecraft-runtime-bug-investigation` skill, in its own
`entity-population-containment` reference (hook capability matrix, `forceload`
discipline, bounded-removal selectors).

## Rule 0b — find where the contents actually live before measuring

- Vanilla chest/barrel: `Items` list **inside the block entity** in the region file.
- Sophisticated Backpacks: the block entity holds only `backpackData.tag.contentsUuid` (a 4-int UUID) plus `backpackData.id` (the backpack type = what players call its colour). The inventory lives in **`<world>/data/sophisticatedbackpacks.dat`** under `data.backpackContents[]` as `{uuid, contents}`.
- Sophisticated Storage: usually inline in `storageWrapper.contents.inventory.Items`; a subset uses `sophisticatedstorage.dat`.`data.storageContents[]`.

Measuring a backpack by reading the region file's item lists returns only `renderInfo.upgradeItems` (air placeholders). That is not evidence of an empty backpack.

## Procedure

1. Extract only what is needed from the archive (world-only archives are common):
   `gzip -dc archive.tar.gz | tar -xf - -C out --wildcards 'world/region/*' 'world/data/*' 'world/DIM-1/region/*' 'world/DIM1/region/*' 'world/level.dat'`
   Run it detached; a 19 GB archive through a cloud-synced drive takes tens of minutes.
2. Scan region files for block entities with a stdlib MCA/NBT reader: 8 KiB header, per-chunk `len|comp|payload`, zlib/gzip/none. Catalogue BEs, resolve the block at each BE position from the section palette, and collect UUID-ish refs.
3. Load the mod `.dat` (gzip+NBT) and canonicalise keys: Java UUID = `int4` `[i0,i1,i2,i3]` → `msb=(u0<<32)|u1`, `lsb=(u2<<32)|u3`, format as hex.
4. Join: placed BE → UUID → SavedData entry. Classify **populated / empty entry / dangling** (UUID absent from SavedData).
5. Compare two snapshots (pre-incident vs later) before concluding anything.

## Pitfalls that cost real time

- 1.18+ chunk NBT is flattened: `sections` (lowercase) with `block_states{palette,data}`. Older code paths use `Sections`/`Palette`/`BlockStates`; support both.
- `block_states.data` is TAG_LongArray (12). A parser that skips tag 11/12 returns no block data → every BE looks orphaned.
- Palette indices: bits = `max(4, ceil(log2(len(palette))))`, no cross-long padding since 1.16, and longs are **signed** → mask with `0xFFFFFFFFFFFFFFFF` before shifting.
- `int4` UUIDs joined with `-` break naive parsing when values are negative; parse with `-?\d+`.
- **Dangling references are baseline behaviour**, not proof of loss. Measured on Isle of Berk (1.18.2, ~300 placed backpacks): ~73% dangling, ~5% populated, and the ratio was identical (73.1% vs 73.4%) in a pre-incident snapshot four days earlier. Validate against a control snapshot or you will report a false epidemic.
- A `contentsUuid` shared by two distant positions is usually a **stack-place artifact** (placing several backpacks from one stack) and can pre-date the incident. Confirm it exists in the control snapshot before calling it corruption.
- `accessLogRecords` in the backpack `.dat` has player name, backpack name, cloth/trim colour and timestamp but **no uuid**, so it cannot prove one backpack changing colour.
- Orphan detection must tolerate benign BE/block name variants (Lootr `special_loot_chest` on `lootr_chest`); filter by namespace before reporting.
- **A scanner that reports zero proves nothing until a fixture proves it can report non-zero.** Empty output from a save-file scanner is byte-identical to "the data is not in the save", so a parser bug reads as a clean negative finding. Before trusting any zero, generate a synthetic region file containing known entities/items and require the scanner to recover the planted counts exactly. Two real failures this catches: (a) malformed fixtures — in NBT a *named* tag is `tag_id + name + payload` but a *list element* is `payload` only, so a fixture that adds tag bytes to elements produces bytes no parser can read, and the scanner gets blamed for the fixture's bug; (b) an unbounded reader — seeking past the decompressed payload into the file's trailing zero padding throws `unknown tag N` deep in the stream instead of surfacing as a parse error, and any `except: continue` around chunk parsing swallows it into a silent zero. Check the fixture by hand (`tag_byte`, decompressed length, first bytes) before debugging the scanner.
- **Prove which code path writes a field before interpreting its value.** Distinct fields with similar names carry different semantics, and the same NBT key can be written by vanilla and rewritten or ignored by a mod. Confirm the writer by disassembling `addAdditionalSaveData` / the save builder for the exact class and listing the string keys it emits; do not infer from a field name, a neighbouring field, or a wiki. Read the value only after you know who wrote it and what its sentinel values mean. **A vanilla field and a mod field can encode the same concept in opposite directions:** vanilla `AgeableMob` writes `Age` where `-24000` is a baby and `0` is an adult, while a mod tracking maturity in its own key (e.g. `AgeTicks`) leaves `Age` at `0` for everything it grows. A reader that assumes "small number = young" thereby inverts the finding. Decide from the writing class, never from the magnitude of the value.
- **An absence-of-marker observation only separates the code paths you actually enumerated.** "Entity has no home position, therefore it came from the hatch path" is unsound: list every constructor/spawn path and check which ones stamp that marker, because shared paths (`finalizeSpawn`, used by `/summon`, spawn eggs, and most mod spawns) commonly skip markers that bespoke paths set. Report what the absence rules *out*, not the one path you suspect it points *to*.

## Entity-population questions (why is this mob piling up)

The same region-file reader answers population questions; scan `<world>/entities/r.*.mca` rather than `region/`. Pull `scripts/entity_scan.py`, run it against a copy, and let the counts decide instead of reasoning from field names.

- Attribute before explaining. A pile needs one of: unbounded persistence (no despawn), an uncapped producer, or a duplicator. Prove which with code, not with the shape of the pile.
- Despawn suppression is usually two hard-coded overrides (`requiresCustomPersistence()`, `isPersistenceRequired()`) that short-circuit `Mob.checkDespawn` before any config value is read — a config toggle named like `canDespawn` is then inert. Check the override, not the config.
- A mod's own config is not proof of its behaviour: confirm each toggle reaches the code path it names.

## Verdict discipline

A world snapshot can prove **state** (contents present/absent at that moment). It cannot prove **causality** for a past corruption event. Report `INCONCLUSIVE` rather than inferring a mod as cause from a snapshot alone; causality needs a controlled reproduction on a disposable server.

## Bundled scripts

- `scripts/entity_scan.py WORLD [id ...]` — read-only entity scanner over `<world>/entities/`. Tallies every entity id, breaks counts down per region file, reports unreadable chunks explicitly, and samples field keys for named ids. Use for population/pile-up questions as well as presence checks.
- `scripts/mca_fixture.py DIR` — writes a synthetic `entities/r.0.0.mca` with known contents and prints the counts a correct scanner must return.

Always run the fixture pair first. The scanner's empty output and a real absence look identical; the fixture is what separates them.

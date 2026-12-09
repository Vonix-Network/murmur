# Proving worldgen generation and item registration

Two claims repeatedly need proof and are repeatedly "proven" wrongly: *this block/item is
registered* and *this ore actually generates*. Both have position/contamination traps.

---

## 1. Registry membership without a world

`setblock` / `give` need arguments parsed before any world or player lookup, so the error
text tells you which stage failed:

| command | valid id | invalid id |
|---|---|---|
| `give @a <ns>:<id> 1` | `No player was found` | `Unknown item '<ns>:<id>'` |
| `setblock x y z <ns>:<id>` | `Changed the block` (if loaded) / `That position is not loaded` | `Unknown block type '<ns>:<id>'` |

`No player was found` and `That position is not loaded` are both **positive** results: the id
parsed. Only `Unknown item` / `Unknown block type` means absent.

**Control required.** Every run must include a deliberately bogus id. If the bogus id also
returns `No player was found`, your discriminator is broken and the whole pass is void.

```python
real = rc("give @a vonixhiddenworld:glow_crystal_block 1")
fake = rc("give @a vonixhiddenworld:does_not_exist 1")
assert "Unknown item" not in real      # parsed -> registered
assert "Unknown item" in fake          # control discriminates
```

## 2. Recipe ingredients actually resolving

`recipe give @a <ns>:<recipe>` returning `No player was found` proves the recipe id exists —
**not** that its ingredients resolved. A recipe naming a nonexistent item is rejected at
datapack parse time with a log line, and is simply **not counted**:

```
Parsing error loading recipe <ns>:<name>: ... Unknown registry key in
ResourceKey[minecraft:root / minecraft:item]: <ns>:<missing_item>
```

The check that means something: confirm the total from `Loaded N recipes` stays the same when
the broken recipe is present. Falsify once by injecting a recipe with a bogus ingredient, watch
the count not move and the error appear, then remove it. With that control on record, the
**absence** of parse errors on your real recipes is evidence; without it, silence is just
silence.

---

## 3. Did the feature generate naturally?

`/place feature` is a **config** proof, never a generation proof — a command produced those
blocks. Three rules, in order:

1. **Contamination.** Check region-file mtimes against your test window. If a `/place`, `fill`
   or teleport ran first, the chunks are contaminated; discard the scan and redo in a fresh
   world directory. A green number from a contaminated world is worse than no number.
2. **`forceload` marks, it does not generate.** Confirmed by parking on a forceloaded chunk for
   two minutes with every block query still answering `That position is not loaded`. Only real
   generation (player visit, pregen, spawn area) creates terrain. A forceload test that *does*
   work only means the world already had that chunk.

   **The diagnostic for an unloaded position is a dimension tag as positive control.** A biome
   test at an ungenerated position answers `no` for *every* tag — including the one that cannot
   be false, `#minecraft:is_overworld`. Run the same query somewhere known-loaded (world spawn)
   before concluding anything:

   ```
   at spawn  -> #minecraft:is_overworld  MATCH
   at target -> #minecraft:is_overworld  no      <- unloaded, not "not in tag"
   ```

   If the dimension tag matches at spawn and fails at the target, the sample is **void**, never a
   negative result. Report the criterion open; do not record a biome-filter failure you did not
   observe.
3. **No brute-force scanning.** Sampling a 3D region over RCON is tens of thousands of
   round-trips. Never do it; parse the region files.

### Offline region parse

`.mca` layout: 4096-byte header of 1024 big-endian 3-byte offsets; each chunk is
`u32 length`, `u8 compression`, then NBT. Compression 1 = gzip, 2 = zlib, 3 = uncompressed.

Walk the NBT properly rather than substring-matching: `sections[].block_states.palette` lists
**only blocks actually present** in that section, so "palette contains the ore" is a real
presence claim, whereas `nbt.count(ore_bytes)` also matches stale or incidental strings.

Same pass answers the biome question: `sections[].biomes.palette` carries the biome names for
that chunk, so you can report *which biomes the ore-bearing chunks sit in*.

```python
for cx, cz, nbt in iter_chunks(region_path):
    has_ore, sections, biomes = analyse(nbt)   # palette-based
```

**Why the biome correlation matters.** A placed feature ending in the `minecraft:biome`
modifier only generates in biomes whose feature list includes it; a biome modifier targeting
`#minecraft:is_overworld` (a dimension tag) reaches modded worldgen biomes too. If ore-bearing
chunks carry a custom-worldgen biome (e.g. a Terralith underground biome), the filter is not
blocking. If ore appears **only** in vanilla-biome chunks, the filter or the tag is the bug —
the same silent-failure class as a tag entry naming a biome that does not exist.

Proven shape: a command-free fresh world, 4 spawn region files, ~129 chunks parsed, ore in ~48
chunks, ~half of them carrying a Terralith underground biome → natural generation confirmed and
biome filter cleared in one pass.

## 4. Texture/palette absence is itself a finding

Before promising decorative content, count what the target palette actually offers:

```sh
unzip -l mods/<target>.jar | grep -c blockstates     # 0 = no decorative blocks at all
```

A target shipping zero blockstates plus a worldgen mod shipping zero blockstates means there is
**no existing palette to approximate with** — custom blocks become load-bearing for that feature
rather than polish. That justifies a content mod that would otherwise look like scope creep.

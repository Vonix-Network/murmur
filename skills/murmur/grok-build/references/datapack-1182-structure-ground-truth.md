# 1.18.2 datapack / structure-template ground truth (byte-verified 2026-09-18)

Pinned from the official 1.18.2 server jar (`javap -c` on obfuscated classes,
mappings from piston-meta client_mappings). Used for the Basalt Delta Nest
datapack candidate (`/root/work/basalt-delta-nest-datapack-1`, verified via a
bounded grok-4.6 worker).

## Structure .nbt (vanilla class `dhw`)

- Root compound keys are LOWER-CASE: `size` (IntArray[3]), `blocks` (list of
  `{pos: IntArray[3], state: Int, nbt?: Compound}`), `palette` (list of
  `{Name: str, Properties?: {str: str}}`), `entities` (list of
  `{pos: List[Double], blockPos: IntArray[3], nbt: Compound}`), `DataVersion`
  Int (2975 for 1.18.2). Legacy `Schematicav1`/upper-case keys (schematica
  style) are rejected at load.
- Blocks list omits air entries. `nbt` key only present when the block carries
  tile data. Multiple palettes serialize as `palettes` (list of lists).
- Serialization is **big-endian NBT, gzip-wrapped**. nbtlib rebuilds can emit
  little-endian (unreadable; loader throws `KeyError: 115`). Working recipe:
  `f = nbtlib.File(dict(tmpl)); f.byteorder = "big"; f.write(buf, "big")`,
  then `gzip.open(path, "wb").write(buf.getvalue())`.
- nbtlib pitfall: every Name/property value must be `nbtlib.String(...)`,
  plain Python strings fail mid-write with `'str' object has no attribute
  'tag_id'`.
- **NBT tag-type pitfall — IntArray vs List[Int] (Grok-4.6 round-3, generated-world
  proof, gates G1-G5)**: vanilla StructureTemplate.load (`dhw.b`) reads `size`,
  blocks[].pos, and entities[].blockPos via `CompoundTag.getList(name,
  TAG_INT=3)`. Writing those as IntArray (tag 11) makes getList return EMPTY:
  size becomes (0,0,0), the piece BB collapses to 2x2x2, `/locate` still succeeds
  from the structure set, and NO template blocks are written to the world — the
  classic "locates but blocks don't spawn" failure. Templates must carry those
  fields as List[Int] (tag 9 of subtype 3), like vanilla fossil_9. Region checks:
  parse the generated `.mca` and confirm the piece BB + tinted_glass survive.

## litemapy pitfalls

- Negative region width/length mean the region coordinate space runs
  `0..dim+1` (e.g. width=-7 means x in -6..0). Iterate `range(-W+1, 1)`, not
  `range(abs(W))`, else `IndexError` past the store array.
- `BlockState.properties` is a METHOD (`b.properties()`), returns dict of
  property name to string value.
- Entities: `reg.entities[i].data` is the nbt Compound; `.position()` etc. are
  accessors.

## Data pack JSON (1.18.2) — CORRECTED by Grok-4.6 rebuild (2026-09-18, boot-verified)

**The prior note was WRONG about the registry path and structure JSON shape.**
Byte-verified against the official inner jar (docs/CODEC-EVIDENCE.md in
`/root/work/basalt-delta-nest-datapack-2`):

- 1.18.2 structure JSON lives at `worldgen/configured_structure_feature/`, NOT
  `worldgen/structure/` (the rename is 1.19+). `/locate` resolves tags from
  `data/minecraft/tags/worldgen/configured_structure_feature/`.
- RecordCodec fields are `config` (SINGULAR), `biomes`, `spawn_overrides`
  (required, `{}` ok; empty simpleMap). **`step`, `configs`,
  `terrain_adaptation` are NOT codec fields** — `step` is registered on the
  structure type itself; `terrain_adaptation` does not exist in 1.18.2
  (that is 1.19+; only boolean `adapt_noise` exists).
- Type `minecraft:nether_fossil` is RangeConfiguration (`height` only) and
  CANNOT load a template pool. For a jigsaw structure use
  `minecraft:bastion_remnant` (nether jigsaw, config class `dad`:
  `start_pool` + `size` 0-7) or `minecraft:village` (same codec, surface
  heightmap projection).
- Template pool codec REQUIRES `name` (must equal
  `<ns>:<pool_id>`), `fallback`, `elements` (weight 1..150).
- `single_pool_element.location` maps to the .nbt FILE PATH under
  `data/<ns>/structures/` — pointing it at a
  folder id fails (Grok's own verify caught this pattern on the prior build).
- `worldgen/structure_set/<id>.json`: `structures` + `placement` dispatch
  (`random_spread`: spacing/separation 0..4096, salt, spread_type
  linear|triangular, optional locate_offset).
- Our earlier explanation ("terrain_adaptation none is invalid enum") was
  wrong in mechanism but right in conclusion: the real failures were (1)
  missing required `config` (we had `configs`), (2) nether_fossil codec is
  `height`-only so `start_pool`/`size` were rejected, (3) missing pool `name`.
- A 1.19-style `worldgen/structure/` copy in the pack is harmless but does
  nothing in 1.18.2; the real load path is `configured_structure_feature`.
- **Boot evidence (vanilla 1.18.2)**: the gate is `Found new data pack
  file/<name>, loading it automatically` plus `Done (Ns)!` reached with the
  worldgen phase completing and ZERO `Failed to load/validate` lines — 1.18.2
  does NOT print "Loaded N datapacks" (that log line is 1.20+). Vanilla
  datapack auto-load at boot applies worldgen registries; a broken structure
  JSON manifests as a load/validate failure line at boot.
- **/locate syntax — 1.18.2 vs 1.19+ (console-verified, Grok-4.6 locate-fix
  worker)**: 1.18.2 command is `/locate <structure>` — `structure` is the
  ARGUMENT NAME, not a literal subcommand. `/locate structure <id>` is 1.19+
  syntax and fails parse in 1.18.2 with `Incorrect argument for command
  ...structure <id><--[HERE]`. Working:
  `/locate basaltdeltanest:basalt_delta_nest` (namespaced id legal;
  ResourceOrTagLocationArgument over CONFIGURED_STRUCTURE_FEATURE).
- **Locate failure modes**: unregistered id → `There is no structure with type
  "<id>"`; registered id but wrong dimension → `Could not find a structure of
  type "<id>" nearby` (biome check: console/Overworld locate of a
  #minecraft:is_nether structure always fails — same as minecraft:fortress).
  Must be IN the Nether. Search radius is 100 random_spread rings (aaz
  `bipush 100`) — at spacing 24, far past spawn.
- **bastion_remnant honors datapack pools** (JigsawPlacement dgm via cwi→cxx
  reads config.start_pool; does not hardcode BastionPieces). Village would
  heightmap-project onto the nether roof — do not use it for nether-floor
  structures.
- **Structure sets load from data pack**: NoiseBasedChunkGenerator passes
  Optional.empty() overrides, so createStructures uses every datapack
  worldgen/structure_set. Console-verified: custom id locates in Nether (443
  blocks from 0,0 with spacing 24 / separation 8).
- #minecraft:is_nether members (1.18.2): nether_wastes, basalt_deltas,
  soul_sand_valley, crimson_forest, warped_forest.
- **Surface placement — heightmap traps (round-3, generated-world proof)**:
  village (`czj`) and pillager_outpost (`cyk`) project to WORLD_SURFACE_WG via
  iterateNoiseColumn from the top — in the NETHER that is the ROOF (Y=128 exclusive;
  round-3's village control produced a PosY=128 empty piece, 0 template blocks).
  bastion_remnant (`cwi`) is pinned at startY=33 (no height provider). For a
  nether-FLOOR structure use `minecraft:nether_fossil` (dez): config is
  RangeConfiguration `height` (e.g. UniformHeight(absolute 32, below_top 2)), then it
  walks the noise column DOWN until air sits on a sturdy non-lava face — the local
  basalt-delta floor. Round-3 result: nest floors Y=66-70 and Y=49-53, resting on
  surface, not buried, not roof.
- **NetherFossilPieces (dfa) hardcodes template ids nether_fossils/fossil_1..14**
  from dfa clinit; a custom structure cannot point dez at a custom pool/template id.
  The datapack OVERLAY is the only way: ship your template as
  `data/minecraft/structures/nether_fossils/fossil_1.nbt .. fossil_14.nbt` and blank
  vanilla `#minecraft:has_structure/nether_fossil` (replace=true, empty values) so
  soul_sand_valley fossils don't also spawn the custom nest. Side effect: vanilla
  nether fossils are disabled.
- **Custom entity in structure NBT**: vanilla 1.18.2 logs `Skipping Entity with id
  <ns>:<entity>` for entities not registered in the jar; the entity spawns only when
  the registering mod is present. Not stripped from the NBT.
- **Inline biome lists**: RegistryCodecs.homogeneousList accepts inline
  `"biomes": ["minecraft:basalt_deltas"]` — no tag needed for a single-biome
  restriction.

## Test runtime

- Vanilla 1.18.2 server jar needs **Java 17**:
  `/usr/lib/jvm/java-17-openjdk-amd64/bin/java`.
- Boot: `eula.txt` (`eula=true`), `server.properties` with
  `online-mode=false`, `level-type=minecraft\:normal` (escaped colon),
  `server-port=<free>`. Heap ~2 GB is fine for boot verification.
- Structure set errors surface at boot, not at pack load. Boot-log line
  `Loaded N datapacks` appears only on some versions; the reliable gate is the
  auto-load line plus `Done (Ns)` with zero `Failed to (load|validate)`.

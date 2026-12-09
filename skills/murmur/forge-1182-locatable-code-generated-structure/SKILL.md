---
name: forge-1182-locatable-code-generated-structure
description: Use for /locate-able structures on Forge 1.18.2.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft-modding
---

<!-- provenance: hermes-oro:minecraft-modding/forge-1182-locatable-code-generated-structure sha256:029b10d07f96eb37; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Forge 1.18.2 /locate-able code-generated structure

For a Minecraft 1.18.2 Forge (40.3.x) mod that must appear in `/locate`, build a **StructureFeature**
whose `StructurePiece` generates the interior in code. A random `Feature` is NOT visible to /locate;
structures are. This matches how the Isle of Berk pack registers its `ss_*_nest` caves.

## Registration
- `StructureFeature` goes in `ForgeRegistries.STRUCTURE_FEATURES` via DeferredRegister. There is NO
  separate `StructureType` registry on 1.18.2 (that is 1.19+); the feature carries its own Codec
  (e.g. `NoneFeatureConfiguration.CODEC`).
- The `StructurePiece` `StructurePieceType` goes in `Registry.STRUCTURE_PIECE_REGISTRY` (required for
  `StructurePiece.createTag` / serialization).
- `/locate hiddenworld:hidden_world` resolves the **configured structure feature** id (the file under
  `data/<mod>/worldgen/configured_structure_feature/`), not the structure feature registry id alone.

## Data-pack placement (rarity + biomes)
- `data/<mod>/worldgen/structure_set/<name>.json`: `type: minecraft:random_spread`, `spacing` (avg
  chunks between) / `separation` (min). Medium rarity ~ spacing 16 / separation 6. Unique `salt`.
- `data/<mod>/worldgen/configured_structure_feature/<name>.json`: `type: <mod>:<feature>`, `config: {}`,
  `biomes: #<mod>:has_structure/<name>`, `adapt_noise: false`, `spawn_overrides: {}`.
- `data/<mod>/tags/worldgen/biome/has_structure/<name>.json`: the biome whitelist.
- Note: on 1.18.2 the biome tag alone does NOT restrict placement — the feature's piece generator
  must also return `Optional.empty()` on a miss (see below).

## Biome/depth gate (makes /locate and generation agree)
In the `StructureFeature.generator(PieceGeneratorSupplier.Context)`: return `Optional.empty()` unless
`context.validBiomeOnTop(OCEAN_FLOOR_WG)` AND the water column is deep enough
(`chunkGenerator.getSeaLevel() - getBaseHeight(...OCEAN_FLOOR_WG)`). `LocateCommand` and generation
both call this, so empty-on-miss makes them agree.

## 1.18.2 heightmap gotcha (ocean hole)
`Heightmap.Types.OCEAN_FLOOR_WG` returns the WATER layer (solid+1), not the solid floor. To punch a
seafloor shaft that opens into a cavern: the cavern roof sits at `oceanFloorY-2`; carve the shaft
AIR from `oceanFloorY-2` through `seaLevel`, with a 1-block prismarine/deepslate/amethyst wall ring
on BOTH the water column and the sub-floor segment, or the sea refills it and a 1-block plug blocks
entry.

## Piece correctness
- Persist the generator-computed anchor Y (e.g. oceanFloorY) in the piece (addAdditionalSaveData /
  load) and reuse it in postProcess: re-querying a heightmap AFTER carving reports the carved floor
  and causes deeper re-carves on the 3x3 chunk passes.
- Gate every `setBlock` on `boundingBox.isInside` + `isAir` (except intended floor reskin) to avoid
  overwriting roof/solids and writing outside the chunk region.
- Fluid: replace interior WATER/kelp/seagrass with `CAVE_AIR`; keep the shaft as `AIR` + sealed wall.
  Contained pools = ONE source at the bottom, deepslate ring and bottom, no source 4-adjacent to
  `CAVE_AIR` (1.18.2 `FlowingFluid` spreads only 4-adjacent).
- Server-safe: only `WorldGenLevel.setBlock(pos,state,2)`, no entities/client code; random from the
  piece `postProcess` `Random`.

## Verify
Compile + `reobfJar`; confirm the built jar/classes/JSON bundle. Independent read-only review
(e.g. direct Grok CLI) disassembling the built jar is required for an R3 structure candidate.

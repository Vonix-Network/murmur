# Minecraft repository reconnaissance and source-grounded learning

Condensed knowledge bank from the September 1, 2026 read-only study of 25 Minecraft mod/ecosystem repositories. Use as a pattern index; always reopen the current target branch before relying on a signature or version claim.

## Repository coverage

- **Platform/API:** `FabricMC/fabric-api`, `neoforged/NeoForge`, `architectury/architectury-api`, `Ladysnake/Cardinal-Components-API`, `wisp-forest/owo-lib`, `shedaniel/cloth-config`.
- **Performance/rendering/compatibility:** `CaffeineMC/sodium`, `CaffeineMC/lithium`, `embeddedt/ModernFix`, `RaphiMC/ImmediatelyFast`, `IrisShaders/Iris`, `ValkyrienSkies/Valkyrien-Skies-2`, `Minecraft-Transit-Railway/Minecraft-Transit-Railway`.
- **Gameplay/worldgen/content:** `Creators-of-Create/Create`, `AppliedEnergistics/Applied-Energistics-2`, `ldtteam/minecolonies`, `Glitchfiend/BiomesOPlenty`, `TerraFirmaCraft/TerraFirmaCraft`, `MrTJP/ProjectRed`, `TwelveIterations/Waystones`, `YUNG-GANG/YUNGs-Better-Caves`, `TheIllusiveC4/Curios`, `bernie-g/geckolib`, `Snownee/Jade`, `mezz/JustEnoughItems`.

The set intentionally mixes mods, libraries, loader APIs, and test-oriented projects. A useful Minecraft study set needs both platform contracts and large consumers.

## Reusable reconnaissance procedure

```text
define quality criteria and exact count
→ inventory canonical GitHub URLs, branches, metadata, and licenses
→ clone one read-only copy per repository at a recorded HEAD
→ inspect README/build/metadata/source-set layout
→ scan registries, entrypoints, mixins, packets, codecs, datagen, worldgen, persistence, renderers, and tests
→ read representative producer→consumer paths
→ build a cross-repository pattern matrix
→ synthesize lessons and reading order
→ verify count, pins, clean trees, citations, and report hash
```

For each repository record: loader/version lane; common/platform modules; Gradle boundaries; entrypoints; registration; networking direction/codecs/handlers; persistence; mixins and compatibility gates; client rendering; datagen/worldgen; configuration; tests/test-mods; observed patterns; inferences; unknowns.

## High-value source patterns

### Lifecycle and registration

Fabric API, NeoForge, Architectury, Create, AE2, MineColonies, BOP, and ProjectRed show staged bootstrap: thin entrypoints, registry declaration, common setup, client setup, resource reload, datagen, and late runtime work. Avoid live world/client access during static initialization. Treat every content ID as a traceable schema: declaration → registry → asset/data → runtime consumer.

### Multiloader boundaries

Architectury, Waystones, Better Caves, GeckoLib, BOP, and ImmediatelyFast separate common behavior/contracts from Fabric and NeoForge entrypoints, services, metadata, mixins, and renderer hooks. Keep loader packages and mapping-specific types out of common code. Verify each Minecraft/loader/mapping/Java cell independently.

### Typed networking and authority

Fabric `PayloadTypeRegistry`, NeoForge payload registration, and Jade `ServerHandshakePacket` demonstrate immutable payload records and explicit `StreamCodec`s. JEI’s `BasicRecipeTransferHandlerServer` validates slots, permissions, source stacks, targets, counts, remainders, and menu synchronization before mutation.

Use separate clientbound/serverbound packet families. A client action is a request; the server re-checks permission, ownership, menu identity, distance, item counts, and current state immediately before changing gameplay state. Schedule world/menu mutation on the correct game thread.

### Persistence and data ownership

Fabric attachments, NeoForge attachments, Cardinal Components, AE2 services, TFC data managers, and ProjectRed data components model durable state behind typed owner/provider contracts. For every persistent value record owner, serialization, migration, synchronization, invalidation, respawn/copy behavior, and reset rules. Static fields are not persistent gameplay storage.

### Mixins and compatibility

Sodium and Lithium organize narrow optimizations by feature and target behavior. ModernFix’s mixin plugin adds configuration, stability levels, foreign-mixin rejection, and compatibility disables. Iris, ImmediatelyFast, and Valkyrien Skies isolate compatibility families.

Review every injector/redirect/wrapper/accessor for target, descriptor, remap boundary, expected count, fallback behavior, side separation, and hidden state. A development launch is evidence only for that mapped path; it does not prove production remapping, dedicated-server safety, or unchanged-client compatibility.

### Rendering and client boundaries

Sodium, Iris, ImmediatelyFast, Create, GeckoLib, Curios, ProjectRed, MTR, Valkyrien Skies, and Jade separate some combination of state extraction, culling/visibility, model selection, transforms, render submission, animation, and UI/layout. Keep client-only classes out of common and dedicated-server paths. Treat renderer wrappers and transformed coordinate spaces as compatibility-sensitive code.

### Datagen, codecs, and worldgen

BOP, Create, AE2, TFC, Better Caves, and NeoForge tests use generated models/recipes/loot/tags/biome modifiers and codec-backed configuration/worldgen. Prefer datagen for repetitive assets and codecs for data crossing datapacks, registries, packets, saves, or configuration. Add round-trip and invalid-input tests for important codecs.

### Configuration and performance

ImmediatelyFast separates persisted config from validated/derived runtime config, then applies hardware/mod conflict overrides. ModernFix tracks option provenance and stability. Performance claims still require matched before/after profiling; source inspection only identifies a candidate hot path. Good optimizations have a small scope, vanilla fallback, compatibility kill switch, and explicit workload evidence.

### Testing

AE2 demonstrates broad unit coverage for inventories, stacks, grid services, crafting, codecs, GUIs, and APIs. Create, Fabric API, NeoForge, Lithium, JEI, MTR, Curios, TFC, and CCA demonstrate GameTests, test mods, asset/model checks, and loader integration fixtures.

Use layered evidence: pure unit tests → codec/data tests → GameTests → test-mod integration → asset validation → disposable packaged client/server probes. Test-file presence is not a passing test result.

## Research output gates

- The exact enumerated count matches the request.
- Every repository has a canonical URL, branch, and local HEAD.
- Representative source and tests were actually read.
- Version/loader differences are explicit.
- Repository facts, source observations, inferences, unknowns, and runtime claims are separated.
- Full builds/tests are claimed only when actually run.
- The report has reproducible evidence paths and a verified hash.

## Evidence boundary

Repository/source inspection establishes what exists at the inspected revision. It does not establish that a particular JAR is deployed or loaded, that a modpack is compatible, or that an optimization improves FPS/MSPT. Keep repository research, build verification, artifact verification, runtime verification, and release authority separate.

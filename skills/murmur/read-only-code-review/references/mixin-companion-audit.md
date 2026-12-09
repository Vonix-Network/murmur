# Forge Mixin Companion vs Full Fork Audit

Use this reference when deciding whether a Minecraft/Forge optimization set can be detached from a mod implementation and shipped as a standalone companion without bundling target classes.

## Decision rule

Classify each optimization by **bytecode locality**, **target dependency**, and **state coupling**. A companion can target classes supplied by the real mod, but every Mixin class still has compile-time references to those target types; `compileOnly`/`runtimeOnly` dependencies prevent bundling but do not remove binary/version coupling.

A full optimization set is not practically companion-grade when it requires many method rewrites, new persistent state, mutable scratch objects shared across loops, or changes to lifecycle/serialization/network behavior. Those changes are usually safer in a source fork or replacement artifact.

## Read-only audit sequence

1. Pin both repositories, exact HEAD/base, dirty/untracked scope, and target MC/Forge/Java/mod versions.
2. Read exact history diffs, not only changelogs. Separate pure-performance commits from gameplay, deadlock, networking, spawn, or UX changes.
3. Inventory the current companion JAR and source. Confirm no target implementation packages/resources are bundled.
4. Inspect build metadata: `compileOnly` vs `implementation`, runtime dependencies, Mixin plugin/refmap, exact `mods.toml` ranges, client/common config split, and package allowlists.
5. Map every optimization to its target method and required Mixin mechanism.
6. Run read-only gates: compile/tests, package/JAR inventory, `git diff --check`, and a runtime log/crash scan for Mixin application and refmap failures.
7. Report a family matrix and distinguish technical possibility from maintainable/release-grade feasibility. Do not claim acceptance from build success.

## Injector suitability matrix

- **ModifyConstant**: best for isolated math/threshold constants when the same literal has no other meaning.
- **ModifyArg**: good for supplying an already-computed value to an otherwise unchanged call.
- **Redirect**: good for one redundant method call or allocation, but ordinal/descriptor matching becomes fragile when repeated call sites exist.
- **ModifyVariable**: conditional; depends on stable local-variable tables and compiler/decompiler output.
- **Inject**: good for narrow early returns, cadence gates, and method-head substitutions. Preserve evaluation order and clear stale state when skipping a scan.
- **Accessor/Shadow**: exposes existing private/protected state only. It does not provide the algorithmic rewrite or new state needed by many optimizations; use `@Unique` for new fields.
- **Local capture**: high fragility. Local layouts are compiler-generated and can shift with mappings/toolchains.
- **Overwrite**: often the only clean way to replace loops, stream pipelines, pathfinder algorithms, particle render methods, or large tick/travel methods, but effectively creates a version-fragile partial fork.

## Typical family classifications

| Family | Companion tendency | Why |
|---|---|---|
| Renderer supplied-texture reuse | High | Narrow method-head return using an existing argument. |
| Nearby-entity scan cadence | Medium | Head injection plus Shadow fields; interval changes timing/RNG. |
| Distance comparison to squared distance | Medium | Safe only when result is comparison-only, not reused as scalar. |
| Local getter/lookup caching | Low–Medium | Many are intra-method local rewrites, not naturally expressible with stable injectors. |
| Navigation re-plan gating | Medium/Low | Requires counters and lifecycle reset semantics. |
| ResourceLocation/Vec3 allocation removal | Medium for isolated sites, low at scale | Redirects work individually; dozens of targets become brittle. |
| MutableBlockPos scratch reuse | Low | Requires new per-instance state and strict non-escape/aliasing guarantees. |
| Pathfinding neighbor/loop rewrites | Low | Algorithm/control-flow replacement usually needs overwrite. |
| Projectile ray-march scratch state | Low–Medium | Mutable positions, nested loops, and rare immutable escape paths must remain exact. |
| Particle render consolidation | Low | Static mutable caches and render-thread assumptions; method bodies differ. |
| Network/config hot-path caching | Medium | Preserve side checks, packet order, and protocol behavior. |
| Spawn/worldgen/stream-to-indexed-loop rewrites | Low | Structural loop replacement is not a good injector use case. |
| Chunk/deadlock behavior | Separate/high risk | Safety/thread/chunk semantics are not ordinary pure optimizations; keep separate. |

## High-risk checks

- Exact Mixin descriptors and refmap: a missing refmap can cause `No refMap loaded` and target lookup failures such as unresolved obfuscated `canUse` names.
- Required injectors: `require = 1` intentionally fails closed, but one signature drift can prevent the whole config from loading.
- AI cadence: skipping `canUse` can alter RNG consumption and activation timing; clear `lookAt`/`partner` to prevent stale references.
- Mutable scratch state: never share one mutable position across logically concurrent probes or let it escape where an immutable `BlockPos` is expected.
- Navigation counters: reset in the same lifecycle points as the original goal state; gating only `moveTo` can desynchronize movement flags and target state.
- Client side isolation: renderer/model/particle mixins belong in the client section and must not load client-only types on a dedicated server.
- Persistence/wire contracts: do not alter NBT keys, SynchedEntityData order, registry IDs, packet IDs, or config keys while extracting optimizations.
- Artifact/runtime closure: a clean compile or source-set dev boot is not proof that the packaged companion JAR loads and applies in an isolated user-style runtime.

## Evidence wording

Use three separate labels: **technically expressible**, **maintainable as a companion**, and **verified in the inspected lane**. A build/JAR audit can verify companion packaging; it cannot prove zero gameplay drift or full runtime coverage. Report exact commands, paths, commits, and observed Mixin logs/crashes. Keep the review read-only and do not turn a feasibility matrix into release acceptance.

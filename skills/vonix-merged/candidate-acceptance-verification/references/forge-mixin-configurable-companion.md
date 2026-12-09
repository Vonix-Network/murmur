# Forge Mixin configurable-companion review notes

Use this reference for Minecraft 1.18.2 / ForgeGradle 5.x standalone companions that expose gameplay-affecting cadence controls.

## Remapping contract

- Inspect the exact pinned upstream JAR with `javap -p -s -c` before writing selectors. For ForgeGradle userdev, write source/development method names (`tick`, `canUse`, `stop`, `applyEffectTick`) with normal Mixin remapping so the generated refmap resolves them to production names such as `m_8037_`, `m_8036_`, `m_8041_`, `m_8119_`, and `m_6742_`.
- Do not set `remap=false` on an entire redirect merely because the third-party IoB invocation target lacks a mapping. Keep the enclosing method selector on normal remapping and set `remap=false` only on the `@At` target when that target is an unmapped third-party method. Verify the refmap contains every production selector.
- Never mix development and production selectors in a `remap=false` method array. It can compile, emit warnings, or appear to work in userdev while failing in the packaged production namespace.
- Boolean `canUse()Z` injections require `CallbackInfoReturnable<Boolean>`, not `CallbackInfo`.
- Set `expect` from exact bytecode invocation counts and keep `require=1`; a stale expected count is a review defect even if injection still happens.

## Configuration truthfulness

- Derive “upstream/normal” values from the exact original bytecode, not intuition or a prior fork's config. In the validated IoB 1.2.0 example, egg temperature checks are already 20 ticks, shock particles are already 8 ticks, and shock damage is a separate fixed 20-tick constant. The optimized defaults for those two visual/progression controls therefore preserve upstream values; setting them to 1 increases work and changes timing.
- Every gameplay-affecting key needs: optimized default, upstream-equivalent value, range, tradeoff, and a documented restoration value. Keep checked-in fixture comments semantically aligned with generated Forge comments.
- Keep unconditional renderer/fixed-resource changes separate from configurable cadence changes. Do not claim a full optimization port when uncertain families (RNG, pathfinding, state/lifecycle, network protocol, spawning/worldgen, deadlock/compatibility) are deferred.

## Fresh runtime and artifact gates

- A ForgeGradle `runServer` may load `build/classes/java/main` and `build/resources/main`; its `Done (...)` line proves source-set boot, not that the frozen JAR in `build/libs` was loaded. Record the classloader/source roots and keep packaged-JAR boot separate. A client runtime gate is also separate from a dedicated-server gate.
- After every source, docs, metadata, config, or build edit: rebuild, recompute size/SHA-256, rerun deterministic gates, and issue a successor pin. Never reuse a Sol report or runtime log from a prior byte stream.
- Independent Sol must inspect the exact final artifact and return a complete structured verdict. Sol PASS is advisory acceptance evidence only; it does not authorize GitHub push/release or any other external effect.
- Do not make quantitative performance claims from build success, mixin application, server readiness, or fixtures. Require repeated matched profiling with the same workload, world/entity population, warmup, duration, hardware/JVM, and measurement method.

## Minimal evidence matrix

1. Exact original JAR bytecode and method/invocation counts.
2. Refmap mappings for all common gameplay mixins.
3. Clean forced Gradle build with package, config, and focused bytecode fixtures.
4. Fresh Forge common runtime with all common mixins applied and no injection failures.
5. Fresh client runtime for client-only mixins, or an explicit missing-gate blocker.
6. Archive ownership audit: no bundled upstream/deadlockfix classes/resources.
7. README/config/CANDIDATE-REPORT consistency read-back.
8. Exact final artifact hash/size and independent Sol verdict.
9. Separate owner-authorized GitHub publication and remote asset hash read-back.

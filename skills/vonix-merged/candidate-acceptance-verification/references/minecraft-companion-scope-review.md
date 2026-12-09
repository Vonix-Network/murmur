# Minecraft Performance Companion Scope Review

Use when converting a broad optimized-fork history into a standalone Forge mixin companion for an existing mod.

## Scope classification

Review each historical optimization wave independently. A fork-level source optimization is not automatically a safe companion mixin. Classify each wave as `INCLUDE`, `EXCLUDE`, or `DEFER` based on:

- injection narrowness and exact target descriptors;
- lifecycle and RNG impact;
- common/server versus client-only side boundary;
- whether a method overwrite or coupled state rewrite is required;
- measurable targeted value;
- coexistence with separate safety/deadlock companions.

Keep deadlock fixes, compatibility adapters, UX/spawn behavior, packet wrappers, and other behavior changes outside the performance companion unless separately scoped and reviewed.

## Safe first family

Prefer narrow client-only renderer argument replacements over method overwrites. For GeckoLib-style renderers where `getRenderType(..., ResourceLocation textureLocation)` redundantly calls `getTextureLocation(animatable)`, use a client-only `@ModifyArg` targeting `RenderType.entityCutoutNoCull(ResourceLocation)` and return the existing `textureLocation` parameter. Require exactly one match (`require=1`, `expect=1`) and verify all intended renderer classes.

## Cadence warning

A mixin at the head of `canUse()` that cancels the entire method is not an upstream-equivalent micro-optimization. It changes activation timing and may change shared RNG consumption. Default cadence must be `1` when parity is required; intervals above `1` are explicit opt-in tuning. Test goal lifecycle, RNG sequence, save/load, reload, and world transitions. Remove `@Pseudo` when the target dependency is mandatory and exact: missing targets should fail fast.

## Architecture

Use one standalone companion JAR with internally separate common/server and client mixin configurations. Keep the original base mod mandatory and any deadlock-fix companion optional and separate. Use compile-only base-mod/dependency inputs; never bundle their classes, assets, data, mixins, or refmaps. Enforce a strict exact-output archive allowlist.

## Required gates

1. Compare every target class/method/field descriptor and relevant instruction fingerprint against the pinned upstream JAR.
2. Validate mixin declarations bidirectionally and inspect production transformed classes/logs.
3. Boot the exact candidate JAR with the original base mod, then with the optional deadlock companion.
4. Keep default behavior/lifecycle tests separate from build/package tests.
5. Keep client rendering/particle runtime tests separate from dedicated-server classloading.
6. Measure identical seeded worlds, JVM, warmup, population, camera/workload, and repeated A/B windows. Require targeted allocation/CPU evidence plus MSPT/frame-time/GC non-regression before claiming performance improvement.

## Candidate-identity rule

After any source, config, documentation, packaging, or artifact change, issue a successor pin and rerun parent gates plus independent verification. A successful runtime log for a payload-identical but byte-different JAR does not satisfy exact-artifact runtime evidence.

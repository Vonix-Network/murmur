# Forge Mixin companion review patterns

Use this reference when reviewing a standalone Forge Mixin companion or a performance-only port against a pinned third-party mod.

## Candidate pin

Record all of the following before inspection:

- exact repository path and source commit/tree state;
- exact upstream dependency JAR and its SHA-256;
- exact packaged candidate JAR and its SHA-256/size;
- Minecraft, Forge, Java, loader mappings, and refmap configuration;
- allowed/denied patch families and dirty-tree policy.

A worker report, build exit code, or source presence is not acceptance evidence.

## Mixin correctness sweep

For every mixin, inspect:

1. target class and side (common versus client);
2. method name and descriptor;
3. `remap` boundary: third-party IoB selectors may need `remap=false`, while Minecraft/Forge-mapped enclosing selectors normally need ordinary remapping;
4. injection kind and callback type, especially `CallbackInfoReturnable` for boolean-returning methods;
5. `expect`/`require` counts against the exact pinned bytecode;
6. redirect return value and argument semantics;
7. `@Unique` state initialization, overflow behavior, and reset at the correct lifecycle boundaries;
8. whether the skipped call carries state changes, RNG, side effects, or ordering dependencies;
9. config reload/thread-safety and client/server value parity;
10. production refmap output and packaged runtime activation.

A userdev launch can prove only the mapped development path. It does not by itself prove the packaged production artifact.

## Performance-companion boundary

Prefer narrow `@Redirect`, `@Inject`, `@ModifyConstant`, `@ModifyArg`, or equivalent changes with exact descriptors. Reject broad overwrites unless equivalence is demonstrated. Keep deadlock/chunk safety, network protocol, spawn/worldgen, pathfinder substitution, shared mutable scratch state, dynamic resource selection, and uncertain timing changes out of a no-drift companion unless separately pinned, configured, and proven.

If a historical fork optimization cannot be represented without broad replacement or behavior-sensitive control flow, document it as deferred rather than approximating it.

## Runtime and release evidence

Run deterministic source/package fixtures, inspect refmaps and archive contents, and exercise the exact packaged candidate against the pinned production dependency where feasible. Preserve a durable log for each runtime gate. Do not make quantitative performance claims from build success, mixin application, startup completion, or model confidence; require repeated matched CPU/MSPT/allocation or frame-time profiling.

## Common repair traps

- Hard-coding production-obfuscated names with `remap=false` can make userdev compilation pass while breaking development runtime; use source/development selectors where normal remapping is intended.
- Using development names with `remap=false` can make a packaged production artifact fail; use the pinned production selector only where the target is deliberately unmapped.
- Putting `remap=false` on an entire redirect can suppress remapping of the enclosing Minecraft/Forge method selector; split the enclosing selector and third-party target remap responsibilities.
- An `expect` count must match the exact original bytecode, not an estimate from source appearance.
- Documentation must reflect the pinned upstream defaults; do not describe a setting as a performance optimization when the upstream value already matches it.

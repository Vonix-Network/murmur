# Complete Functional-Port Gates

Use this reference when a version/loader port must be complete rather than merely buildable.

## Implementation-before-review sequence

1. Freeze the target cell: Minecraft version, loader/version, mappings, Java, Gradle/plugin versions, dependencies, source root, and isolated staging path.
2. Inventory the source of truth: functional Java/Kotlin sources, resources, metadata, mixins, configs, registries, events, commands, networking, persistence, permissions, optional integrations, and loader entrypoints.
3. Ensure every functional source is in the target compile source set. Quarantined directories such as `src/ported`, `src/port-pending`, or `pending` are not implementation evidence unless the build explicitly compiles them and the source/content parity is proven.
4. Remove scaffold-only entrypoints and placeholder behavior. Search for names/comments such as `Minimal*EntryPoint`, `TODO`, `FIXME`, `not fully mapped`, `intentionally blank`, unsupported stubs, and empty event/mixin adapters; classify each finding rather than assuming it is harmless.
5. Run a fresh clean full-source compile and package. Record task names, exit code, warnings, and artifact paths. A successful compile of one or a few entrypoint classes is only toolchain evidence.
6. Inspect the produced archive independently of Gradle output: count expected functional classes, verify representative classes from each subsystem, resources, `META-INF` metadata, mixin configs, dependency/nested-jar metadata, and source/artifact parity where applicable.
7. Run runtime gates on the exact server-side target: dedicated-server boot, mod discovery, lifecycle/event registration, commands, persistence reload, permissions, networking/integration paths, mixins, and compatibility with the named modpack. If a gate is unavailable, report it as an external blocker, not as a pass.
8. Only after implementation and deterministic gates pass, run an independent verifier against the pinned candidate. Any source/build/metadata/generated-artifact change invalidates prior review evidence; rerun fresh gates.

## Evidence rules

- Worker reports, review prose, confidence, source presence, and build exit status are not acceptance evidence by themselves.
- Candidate identity must include the exact staging root and current path/content inventory; stale or scope-mismatched reports fail closed.
- Do not deploy, publish, push, restart, or mutate live state based on port acceptance. Those effects require separate owner authority.

## Common failure pattern

A generated target can produce a valid jar while compiling only a minimal loader entrypoint and leaving the real source under a quarantined directory. Detect this by comparing source inventories with compiled class entries and by scanning the archive for representative subsystem classes. Treat such a candidate as incomplete even when `build` returns success.
# NeoForge 26.1.x porting gates

Use for Minecraft `26.1.x` / NeoForge `26.1.2.93+` port candidates, especially migrations from Architectury Loom or older multi-loader templates.

## Toolchain facts observed in the porting session

- `net.neoforged:neoforge:26.1.2.93` resolves from the public NeoForge Maven repository.
- The NeoForge 26.1.x line uses Java 25 and Gradle 9.2.0 in the official NeoForge/ModDevGradle material.
- The official build architecture is ModDevGradle: `net.neoforged.moddev`, `neoForge { version = ... }`, `mods { ... sourceSet sourceSets.main }`, and explicit Jar-in-Jar declarations where needed.
- Exact plugin versions must be pinned and verified against public Maven metadata; do not infer them from a legacy Loom project.

These facts are evidence for the lane used in the session, not a substitute for rechecking the exact target version.

## Required candidate checks

1. Preserve the old lane. Add a fresh target directory rather than mutating the existing 1.21.x source tree.
2. Pin Minecraft, NeoForge, Java, Gradle, ModDevGradle, mappings, Architectury/API companion versions, and dependency policy.
3. Build the exact target in an isolated invocation. A clean compile is necessary but insufficient.
4. Inventory functional sources before and after compilation. Compare expected Java/resource/mixin files with the primary JAR and sources JAR.
5. Inspect `META-INF/neoforge.mods.toml`, mixin JSON, manifest, Jar-in-Jar metadata, and nested dependency ownership.
6. Reject a candidate if the compiled artifact contains only a bootstrap class while functional sources are hidden under an excluded directory such as `src/ported` or `src/port-pending`.
7. Treat a valid nested dependency set as packaging evidence only; it does not prove the mod's own functionality.
8. Require a separate dedicated-server launch and user-path tests before runtime acceptance. Build success and artifact presence do not prove Better Minecraft compatibility or live-server health.

## Known false-green pattern

A quick migration can produce a correct Java 25/NeoForge artifact with valid metadata and a minimal `@Mod` entry point while leaving all commands, persistence, event handlers, Discord/Fluxer bridges, permissions, and mixins outside the compiled source set. This is a **toolchain scaffold**, not a port. Report it explicitly as rejected rather than “partially ready” or “production-ready.”

## Reporting

Report separately for each mod: candidate path and hash; toolchain gates; source-to-artifact inclusion; metadata/mixin/dependency gates; functional status; unavailable runtime evidence; and effect authority. Never deploy or publish from this gate.

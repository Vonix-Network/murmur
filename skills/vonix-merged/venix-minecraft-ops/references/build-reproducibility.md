# Build Reproducibility

`applies_to`: Gradle-based Minecraft development; plugin/loader coordinates remain version-sensitive.
`source_fetched_utc`: 2026-08-07T02:28:44Z
`primary_sources`: https://docs.gradle.org/current/userguide/toolchains.html ; https://docs.gradle.org/current/userguide/dependency_locking.html

## Pin

Commit and use the Gradle wrapper. Declare a Java toolchain and verify the runtime used by the build. Pin loader/plugin/mapping/API/dependency versions and repositories; reject floating `+`, unbounded ranges, and `latest` on release paths. Use dependency locking or an equivalent immutable resolved graph where supported.

## Candidate proof

Record target matrix, clean checkout/reproducible command, dependency resolution result, artifact names and hashes, tests, and boot logs. A compile-only result does not prove runtime compatibility. Keep build caches and credentials out of artifacts.

## Research boundary

Gradle’s current documentation explains generic toolchains and locking; Minecraft plugin compatibility still belongs to the current Forge/NeoForge/Fabric/Architectury docs and exact template line. Load `developer-build-delivery-baseline` for scratch/build/delivery authority.

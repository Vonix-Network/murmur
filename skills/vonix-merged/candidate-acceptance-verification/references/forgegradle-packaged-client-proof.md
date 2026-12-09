# ForgeGradle packaged-client proof

Use this when a ForgeGradle 5.x `runClient` task must prove an exact release JAR rather than an exploded development source set.

## Evidence contract

A copied JAR in `run/mods` is insufficient if the generated launch command also contains a userdev mod coordinate for `build/classes/java/main` and `build/resources/main`. The runtime log must show the exact candidate filename/version from `run/mods`, and the source roots must not be the acceptance path.

## Disposable harness

1. Copy the project to a temporary verifier workspace; never alter the release repository for the harness.
2. Remove every `minecraft.runs.*.mods { ... source ... }` entry from the temporary build configuration, including entries in both the primary and auxiliary source sets.
3. If ForgeGradle still emits a required empty coordinate, create empty placeholder directories only in the temporary workspace; do not add product classes/resources to them.
4. Put the exact pinned JAR in `run/mods`.
5. Use ForgeGradle's exact mapped runtime dependencies for the target lane (`*_mapped_official_<mc-version>`), not raw compile/download JARs. Raw IoB/GeckoLib files can fail with `NoSuchMethodError` before mixin application.
6. Launch with the pinned Java version and the module-open/export flags required by the known-good Forge lane. Module-access failures from Netty are harness setup failures until those flags are matched.
7. Retain the client log, exact candidate hash, mod-list/path lines, and all mixin-application lines.

## Lazy renderer targets

Client renderer mixins may not apply during idle startup. Add a disposable probe mod that loads every target renderer class during client setup. The probe is test-only and must not enter the release artifact. Require:

- exact packaged candidate version/path in the log;
- all common mixins plus every declared client renderer mixin applied;
- zero `Mixin apply failed` and zero fatal client lifecycle errors;
- exact JAR hash in the pin matching both the local artifact and `run/mods` copy.

## Invalidation rule

Any source, metadata, documentation, build, or release-note change can alter the final JAR or candidate identity. Rebuild, recopy, repin, rerun the packaged client/server gates, and obtain a fresh independent review. A prior Sol result is stale after the byte stream changes.

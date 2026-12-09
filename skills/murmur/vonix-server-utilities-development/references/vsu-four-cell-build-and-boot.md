# VSU four-cell build and boot

## Provenance

Distilled from `@session:default/20260623_201336_33cb07` and the related VSU verification session `@session:default/20260623_185750_b1f047`. These are historical lessons; re-check the live repository and exact dependency versions before acting.

## Cell matrix

The historical VSU project used four templates:

| Minecraft | Loader cells | JDK baseline from the session |
|---|---|---|
| 1.18.2 | Fabric + Forge | Java 17 |
| 1.19.2 | Fabric + Forge | Java 17 |
| 1.20.1 | Fabric + Forge | Java 17 |
| 1.21.1 | Fabric + NeoForge | Java 21 |

Treat each output as an independent binary. Do not infer the NeoForge cell from a Forge build.

## Build sequence

1. Read `gradle.properties`, `settings.gradle`, root and cell build files, metadata, mixin JSON, resources, tests, and changelog.
2. Record the current VSU version and Git status.
3. Select the correct JDK for the exact cell.
4. Run the cell's checked-in wrapper compile/build.
5. Inspect the primary artifact, not only `build/libs` directory presence.
6. Record exit code, byte count, SHA-256, metadata, representative functional classes, mixin/resource paths, and dependency closure.

Use `./gradlew build` only as the project supports it. If the project exposes narrower tasks, run them first and then the full build.

## Shadow and module collision rules

Shadow relocation is not automatically safe:

- Relocate ordinary library packages only when runtime service/resource behavior is preserved.
- Inspect module metadata and exported packages. An unrelocated SLF4J package can collide with the host module system.
- Do not assume a native library can be relocated. The historical VSU boot investigation found that `sqlite-jdbc` native JNI bindings can remain tied to the original `org.sqlite` class names after Java-package relocation. Treat native SQLite relocation as blocked until the exact driver packaging strategy is proven.
- A relocation fix can solve one collision and reveal a second boot blocker. Rebuild and boot again after every packaging change.

## Mixin/resource rules

For every declared mixin/config/resource:

- verify the JSON is valid;
- verify the packaged path exists;
- verify manifest or loader metadata names the same path;
- verify target classes/method descriptors against the exact cell mappings;
- treat an empty placeholder config as a declared limitation, not feature proof.

A stale mod ID in a manifest or Gradle mixin declaration can make a valid source resource undiscoverable.

## Disposable boot

Use a local disposable server, exact modpack, exact Java, and fresh output log. Do not touch Pterodactyl for the first reproduction. Require:

- dependency resolution without missing-language or version errors;
- VSU entrypoint and integrations loaded;
- no fatal module, native, mixin, or linkage failure;
- `Done (` readiness;
- clean shutdown.

The historical VSU work also showed that a clean boot can still expose a later SQLite initialization failure. Read the deepest `Caused by` chain, not only the first VSU line.

## Evidence status

Use `BUILD_PASS`, `ARTIFACT_PASS`, `LOCAL_BOOT_PASS`, and `USER_PATH_PASS` separately. A build or boot result does not prove Tebex, live panel, retained-world, or production behavior.

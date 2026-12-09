# Architectury runtime removal on NeoForge-only targets

Use this when a NeoForge candidate still contains Architectury platform calls after functional source activation.

## Proven pattern

1. Inspect both `src/main` and any retained pending source tree. Only `src/main` is compiled unless the Gradle source set says otherwise.
2. If the target is NeoForge-only and no compiled code uses Architectury, remove the Architectury Maven repository and `implementation 'dev.architectury:architectury-neoforge:...'` declaration.
3. Centralize the config path in the main entrypoint:

```java
import net.neoforged.fml.loading.FMLPaths;

public static Path getConfigDirectory() {
    return FMLPaths.CONFIGDIR.get().resolve(MOD_ID);
}
```

4. Replace every compiled config access (initial load, subsystem persistence, reload) with the helper. Preserve the existing `<game dir>/config/<mod_id>` layout and directory creation behavior.
5. Run a clean full build, not only an incremental compile.

## Evidence gates

- `./gradlew clean build --no-daemon` exits 0.
- `./gradlew dependencies --configuration runtimeClasspath --no-daemon` contains no Architectury entry unless a declared runtime feature intentionally requires it.
- No `dev.architectury`/`architectury` strings in `src/main`, `build/classes/java/main`, `build/resources/main`, the main JAR, or the sources JAR.
- If `src/port-pending` or another non-compiled tree still contains old calls, report that scope explicitly; it is not evidence of a compiled runtime dependency.
- Report exact artifact paths and hashes only for artifacts produced by the verified build.

## Pitfall

A repository-wide grep can overstate the runtime problem because retained port-pending sources may be intentionally excluded from the active NeoForge source set. Conversely, scanning only Java source misses stale strings in class constant pools, resources, or packaged metadata; scan both source and compiled/package outputs.
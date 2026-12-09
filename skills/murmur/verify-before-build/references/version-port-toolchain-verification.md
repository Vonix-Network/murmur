# Version-port toolchain verification: NeoForge 26.1.x

Session-derived reference for multi-version Minecraft/NeoForge ports. Keep this as a reusable evidence recipe, not as a claim that every future target uses the same versions.

## Evidence sequence

1. Preserve the baseline: run `git status --short --branch` from the approved repository root and record that the old target lane is clean/dirty. Never reset or discard unrelated changes.
2. Inspect the baseline's `gradle.properties`, `settings.gradle`, root build file, platform build file, wrapper properties, metadata descriptors, and source/resource layout.
3. Query public Maven metadata and artifacts directly:
   - `https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml`
   - `https://maven.neoforged.net/releases/net/neoforged/neoforge/<version>/neoforge-<version>.pom`
   - `https://maven.neoforged.net/releases/net/neoforged/neoforge/<version>/neoforge-<version>.module`
   Extract the NeoForm version, published capability names, Gradle producer version, and JVM attributes.
4. Read official public source/docs for the target branch. For NeoForge 26.1.x, the official branch properties established `minecraft_version=26.1.2`, `java_version=25`, and ModDevGradle 2.x. The official `neoforged/ModDevGradle` README documents the `net.neoforged.moddev` plugin, `neoForge { version = ... }`, runs/mods declarations, and `jarJar(implementation(...))` packaging.
5. Use the official NeoForge wrapper version when the Maven module and target branch agree. For the 26.1.x target verified here, that was Gradle 9.2.0.

## Minimal target shape

A fresh target can be a single ModDevGradle project:

```groovy
plugins {
    id 'net.neoforged.moddev' version "${moddevgradle_version}"
}

java {
    toolchain.languageVersion = JavaLanguageVersion.of(25)
}

neoForge {
    version = '26.1.2.93'
    runs { server { server() } }
    mods { viscord { sourceSet sourceSets.main } }
}
```

Use target-specific `neoforge.mods.toml` with the actual loader and Minecraft ranges. Keep the old Architectury/Loom multi-project tree untouched until the target's minimal `tasks` and `build` gates pass.

## Port staging rule

Copying the full old source tree before compiler verification can produce misleading partial success. First prove the minimal entry point. Then copy the source to a clearly named tree such as `src/port-pending/java` while the active `src/main/java` contains only the compiling target adapter. This makes the resulting JAR honest: it is a scaffold artifact, not a claimed full feature port.

## Packaging gate

For ModDevGradle 2.x, use the supported Jar-in-Jar configuration:

```groovy
dependencies {
    jarJar(implementation('group:artifact:version')) {
        version { strictly '[preferred, next-compatible)' }
    }
}
```

Validate the built JAR with:

```bash
unzip -l build/libs/*.jar | grep -E 'META-INF/(neoforge.mods.toml|jarjar/|MANIFEST.MF)'
sha256sum build/libs/*.jar
```

A valid candidate should show `META-INF/neoforge.mods.toml`, `META-INF/jarjar/metadata.json`, and embedded dependency JARs. Do not infer successful relocation or embedding from Gradle task names alone.

## Structural API-change triage

When the old source fails on the target, group errors by API seam rather than patching line-by-line blindly. In the verified 26.1.2 target, compiler evidence showed:

- `ClickEvent` and `HoverEvent` became interfaces/factory-based and could not be directly constructed.
- `CommandSourceStack.hasPermission(int)` was removed/changed.
- Architectury lifecycle/event classes were unavailable without the old dependency and needed explicit NeoForge event adapters.
- Config path access through `dev.architectury.platform.Platform` was not available in the minimal target.

Quarantine these full-port sources, record the exact compiler errors, and report scaffold-build success separately from functional-port acceptance.

## Common reporting failure to avoid

A successful minimal JAR is not proof that Discord/Fluxer networking, TOML reload, server lifecycle, advancement events, or shaded runtime behavior is ported. The candidate packet must list those unresolved areas explicitly and must never present the scaffold as production-ready.

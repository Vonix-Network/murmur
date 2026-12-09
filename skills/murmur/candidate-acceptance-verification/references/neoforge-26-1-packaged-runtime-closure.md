# NeoForge 26.x packaged-runtime and JDBC closure

Use this reference for modern NeoForge release candidates where ModDevGradle development execution and production Jar-in-Jar execution may expose different classpaths.

## Required separation

Treat these as separate evidence channels:

1. **Source-set boot** — the development launcher reaches readiness using exploded classes/resources. This proves only the mapped development path.
2. **Packaged-artifact boot** — an isolated production-style NeoForge server discovers and initializes the exact primary JAR from `mods/`. This proves the packaged loader path.
3. **User-path evidence** — an unchanged client/player exercises the relevant feature. Server readiness and command registration do not prove command execution or client compatibility.

## Disposable packaged runtime

1. Pin exact Minecraft, NeoForge installer, Java major, primary JAR path, byte size, and SHA-256.
2. Create a disposable runtime outside the repository, preferably on persistent scratch storage when `/tmp` is constrained.
3. Install the exact NeoForge server using its official installer. Do not reuse a generated development `runServer` classpath as packaged proof.
4. Place only the exact candidate JAR in `mods/`; do not leave source-set injection or stale candidate JARs in the runtime.
5. Use an isolated port/world and explicit test-only EULA/server properties. Never touch a live server, world, player, or production config.
6. Launch with the pinned Java major and record the exact JAR selected by the runtime.
7. Require exact mod discovery, Minecraft/NeoForge identity, Guardian bootstrap, database initialization, required command registration, `Done`, no fatal/mixin/linkage failure after readiness, and clean `stop` shutdown.
8. Verify the test port is released and no server process remains.

## JDBC classloader closure

When a target lane removes or changes `additionalRuntimeClasspath`, inspect the effective dev/runtime dependency graph. A dependency under `jarJar` may be present in the production archive while absent from the development launcher. JDBC service discovery may also fail when the mod classloader does not automatically initialize the nested driver.

For a database-backed mod:

- verify the configured driver is owned by the intended runtime location;
- add the target-supported development `runtimeOnly` dependency closure when needed for `runServer`;
- explicitly initialize the configured JDBC driver from target bootstrap before the first `DriverManager` connection, failing clearly if unavailable;
- rebuild from scratch after the repair;
- rerun source-set boot and exact packaged-artifact boot;
- inspect the primary JAR and every nested Jar-in-Jar archive for driver classes and metadata.

Do not treat `jarJar` declaration, compile success, or a source-set boot as proof that the production JDBC path works.

## Artifact inspection matrix

For the exact primary JAR, independently check:

- ZIP/CRC integrity and duplicate entry names;
- embedded loader metadata, mod ID, version, Minecraft/NeoForge ranges, and server side;
- functional class inventory beyond the entry point;
- bidirectional mixin JSON-to-class closure;
- declared refmap presence and any runtime residual when absent;
- Jar-in-Jar metadata and nested dependency ownership;
- exact byte size and SHA-256 after the final build.

Any source, test, metadata, documentation, packaging, or runtime repair creates a successor candidate pin and invalidates earlier artifact/runtime/reviewer evidence. Acceptance, commit, push, tag, release, upload, and deployment remain separate effects.

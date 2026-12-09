# Direct packaged-classpath launch (Fabric)

Use this when a Gradle/Loom development run can only prove mixed provenance and the release candidate needs exact packaged-pair acceptance. It launches the exact release JARs on a hand-assembled loader classpath in a disposable server root.

## When to reach for this

A Loom `runServer` lane loads the project's own development output. Staging one release JAR into that run gives `PARTIAL_RUNTIME_PASS` at best, because the other artifacts and the game jar are still development-mapped. If the acceptance claim is "these two exact release JARs work together on a real server", assemble the classpath yourself so every mod entry is a hash-pinned release artifact.

## Assembling the classpath

1. **Game and loader.** Stage the vanilla server jar for the pinned version plus `fabric-loader-<version>.jar`. Both are ordinary classpath entries.
2. **Loader's own dependencies must be present as separate entries.** The loader JAR does not carry them. Missing them produces `NoClassDefFoundError` on loader-internal classes (`org.objectweb.asm.*`, `org.spongepowered.asm.*`, `net.fabricmc.mappingio.*`, `net.fabricmc.accesswidener.*`, `com.google.gson.*`) before any mod loads. Stage the resolved versions, not whatever happens to be newest in a cache.
3. **Include the intermediary mappings jar.** Without it the loader reports `NoSuchFileException` for the intermediary file during game setup.
4. **Include the full API/dependency closure for each mod.** For Fabric, the aggregate `fabric-api` marker jar is not enough; carry every resolved module at the pinned version. A mod that loads and then fails on a missing module has proven the classpath, not the candidate.
5. **Mods go in the mods directory, not on the classpath.** Unless the loader is invoked in the development configuration, the loader discovers mods from the mods directory; putting them on the classpath silently contributes nothing and yields a boot with no mods loaded.
6. **The launcher main class is `net.fabricmc.loader.impl.launch.server.FabricServerLauncher`.** Confirm it against the exact loader jar under test with `unzip -l` rather than assuming from a previous loader version.

## Exclusions that matter

When reusing a resolved dependency list from a development lane, exclude entries that are development-only or that duplicate a manual entry:

- a development game jar such as a `*-merged-intermediary` Loom artifact (`minecraft-merged-intermediary`, `minecraft-server-intermediary`): it is a mapped game build, not the vanilla server jar;
- the loader jar if you are already adding it explicitly.

Record every exclusion with its reason in the evidence file. An unexplained exclusion is indistinguishable from a silently dropped dependency.

## Evidence to capture

Write and hash a runtime manifest before launch containing: runtime ID, candidate IDs and commits, the exact byte count and SHA-256 of every staged artifact (server, loader, API, each candidate), classpath entry count, excluded entries with reasons, Minecraft/loader/Java versions, loopback port, and `online-mode=false`.

Then record observed runtime facts separately from process state: each candidate discovered, candidate initialization, command registration, database/config readiness, negative-path behavior, the real `Done` readiness line, clean shutdown, exit code, and a fatal-marker scan. Hash the captured log.

## Interpreting the result

- `PASS` only when every claimed release artifact is on the classpath, discovered by the loader, and hash-matched, and the real readiness marker is reached cleanly.
- A boot where the candidate mod never appears in the loader's mod list is a classpath or staging defect, not a candidate pass.
- Verify the runtime exited and released its port before reporting; a lingering process makes the result unreproducible.

## Pitfalls

- **`NoClassDefFoundError` on a game class from a mod entry** means that mod's bytecode is not remapped to the loader's namespace. Fix the mod's build (see the Fabric remap rule in SKILL.md); do not paper over it with classpath ordering.
- **A successful `Done` with one dev artifact and one release artifact is not packaged-pair acceptance.** Report it as partial and name the artifact that was not exact.
- **Adding a mod to the classpath instead of the mods directory** produces a clean boot with no mods, which reads like a pass. Check the loader's own `Loading N mods` list and require the candidate IDs to appear there.

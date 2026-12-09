# Companion-style multi-cell build: real adapters vs. packaged stubs

Applies to any Vonix companion/paired mod that mirrors a public mod's MC/loader matrix (e.g. the private VSU Companion mirroring VSU's 9 cells) and to auditing whether a multi-JAR release is genuinely functional.

## Verifying a multi-cell delivery is NOT stub-built

A "9 jars" / "all N cells" release can ship N jars where every cell is just the shared `common` classes + a per-version metadata file + a stub adapter. Check before trusting a functional claim:

- Open the cell JAR (`unzip -l`). A real adapter class is small but registers lifecycle/join/quit events. A stub is ~11 lines and 300-700 bytes compiled — a `@Mod`/`ModInitializer` constructor or `onInitialize` that calls `init(null, null)` with **no event registration**.
- Compare byte sizes across cells. A genuine per-version port differs per version; stub-built cells are all near-identical size.
- A repo `NON_RELEASE_EXPERIMENTAL.md` (or similar) listing excluded cells as "source-only historical references" is an explicit statement those cells were never release-built with real hooks. Do not report excluded cells as delivered ports.
- A manifest listing `experimental_cells` alongside `retained_cells` while `settings.gradle` only includes the retained ones proves the experimental cells were not built as functional Gradle subprojects — `stageReleaseArtifacts` only staged real subprojects.

Rule: a cell is a real port only if its adapter registers the same lifecycle/player hooks the retained cells use AND is compiled against that version's real loader API. Packaging common + a stub + metadata is not a port.

## Owner expectation for companion matrix parity

When the owner asks that "all versions support all features 1:1 as they can", the bar is full parity with the retained cells: server-start/stop, player join/quit, transport, rank sync, LuckPerms reconcile, expiry/unlink, rate-limit/retry. No stub or degraded legacy cell is acceptable. Any previously stub-built cell is therefore net-new work, not a port of existing code — set scope/time expectations accordingly.

## API portability across legacy MC versions

- **Fabric 1.18.2 / 1.19.2 / 1.20.1**: `net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents` (SERVER_STARTING/STOPPING) and `net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents` (JOIN/DISCONNECT) are stable across these versions; a working 1.21.1 Fabric adapter is byte-identical for them. `ServerPlayer.getUUID()`/`getName().getString()` stable.
  - The Fabric cell's `fabric.mod.json` MUST declare `"fabric-api": "*"` in `depends` when the adapter uses Fabric API event classes; loader-only dependency is insufficient.
- **Forge 1.18.2 / 1.19.2 / 1.20.1**: raw Forge events are mostly stable: `net.minecraftforge.common.MinecraftForge`/`EVENT_BUS`, `event.server.ServerStartingEvent/ServerStoppingEvent`, `event.entity.player.PlayerEvent.PlayerLoggedInEvent/PlayerLoggedOutEvent`, `fml.loading.FMLPaths.CONFIGDIR`. These use `net.minecraftforge.*` — NOT `net.neoforged.*` (the 1.21.1 NeoForge cell).
  - **PlayerEvent API drifts at 1.19.2**: in Forge 1.18.2, `PlayerLoggedInEvent`/`PlayerLoggedOutEvent` expose `getPlayer()`. In 1.19.2+ (and 1.20.x) they expose `getEntity()` (from the `EntityEvent` base), returning `Player`. Write the 1.18.2 cell with `getPlayer()` and the 1.19.2/1.20.x cells with `getEntity()`; do NOT assume one form is universal across the whole Forge matrix (verified against an existing multi-version mod's event handlers).

So the adapter Java is highly portable; the real per-cell work is the Gradle toolchain, not the source.

## Build: standalone per-cell Gradle project (Loom-version isolation)

Folding multiple Loom/ForgeGradle versions into one root build is fragile. Mirror the proven CI pattern (what VSU's own release CI uses): **one isolated Gradle project per cell**, each with its own `settings.gradle`, run under Gradle 8.10.2.

- Fabric cell build.gradle: apply `fabric-loom` with a version matching the MC era, `minecraft <ver>`, `loom.officialMojangMappings()`, `modImplementation fabric-loader` + `fabric-api <ver>`, `compileOnly net.luckperms:api:5.4`, `implementation gson`. Set `main.java.srcDirs` to BOTH the local `src/main/java` AND the shared `common` source root so the final JAR bundles adapter + common classes; set `jar`/`remapJar` archiveBaseName to the cell name + version.

### Match the bytecode level to the target SERVER JVM, not the retained cells

The shared `common` module is Java-11-API-compatible (`String.isBlank`, `Set.of`, `java.net.http`) and compiles clean at any of 11/17/21 — so it is NOT the deciding factor. The deciding factor is the **runtime JVM of the target server**:
- Legacy cells (MC 1.18.2 / 1.19.2 / 1.20.1) run **Java 17** servers → compile with `sourceCompatibility/targetCompatibility = VERSION_17` and `options.release = 17` (bytecode major 61).
- 1.21.1+ cells run **Java 21** servers → `release 21` (major 65) is fine there.

A legacy cell compiled at `release 21` produces a JAR that the Java-17 server crashes on with `UnsupportedClassVersionError` at load — the build succeeds but the artifact is unusable. Verify the bytecode level before delivering: `javap -v <adapter class>` → expected `major version: 61` for legacy cells, and NEVER 65.

If a cell was built at the wrong level, run `clean` before rebuilding — incremental compilation keeps stale high-bytecode classes in `build/classes`.

### Loom version vs fabric-api: pick by dependency era

Loom version must support the `mixin.remap` value in the resolved fabric-api. Loom 1.4.6 (right for MC 1.18.2) fails the 1.20.1-era cell (fabric-api 0.92.9+) with `This version of loom does not support the mixin remap type value`. Use Loom 1.4.6 for 1.18.2, and bump to Loom 1.7.4 for cells whose fabric-api is newer. Each fabric cell's `fabric.mod.json` must declare `"fabric-api": "*"` when the adapter uses Fabric API event classes.

### Forge cells

Use ForgeGradle for the exact Forge string (e.g. 1.18.2-40.3.11, 1.19.2-43.5.1, 1.20.1-47.4.10), Java 17 toolchain, `mappings channel: 'official', version: '<mc>'`. If Gradle 8.10.2 is incompatible with that ForgeGradle, fall back to a Gradle 7.5.1 distribution and record which was used.

### Duplicate loader metadata resource

Both Loom and ForgeGradle inject a default `fabric.mod.json` / `META-INF/mods.toml`, which collides with the one under `src/main/resources` and fails `processResources` with "Entry X is a duplicate". Set `duplicatesStrategy = DuplicatesStrategy.EXCLUDE` on `jar`, `remapJar`, and `processResources` in every cell build (and on `jarJar` in Forge cells).

### Gradle heap for Loom remap

Loom's remap/config phase can throw `Java heap space` on a default heap. Add `org.gradle.jvmargs=-Xmx3G -XX:MaxMetaspaceSize=1G` in each cell's `gradle.properties`.

Run each cell's build with `--no-daemon` (sequential, not parallel) to avoid cross-cell daemon/cache contention. Because the shared `common` module has no Minecraft deps, compile it once and reuse across cells when possible.

## Where the legacy toolchains live locally

The Gradle cache already contains fabric-loom 1.18.2/1.19.2/1.20.1 and Forge lang userdev for 40.3.11/43.5.1/47.4.10 (the exact versions VSU uses for its legacy cells), so per-cell builds resolve largely from cache instead of re-downloading — important when the root filesystem is near full. Run `df -h` before launching several heavy Gradle toolchain builds; a near-full `/` is a real blocker for multi-cell work.

## Verify the built cell JAR

Before accepting: `unzip -l` shows BOTH the adapter class and the common classes; the embedded loader metadata (`fabric.mod.json` or `META-INF/mods.toml`) carries the correct target version and per-version MC/loader ranges; and the Fabric metadata lists the loader plus (when Fabric API events are used) fabric-api. For legacy cells confirm the bytecode is Java 17: extract the adapter class and run `javap -v` → `major version: 61` (release your build JDK and the target server JVM may differ). `sha256sum` the final jar as an exact-candidate handle.

## Independent read-only verification (R3/R4 multi-cell acceptance)

Building 6+ new cells is R4; do not self-accept a fresh multi-cell candidate. The established independent-readonly route is the Codex CLI with the Terra verifier model over the Routera provider, run in a `read-only` sandbox on the exact staged directory:

```bash
cd <delivery-dir>
codex exec --skip-git-repo-check -m openai/gpt-5.6-terra \
  -c "model_provider=routera_codex" -c "sandbox_mode=read-only" \
  - < verification-prompt.txt
```

Hand it the exact per-cell SHA-256 list and require it to recompute hashes, open each jar, verify the lifecycle adapter methods with `javap`, and check the bytecode level — do NOT let it trust your self-report. `delegate_task` may fail on multi-task JSON transport in some sessions; the Codex CLI is a reliable fallback independent route. Report acceptance only after a fresh independent verdict; never fabricate one.

## Public vs. private companion boundary

The public mod (e.g. VSU) is published separately on GitHub/CurseForge; a private companion (e.g. VSU Companion) is not. Keep the private companion out of public repos/releases without explicit owner authority. Align versions between the pair (Companion 2.2.0 paired with VSU 2.2.0) and mirror the public mod's cell matrix so a player/operator gets a matching set on every MC/loader.

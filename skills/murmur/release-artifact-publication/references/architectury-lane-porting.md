# Architectury multiloader lane porting (1.18.2 → 1.21.1)

When porting one common mod feature across the VSU/Viscord-family Architectury mega-repo lanes, use these per-MC pins and API deltas. Verify every pin against current primary docs before a build — versions drift.

## Per-lane dependency pins (Architectury; fabric+forge until 1.21.1 which is fabric+neoforge)

| MC | architectury_api | fabric_loader | fabric_api | forge/neoforge | Java | Gradle |
|---|---|---|---|---|---|---|
| 1.18.2 | 4.12.94 | 0.19.2 | 0.77.0+1.18.2 | forge 1.18.2-40.3.11 | 17 | 8.10.2 |
| 1.19.2 | 6.6.92 | 0.19.2 | 0.77.0+1.19.2 | forge 1.19.2-43.5.1 | 17 | 8.10.2 |
| 1.20.1 | 9.2.14 | 0.19.2 | 0.92.9+1.20.1 | forge 1.20.1-47.4.10 | 17 | 8.10.2 |
| 1.21.1 | 13.0.8 | 0.16.0 | 0.116.10+1.21.1 | neoforge 21.1.215 | 21 | 8.14 |

Keep `maven_group`/`archives_name`/`enabled_platforms` consistent across lanes for a given mod. `enabled_platforms = fabric,forge` for the first three, `fabric,neoforge` for 1.21.1.

## Cross-version API deltas on the COMMON source set

- **Text**: 1.18.2 `net.minecraft.network.chat.TextComponent` exists; 1.19.2 still has it (deprecated) but `Component.literal(String)` is cleaner; 1.20.1+ only `Component.literal(...)`. Write new common code against `Component.literal` so it ports cleanly.
- **Particles**: `Level.addParticle(T extends ParticleOptions, double x, double y, double z, double dx, double dy, double dz)` is the stable cross-platform broadcast API for all these versions — prefer it over `ServerLevel.sendParticles`. On 1.18.2 the Forge-patched `ServerLevel.sendParticles` carries an extra unused trailing double; the Fabric/vanilla mapping has fewer params, so a call written against the merged jar does not remap cleanly — avoid it.
- **DustParticleOptions**: constructor `DustParticleOptions(Vector3f, float)` everywhere; the `Vector3f` type is `com.mojang.math.Vector3f` on 1.18.2/1.19.2 and `org.joml.Vector3f` on 1.20.1+. Resolve against the compiler per lane.
- **Commands**: `CommandSourceStack.getPlayer()` does not exist until ~1.19/1.20; guard with `getEntity() instanceof ServerPlayer` (works on all versions, so use it unconditionally). `CommandSyntaxException.BUILT_IN_EXCEPTIONS.dispatcherUnknownCommand()` does NOT exist on 1.18.2 — return 0 for the not-a-player case instead of throwing.
- **Lifecycle/events** (Architectury): `TickEvent.SERVER_POST.register(Class::onServerTick)` with `onServerTick(MinecraftServer)`, `PlayerEvent.PLAYER_JOIN/QUIT`, `LifecycleEvent.SERVER_STARTING/STARTED/STOPPED`, and `server.getWorldPath(LevelResource.ROOT)` all exist and keep the same shape 1.18.2→1.21.1.
- **CommandRegistrationEvent arity changes per Architectury version** — this is NOT constant across lanes. `CommandRegistrationEvent.EVENT.register(...)` took a 2-arg lambda `(dispatcher, selection)` on Architectury 4.x (1.18.2) but a **3-arg** lambda `(dispatcher, CommandBuildContext, Commands.CommandSelection)` on Architectury 6.x (1.19.2) and 9.x (1.20.1). Write each lane's registration lambda against its own compiler, not the loop-carried shape. When the compiler rejects a registration lambda with "incompatible parameter types in lambda expression", do not guess the arity — inspect the actual interface with `javap -classpath <architectury-<v>.jar> dev.architectury.event.events.common.CommandRegistrationEvent` and read the `register(...)` parameter list directly (the jar is under `~/.gradle/caches/modules-2/files-2.1/dev.architectury/architectury/<v>/`).
- **NeoForge metadata** (1.21.1+): the entrypoint metadata file is `META-INF/neoforge.mods.toml` (not `mods.toml`); entrypoint via `@Mod(MOD_ID)` constructor calling `init()`. The neoforge platform subproject needs `loom { neoForge {} }` plus a `neoforge/gradle.properties` with `loom.platform = neoforge`.

## Volatile pins require fresh primary-source verification

Every pin in this file drifts; re-read the live reference repo or mappings before building. To confirm which structure a Vonix repo actually uses today, inspect `gh api repos/Vonix-Network/<Repo>/contents/<lane>/build.gradle` for `dev.architectury.loom` / `net.neoforged.moddev` markers and check the current default-branch commit — an owner's verbal summary of the architecture can lag the repo ("moving off Architectury" often means only the newest 26.x lane is non-Architectury while legacy lanes stay on Architectury/Loom).

## Worker-interrupted lane ports are salvageable-but-unverified

A delegated lane-port worker that dies on a provider/AI-credit error (e.g. "HTTP 403: Insufficient account balance") may have already scaffolded the lane folder with copied sources and build files but never run the build/tests. Inspect the partial tree before discarding: the per-version pins and source adaptations it wrote are usually close to correct and often just need a fresh `clean build :core:test` (or per-lane build) run by the parent to become verifiable. Do not treat an interrupted worker's folder as done, and do not redelegate from scratch — re-verify what it left, then finish.


Vonix server mods gate features on LuckPerms groups. LP API is a `compileOnly` soft dep; the public bridge must import ZERO `net.luckperms.api.*` types to avoid `NoClassDefFoundError` on servers without LP:

- Probe presence in the public class's static init with `Class.forName("net.luckperms.api.LuckPermsProvider", false, loader)` (`initialize=false` only loads, never links).
- Put every LP-typed method in a separate package-private `*Impl` holder class referenced only inside method bodies, so the JVM never links it when LP is absent.
- Group membership check = the `group.<name>` permission node via `hasPermission`; the cached-data call is `user.getCachedData().getPermissionData(QueryOptions.defaultContextualOptions()).checkPermission(node).asBoolean()` — note `defaultContextualOptions()` (NOT `defaultContextOptions()`) is the LP 5.4 method. Cache the `LuckPermsProvider.get()` handle and fail-soft on `IllegalStateException` (LP not ready at early startup).
- The admin/op fallback is a documented union: `group.<name>` OR holding `vonix.<mod>.admin` (op floor).
## Gradle wiring that makes or breaks the jar

- Each platform subproject (fabric/forge/neoforge) MUST bundle the common module: `com.gradleup.shadow` plugin + `shadowBundle` config consuming `transformProduction<Platform>` + `remapJar { inputFile.set shadowJar.archiveFile }`. Omitting this yields a thin jar with only the adapter class.
- Forge platforms need `loom { forge {} }` and `forge/gradle.properties` with `loom.platform = forge` (same for neoforge) or Loom errors "Loom is not running on Forge".
- Loom 1.7-SNAPSHOT needs Gradle ~8.10 (not 8.14/9.2) on the 1.18.2→1.20.1 lanes.

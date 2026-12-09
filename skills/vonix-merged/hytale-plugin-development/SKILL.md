---
name: hytale-plugin-development
description: Use for Hytale server plugin builds, ports, and releases.
license: MIT
author: Venix Agent
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/hytale-plugin-development sha256:e3183f0514c1c96d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hytale plugin development

## When to Use

Use when building, porting, verifying, or releasing a Hytale server plugin (Java), including porting a
Minecraft-side server plugin's logic to Hytale, or when a question concerns Hytale plugin manifests,
ECS events, command registration, or the plugin-load gate.

## Build facts (verify, they move)

- **Gradle 9.2.0 + JDK 25 verified working** against server 0.7.4 (a 9.2.0 distribution builds a
  `compileOnly com.hypixel.hytale:Server:0.7.4` plugin cleanly). A repo wrapped on 8.10.2 cannot build
  this lane — invoke a 9.2.0 distribution explicitly rather than trusting or distrusting a docs page.
- Fat jar in Gradle 9 needs an explicit producer edge or the build fails validation:
  `configurations { bundled; implementation.extendsFrom(bundled) }` then on the jar task
  `dependsOn(configurations.bundled)` before `from({ configurations.bundled.collect { zipTree(it) } })`.
  Symptom without it: "uses this output of task ':core:jar' without declaring an explicit or implicit dependency".
  Three more fat-jar failures, each costing a build cycle:
  - **Declare the `bundled` configuration BEFORE the `dependencies { }` block that uses it.** A
    `bundled libs.hikari` line above the `configurations { }` block fails with
    `Could not find method bundled() … on DefaultDependencyHandler` — Gradle evaluates the dependency
    handler eagerly, so ordering is not cosmetic.
  - **Set `duplicatesStrategy = DuplicatesStrategy.EXCLUDE` on the jar task** when shading several
    libraries: otherwise the build dies on `Entry META-INF/LICENSE.txt is a duplicate but no duplicate
    handling strategy has been set`. Also exclude `META-INF/*.SF|*.DSA|*.RSA`, `LICENSE*`, `NOTICE*`,
    `DEPENDENCIES`.
  - **Shading a library drags in its optional integrations.** HikariCP ships `hibernate/`, `metrics/`
    (dropwizard, micrometer, prometheus) and `JavassistProxyFactory`; log4j ships OSGi `Activator`s.
    None are usable here, and every one of them fails a linkage gate with `NoClassDefFoundError` on a
    class we never call — 17 false "unresolved" classes out of 670. Exclude them in the shade
    (`com/zaxxer/hikari/hibernate/**`, `com/zaxxer/hikari/metrics/**`,
    `com/zaxxer/hikari/util/JavassistProxyFactory*`, `org/apache/logging/**/Activator*`,
    `META-INF/services/org.osgi.framework.BundleActivator`) and re-run the gate: ours resolve, theirs vanish.
- **Reusing a Minecraft repo's Gradle wrapper settings under Gradle 9.2 fails on foojay, not on your code.**
  A repo pinned to `foojay-resolver-convention 0.8.0` dies at configuration with
  `Class JvmVendorSpec does not have member field IBM_SEMERU`; bumping it to 0.10.0 does not fix it on
  9.2.0 either. Remove the foojay `plugins { }` block from `settings.gradle` and install the toolchain
  JDK locally (`apt-get install -y openjdk-17-jdk-headless` for a Java-17 core module beside a Java-25
  build JDK), then let the `java { toolchain { languageVersion = … } }` block pick up the local install.
  Local JDKs cost one apt call; the plugin costs a build cycle per version mismatch.
- Bundle slf4j + HikariCP yourself; the server jar bundles gson but **not** those.
- Windows: `javac` is native, so pass `C:/…` entries in a `;` classpath. An MSYS `/c/…` entry silently
  kills every later classpath element (symptom: `package com.hypixel… does not exist` for your own
  project classes only). Convert with `cygpath -m`.
- Two gates, never conflated: `BUILD_VERIFIED` (jar produced) and `PLUGIN_LOAD_VERIFIED` (real server
  boot, needs a licensed install with `Assets.zip`). The public API jar proves neither loading nor
  manifest parsing.
- **A Gradle `Exec` task does not inherit your shell's `PATH`.** A gate script launched from Gradle
  must resolve the JVM itself: `JAVA="${JAVA_HOME:+$JAVA_HOME/bin/java}"; JAVA=${JAVA:-java}`.
  Without it the task dies with exit **127** while the identical script succeeds when run by hand —
  and the 127 is easy to misread as the expected asset-failure code. Prefer `$JAVA_HOME/bin/java`
  explicitly: these lanes need the pinned JDK, not whatever `java` the box happens to expose.
- A server started twice from the same `mods/` directory loads a plugin twice. Delete the previous
  jar version before copying the new one, and prove the swap in the log by grepping the **new** jar's
  filename, not by trusting that the copy landed.
- A local reassigned between two send branches and then captured in a lambda
  (`channel.ifPresent(c -> c.sendMessage(body))`) fails with "local variables referenced from a lambda
  expression must be final or effectively final". Give each branch its own `final` local
  (`final String botBody = …`) instead of reassigning one variable across branches.

- **JDK 25**, and Gradle **9.2.0 is a real distribution** on services.gradle.org that builds this
  lane cleanly. Pin it explicitly; do not substitute a repo's older wrapper (8.x cannot build a
  Java-25 lane), and do not record a remembered "that version does not exist" as a constraint.
- **Server API artifact (official):**
  `com.hypixel.hytale:Server:<version>` from `https://maven.hytale.com/release`
  (pre-release channel: `https://maven.hytale.com/pre-release`).
  `compileOnly` always — the server provides the classes.
  Latest release/PR versions: `…/com/hypixel/hytale/Server/maven-metadata.xml`.
- `https://cdn.hytale.com/HytaleServer.jar` (quoted by community docs) returns **404** — do not
  use it. CodeMC (`https://repo.codemc.io/repository/hytale/`) mirrors old dated builds only and
  is stale versus the official repo.
- The server jar is a fat jar (~112 MB, 40k classes) with `META-INF/versions/21/module-info`; it
  ships **no slf4j and no log4j** (logging is flogger over JUL, `HytaleLogger`).
- Inspect the real API instead of trusting docs: `javap -classpath Server-<v>.jar <fqcn>`.

## Plugin skeleton

```json
// src/main/resources/manifest.json  (capitalised keys)
{ "Group": "com.example", "Name": "MyPlugin", "Version": "1.0.0",
  "Description": "…", "Main": "com.example.MyPlugin",
  "Authors": [{"Name": "…", "Url": "…"}], "ServerVersion": ">=0.7.0" }
```

The plugin identifier is `Group:Name`. `manifest.json` must sit at the **jar root**.

```java
public final class MyPlugin extends JavaPlugin {
    public MyPlugin(JavaPluginInit init) { super(init); }
    @Override protected void setup() { /* register commands/events only, no network */ }
    @Override protected void start()    { /* connect, start tasks */ }
    @Override protected void shutdown() { /* disconnect, stop executors */ }
}
```

## Verified API map (server 0.7.4)

| Need | API |
|---|---|
| Logger | `PluginBase.getLogger()` → `HytaleLogger`; use `getLogger().at(Level.INFO).log(String)` |
| Data dir | `getDataDirectory()` |
| Plugin class loader | `JavaPlugin.getClassLoader()` → `PluginClassLoader` |
| Platform events (join/quit/chat) | `getEventRegistry().registerGlobal(Class, Consumer)`; async variants `registerAsync` |
| Block / world ECS events | **not on that bus** — install `EntityEventSystem` / `WorldEventSystem` on `EntityStore.REGISTRY` (see below) |
| Join | `PlayerConnectEvent#getPlayerRef()` |
| Quit | `PlayerDisconnectEvent#getPlayerRef()` (extends `PlayerRefEvent<Void>`) |
| Chat | `PlayerChatEvent#getSender()/#getContent()/#setContent()`, `ICancellable`; it is `IAsyncEvent<String>` so `register(Class, Consumer)` will not type-check — use `registerGlobal` |
| Identity | `PlayerRef.getUuid()`, `getUsername()`, `isValid()` |
| Player list | `Universe.get().getPlayers()`, `getPlayerCount()`, `getPlayer(UUID)` |
| Send text | `PlayerRef.sendMessage(Message)` with `Message.raw(String)` (also `Message.parse`) |
| Commands | `getCommandRegistry()` |
| Config | `withConfig(BuilderCodec)` or plain JSON in the data dir |

`IEvent` and `IAsyncEvent` both extend `IBaseEvent`, so `registerGlobal` accepts either.

### ECS events are delivered outside the EventRegistry — a compile pass here is not a subscription

`BreakBlockEvent`, `PlaceBlockEvent`, `DamageBlockEvent`, `EnvironmentBreakBlockEvent` and
`UseBlockEvent` extend `EcsEvent`/`CancellableEcsEvent`, which are **not** `IBaseEvent`s. The game
dispatches them with `ComponentAccessor.invoke(ref, event)` from the world's ECS store, so the only
real subscription is a system registered on the store:

```java
ComponentRegistry<EntityStore> ecs = EntityStore.REGISTRY;   // == PluginBase.getEntityStoreRegistry() proxy
// EntityEventSystem<EntityStore, BreakBlockEvent> for player-caused events
// WorldEventSystem <EntityStore, EnvironmentBreakBlockEvent> for world-caused ones
ecs.registerSystem(systemType, system);
```

- `getEventRegistry().register(BreakBlockEvent.class, consumer)` can **compile** (inference fits
  through the registry's `Class<? super T>` parameter) and then never fire. Treat a compile-green
  registration of an ECS event as a silent no-op defect, not a feature: verify which store/system
  actually dispatches the event before believing capture works.
- Read the event carrier, not the docs: `BreakBlockEvent` has block type + position, `PlaceBlockEvent`
  has position + rotation but **no block id** (the placed id is `ItemStack.getBlockKey()`),
  `EnvironmentBreakBlockEvent` is **not cancellable**, and `DamageBlockEvent` carries **no causer** —
  do not log attributed damage from it, log nothing and say attribution is unavailable.
- Systems registered on `EntityStore.REGISTRY` outlive a plugin class-loader reload; guard
  registration with an idempotence flag and a `hasSystemClass` check, or a reload double-logs every event.
- Command senders: `CommandContext.senderAsPlayerRef()` returns a bare `Ref<EntityStore>` (null for
  console). Get the player with `senderAs(PlayerRef.class)` and check `isValid()`.
- Full verified signatures: `references/ecs-event-and-command-api.md`.

### Commands: register the whole tree in `setup()`

`getCommandRegistry().registerCommand(...)` runs during `setup()`, which is **before** `start()` and
before any config-driven connect. Register help/`status`/`reload` there, with `status` and `reload`
permission-free or console-reachable, so an unconfigured, tokenless, or broken-config plugin still
answers. The operator's first diagnostic step is always a command; a command that only appears after a
successful gateway connect is missing exactly when it is needed, and "there is no command" reads to the
owner as an unimplemented feature. A `null` return from `registerCommand` is a rejected registration —
log and fail loudly. Subcommand, alias and permission signatures: `references/ecs-event-and-command-api.md`.

Use two registered commands for a client-side-familiar pair (`/viscord` plus an alias) rather than one
with hidden flags, and make `status` print the live values the operator is about to test (platform,
token present/absent, which channels, which filters) — that output is the cheapest support evidence you
will get back.

## Chat bridge config contract

A chat bridge's config must encode direction (inbound vs outbound), identity (webhook vs bot), and
author (bot messages carry none) explicitly and independently. The rules, with the key layout and the
exact log lines: `references/chat-bridge-config-contract.md`. Read it before adding, renaming, or
diagnosing any filter/template key — the failure mode is config that looks right and relays the wrong
thing.

**Identity is provisioned, not requested.** A bridge that posts player chat as the bot will be reported
as "the mod didn't apply the username" the moment the channel already holds a sibling server's webhooks,
so create or reuse a webhook on connect (Manage Webhooks), save its URL back into the config, and fall
back to a `{username}`-carrying bot template only when creation fails. Recipe, Javacord signatures and
persistence: rule 8 of the reference.

### Porting a Minecraft-side plugin that already has a platform-agnostic core

When the target product is a port of an existing server plugin whose engine module is already free of
host types, port the *adapter*, not the engine: freeze a small `spi/` package, fan out one worker per
disjoint package, and run a per-cell `javac` gate so parallel writers never invoke Gradle against a
shared `build/`. Procedure, cell split, and the worker-turn-cap recovery: 
`references/porting-a-platform-agnostic-core.md`. The per-cell gate is packaged with this skill as
`scripts/hytale-compile-check.sh` (Windows) and `scripts/hytale-compile-check-linux.sh`
(Linux box) — copy the right variant into the repo and point workers at it.

**Sequence the lane so the scaffold is green before any worker is paid for.** The order is: engine jar
→ module builds → manifest parses → linkage resolves → *then* dispatch. Prove the whole ladder on a
stub main class first, because a scaffold defect (module wiring, shade excludes, manifest key, foojay
mismatch) surfaces inside minutes and costs one agent session, while the same defect discovered after
four cell workers land costs their entire budgets. Workers cannot run the gate without the engine jar,
and they cannot deliver into a jar that does not build — so a scaffold that has only been *written* is
not ready to dispatch against.

## Loader rules (carry these over from Minecraft)

1. **Never use `ForkJoinPool.commonPool()`** (`supplyAsync`, `delayedExecutor` defaults). Its
   threads carry the system loader, not `PluginClassLoader`; lazily-linked library classes then
   resolve against the wrong loader — the same mechanism that produced Forge
   `EventSubclassTransformer` linkage errors (documented in the `minecraft-runtime-bug-investigation`
   skill's forge-loader-boundary-linking reference).
2. **Pin `setContextClassLoader(plugin.getClassLoader())`** on every thread you own and around
   third-party entry points.
3. **Never subclass the host's logging backend.** The server has no log4j; do not bundle
   log4j-core and never extend a logging type from plugin class space.
4. If a library needs slf4j/log4j (e.g. Javacord), bundle `slf4j-api` + `slf4j-jdk14` +
   `log4j-api` + `log4j-to-slf4j` **unrelocated** — they cannot clash because the server ships
   neither, and relocation breaks the service-discovery chain.
5. Shade third-party libs and relocate them (`org.javacord` → `network.vonix.viscord.shadow…`),
   excluding `META-INF/services/org.apache.logging.log4j.util.PropertySource` and
   `module-info.class`.
6. Ship gate on the built jar: `manifest.json` at root, main class present, no unrelocated
   library packages, no `com/hypixel/hytale/` classes, no log4j SPI descriptor, and
   `manifest.json` version == `mod_version`.
7. **JDBC drivers need explicit initialisation on the plugin class loader.** `DriverManager` runs
   service discovery against the *system* loader only, so a driver bundled in the plugin jar is
   invisible: the first connection throws `java.sql.SQLException: No suitable driver found for
   jdbc:sqlite:…` even though `org/sqlite/JDBC.class` is in the jar and the build is green. Load the
   configured driver before the DAO is constructed — its static initializer self-registers, and the
   caller is then in the same loader so `DriverManager`'s caller check passes:
   ```java
   String driver = switch (config.database().type()) {
       case "sqlite" -> "org.sqlite.JDBC";
       case "mysql" -> "com.mysql.cj.jdbc.Driver";
       case "postgresql" -> "org.postgresql.Driver";
       default -> null;
   };
   if (driver != null) Class.forName(driver, true, MyPlugin.class.getClassLoader());
   ```
   No packaging or linkage gate can catch this — it only appears on a real boot with a real DAO.

## Verification ladder (what you can prove without assets)

The official Maven artifact `com.hypixel.hytale:Server:<v>` is the **full runnable server**
(`Main-Class: com.hypixel.hytale.Main`), not just an API stub. Three gates, in order of strength:

1. **Manifest acceptance (server codec).** Parse `manifest.json` into BSON and decode with
   `PluginManifest.CODEC`:
   `PluginManifest.CODEC.decode(org.bson.Document.parse(json).toBsonDocument())`. This is the
   server's own parser, so a malformed manifest fails here instead of at boot.
2. **Linkage.** Load the jar with `URLClassLoader([server.jar, plugin.jar], platformLoader)` and for
   every class `Class.forName(name,false,cl)` + `getDeclaredMethods/Fields/Constructors()` to force
   resolution. Compare the main class's superclass chain **by name** (`…plugin.JavaPlugin`), not by
   `isAssignableFrom` — the API classes live in a different loader than the harness, so identity
   comparison is false-negative.
3. **Real loader gate.** `java -jar Server-<v>.jar --bare --auth-mode offline --boot-command stop`
   with the plugin in `mods/`. The server logs
   `[PluginManager] - <Group>:<Name> from path <jar>` when it accepts the jar.

   **Assets are a directory, not the zip.** The server default `--assets` is `..\HytaleAssets`
   (sibling of the server dir) and it wants an *extracted* pack whose root holds `manifest.json`
   (`{"Group":"Hytale","Name":"Hytale"}`). Feeding it `Assets.zip` still logs
   `Skipping pack at HytaleAssets: missing or invalid manifest.json` and exits **7**. With the
   launcher install present:

   ```bash
   unzip -q "$APPDATA/Hytale/install/release/package/game/latest/Assets.zip" -d assets   # 68844 entries, ~3.9 GB
   java -jar Server/HytaleServer.jar --assets assets --auth-mode offline --boot-command stop
   ```

   A full offline boot then takes ~80 s (asset load + worldgen) and runs the whole plugin lifecycle:
   `setup complete` → `started` → `PluginManager Enabled plugin …` → `shutdown complete`, with the
   plugin data directory created at `mods/<Group>_<Name>/` (that is where `getDataDirectory()`
   points, not `plugins/`). Never required for the loader gate above, which is the cheap gate.

Gate exit codes: treat server exit **7** as expected in the loader gate and assert on the log
(`PluginManager.*<Group>:<Name> from path`), never on the exit code.

Gates 1 and 2 are packaged as `scripts/hytale-gates.sh <plugin.jar>` — copy it into the repo's
`scripts/` and run it after every build; it prints `MANIFEST_PARSE_VERIFIED=PASS|FAIL` and
`LINKAGE_VERIFIED=PASS|FAIL resolved=N/M superchain=PASS`, plus the jar's sha256. Two details it
encodes: the runner needs `bson` on its own classpath, which is already in the Gradle cache
(`find ~/.gradle/caches/modules-2 -name 'bson-*.jar'`), so no extra dependency is required; and a
non-empty `unresolved:` list is only a real defect when the named classes are *ours* — see the
optional-integration shade excludes in Build facts.

**For a server the owner can actually join and play on, follow `references/local-test-server.md`** —
prep, launch flags, the UDP-5520 detail, the expected log sequence, and the restart-on-new-jar recipe.
The single highest-value addition there: `--boot-command "<plugin command>"` runs the command tree at
boot as the console sender, which proves registration + engine + storage headlessly (the console always
passes `hasPermission`, so it never proves per-player permission enforcement).

## Runtime testing

There is no public download of the server payload: server files come from the launcher install
(`%appdata%\Hytale\install\release\package\game\latest`) or the OAuth2 `hytale-downloader` CLI,
so a live boot needs the owner's Hytale account. A **joinable** server additionally needs
`--auth-mode authenticated` plus a server session token from `/auth login device` — offline and
insecure modes are rejected by retail clients. Once a token is stored, later restarts need no new
device flow even though the fresh boot log still prints `No server tokens configured`; settle it with
`/auth status` before asking the owner to approve anything. Do not claim runtime behaviour from a green
build; a compiled jar proves packaging only. Full joinable-server procedure:
`references/local-test-server.md`.

### Server state is not client render

Block writes that go straight into a chunk section (rollback/restore engines) change world data while
connected clients keep drawing the old world, so "the blocks did not come back" is usually a missing
chunk resync, not a failed restore. Verify in two steps: `/block get <x> <y> <z>` on the server for the
same coordinates, then have the owner relog to disambiguate. Never report a visual fix from DB state,
and never report a restore as broken until `/block get` disagrees with the audit row.

**Client visibility after a direct write is UNPROVEN on 0.7.4 — do not claim it either way.**
`BlockOperations.setBlock(...)` changes the chunk palette (server state). Neither candidate mechanism has
been shown to resend the block to a connected client:

- `SetBlockSettings.PERFORM_BLOCK_UPDATE` is **not** a client-notify bit. `javap -c` on the 0.7.4 server
  shows it routes through `updateBlockArea` → `setTicking`: it schedules neighbour ticks, which can itself
  change blocks the audit never asked about. Comments and this skill previously described it as "the
  notify flag"; that was wrong.
- A hand-rolled `BlockOperations.updateBlockArea(chunkStore, chunkSection, blockSection, x, y, z)` after
  the write can address a **different section** than the block being written (the `ChunkSection` you fetch
  by `sectionRef` is not guaranteed to be the target's), which is silent and severe: the engine reports the
  mutation applied, read-back agrees, and the world still renders the old block.

So: keep the write path minimal (`FORCE_CHANGED` only) unless you can bytecode-prove the bit does what you
claim, treat "the blocks did not come back" as an unresolved resync question rather than a failed restore,
and settle it with server truth (`/block get <x> <y> <z>`) plus a client relog before reporting a visual
verdict. A restore that reappears after a relog is a resync defect; a restore that `/block get` also denies
is a write defect. Those are different bugs and only one of them is yours to fix in the mutator.

### Every engine read and write belongs to one world's tick thread

`HytaleBlockAccess`-style accessors guard on `World#isInThread()` and return `null` off-thread, and
`World#execute` **always enqueues** (it never runs inline). Three rules follow, and each of them has already
produced a fake result on a live server:

1. **Reads outside the world thread return null, not stale data.** A post-rollback checker that ran on the
   command thread therefore reported `unverifiable=<every position>` — a 100 % blind run dressed as clean
   verification. Submit the check as one task per pass through the world's executor and wait with a timeout
   from the *caller's* thread; never sleep on the tick thread, and never block the tick thread waiting on
   its own queue.
2. **A verifier must fail closed.** `clean()` requires `unverifiable == 0 && unfixed == 0 && dropped == 0`;
   a counter you do not include is a lie the next reader believes. Report each class separately
   (`checked / unverifiable / mismatched / repaired / unfixed / dropped / passes`) and log the first few
   mismatches as `expected=<id>/<rot> actual=<id>/<rot>` so the next run names the cause instead of a number.
3. **One executor per world, chosen from the action.** Pinning a single `defaultWorld` executor makes every
   mutation on any other world return false, the batch stay OPEN and the failure invisible; resolve the
   `World` from the action's `worldId` and `execute` on that world.

Bounded convergence loop (retry until the world agrees, then stop): collect the intended writes as they
succeed, then up to ~4 passes — each pass runs **on the owning world thread**, re-reads every outstanding
position, rewrites only the ones that disagree, and drops the ones that now match; sleep between passes
**off-thread** so support/physics settles; on the last pass classify what is left as `unverifiable` vs
`unfixed`. Never claim convergence without that classification.

### A rollback can destroy data capture never stored

If capture records only block id + rotation, then any position that owns a block entity (container,
workbench-style block) loses its contents the moment a rollback clears or replaces it — and there is no
`CONTAINER_*` row to undo from. Until component bytes and container deltas are captured, **refuse** the
destructive write at such a position and say so in the command result (rather than silently emptying a
chest), and do not advertise container or entity audit in the manifest or help text. This is a P0 data-loss
class, not a polish item.

Any auditing/rollback command you port must log `preview / success / mutatedWorld / affected / applied /
skipped` (and the filter it ran with) at INFO after execution. Operator chat output never lands in
`console.log`, so without that line a "some blocks did not come back" report is unactionable and you end
up guessing at capture vs write vs scope. A persisted batch row with `completed = 0` beside a non-zero
`affected` is the same finding stated numerically — read it before re-testing.

## CurseForge

Hytale is a supported CurseForge game with three file categories: **Packs**, **Plugins**,
**Early Plugins**. A Hytale plugin belongs in a **separate CurseForge project** from any
Minecraft project of the same name (different game ⇒ different project page, file matrix,
version tags). Project creation is an author-dashboard action, not an API call. For upload
mechanics follow `curseforge-publishing`.

## Recovering a lost lane source

**Decompile recovery has a precondition: a jar must have shipped.** Before promising it, prove the
artifact exists somewhere — authenticated GitHub (branches, recursive tree, `settings.gradle` module
list), the VPS, the workstation, and any archive store. A port lane that was never released and never
pushed has no jar, so there is nothing to decompile; the only path is a re-port from the surviving
upstream source. Say that plainly and mark the lane lost in memory/records rather than sending the
owner to hunt a tree that is already gone.

When a jar does exist, it is enough to rebuild a lost source tree: decompile the app's own package with CFR 0.152 (`org.benf:cfr:0.152`, `java -jar cfr.jar app-classes.jar --extraclasspath full.jar --outputdir src --silent true`), keep the artifact jar + `src/` + `manifest.json` in a git repo, and note that Hytale API classes (`com.hypixel.hytale.*`) stay unresolved in the decompile — they are `compileOnly`, server-provided, so their absence is expected, not an error. Shaded third-party libs need not be decompiled; the build re-bundles them. Verified 2026-11-03 on `viscord-hytale-1.0.0.jar` (18 files, 2,468 lines, clean readable output).

## Rebuild lanes run on the cheapest route (owner doctrine)

When the owner orders a rebuild of a lost or regressed lane, the workflow is the cost-minimal one, not the fanciest:

- ONE cheap build wave (the profile's cheap build route — see memory WORKER ROUTE DEFAULT) plus ONE cheap independent-family verifier at acceptance. No parallel review waves, no second verifier without an explicit owner request.
- Never let workers re-derive host API facts. Parent writes ONE verified API-reference doc into the repo (`docs/<lane>/API-REFERENCE.md`) before dispatch and every brief cites it, bounding javap archaeology to 3–5 probes. A worker handed a fresh port brief without that doc spends its budget bytecode-reading the server jar and lands zero edits.
- Reuse artifacts instead of re-downloading: scp the cached `Server-0.7.4.jar` from the VPS (`/root/hytale-probe/Server-0.7.4.jar`) rather than pulling 112 MB from maven again; shallow-clone the source repo.
- Keep the Gradle configuration surface minimal: a `settings.gradle` profile flag that includes only the engine + the lane module (no MC cells) makes every build and configuration pass cheap.
- On the Linux workstation use `scripts/hytale-compile-check-linux.sh` for per-cell gates — the Windows gate script's cygpath/Adoptium discovery fails there. Copy the right variant into the repo and point workers at it.

## Hard-won corrections (verified 2026-10-22 against server 0.7.4)

- **The public maven `Server` artifact is the runnable server**, not just an API stub: `Main-Class:
  com.hypixel.hytale.Main`, full CLI (`--bare`, `--auth-mode offline`, `--assets`, `--boot-command`).
  `java -jar Server-0.7.4.jar --bare --auth-mode offline` loads plugins and logs
  `[PluginManager] - <Group>:<Name> from path <jar>` with no ports bound — that is a real
  **manifest-parse** gate you can run without the owner's account. It still stops at
  `client.disconnection.shutdownReason.missingAssets.failedToLoad` before any plugin `setup()` runs, so it
  never substitutes for a load/runtime gate.
- **Block events are ECS events, not `IBaseEvent`s** (full mechanism and subscription above): a
  compile-green `getEventRegistry().register(BreakBlockEvent.class, …)` never fires, so treat it as a
  silent-dead-feature defect rather than a probe.
- **A green build and an accepted manifest still prove nothing about code that runs.** The first live
  boot is where classloader, driver, config and lifecycle defects surface; budget for it before
  promising a release, and re-run it against the *successor* artifact after every repair, because a
  repair invalidates the earlier boot evidence.
- Windows restart of a test server: **kill by process command line, never by port owner.**
  `netstat -ano | grep :5520` returns several rows (IPv4, IPv6, loopback) whose last column can also be an
  unrelated service that happens to hold a nearby local port, and Windows lets two `HytaleServer` processes
  co-bind the same UDP port — so a port-derived PID kills the wrong thing or only one of two servers, the
  client keeps talking to the stale instance, and the owner reports "the server never kicked me". Use
  `Get-CimInstance Win32_Process -Filter "name='java.exe'"` filtered on `CommandLine -like '*HytaleServer.jar*'`
  and stop each match; put that same kill-by-command-line step at the top of the server's start script so a
  stray instance cannot hijack the port. Kill the JVM through a subprocess argument list
  (`python -c "import subprocess; subprocess.run(['taskkill','/F','/PID','<pid>'])"`); bash path conversion
  rewrites `/F` and `cmd //c` yields a shell banner instead of a kill.
- Gradle 9 fat jar: `configurations { bundled; implementation.extendsFrom(bundled) }` plus
  `dependsOn(configurations.bundled)` on the jar task, or the build fails validation on project outputs.
- Recruit source-writing workers with a turn budget that leaves room for the **result file** (~90+ turns);
  both a 90-turn and a 40-turn cell hit `max_turn_requests` after the code landed and left no verdict.
- **A repair worker can burn its whole budget re-deriving API facts and land zero edits.** Handed a
  backlog whose items cite `file:line`, a worker that begins by `javap -c`-ing the 40k-class server jar
  to "verify first" can reach the turn cap with the tree byte-identical and no result doc. Bound the
  archaeology in the brief: the cited lines are the work list, a new host-API fact may be confirmed with
  at most a couple of `javap -p` signature reads, and edits come before any further inspection. Detect
  it mid-run by polling `git status --short` for modifications instead of waiting on the result file —
  a still-clean tree at a third of the budget means stop and re-brief, not let it run.
- **An external CLI's streaming-json worker log carries no terminal verdict.** Its `tool_call` records
  keep `"status": "pending"` and the stream just ends at the last tool result when the run hits its cap,
  so a log that died mid-tool-call reads exactly like one that finished the job. Judge a dispatch by
  workspace effects (`git status`, `sha256sum` of the built jar, presence of the result doc) — never by
  the log's shape or a summary line inside it.
- **A retail client can only join an `authenticated` server — this is the join gate, not a firewall issue.**
  `--auth-mode offline` gets the client `client.general.disconnect.offlineModeSingleplayerOnly`
  ("offline mode is only valid in singleplayer"); `--auth-mode insecure` gets
  "Server requires development mode which is not supported in this build". In `authenticated` mode the
  server must hold its own session token, so launch it with a **PTY**, run `/auth login device`
  (subcommands are `browser|device`), and relay the printed URL + user code
  (`oauth.accounts.hytale.com/oauth2/device/verify?user_code=…`, 10-minute window) for the owner to
  approve in their browser. Never ask for their account password, and never copy a client token into the
  server. Until it is approved every join is rejected while the plugin looks perfectly healthy.
- Read the join failure from the server's own log before touching networking: a rejected client still
  shows `[QUICTransport] Received connection …` plus the exact reason code, which distinguishes auth
  rejection from a genuinely unreachable host in one look.
- **Do not attach broad watch patterns (`auth`, `token`) to a PTY server launch**: they match your own typed
  console echo and the resulting notification storm costs turns. Watch only `Booted!`/`Rejecting connection`.
- **An explosion that breaks nothing is often asset-correct, not a plugin defect.** `Explode` interactions
  gate block damage on `ItemTool.Specs` (gather types + power), not radius alone — the throwable Goblin
  barrel has `BlockDamageRadius: 4` but only breaks `Metals`/`GoblinMetal`, while `Debug_Explosive`
  (place, then Use) covers soil/wood/rock at radius 6. Read the explosion asset before debugging capture.
- **A thrown/explosive block fires `BreakBlockEvent` for itself**, so a naive capture logs a player
  "block break" for a block that was never placed and rollback later materialises it mid-air. Skip
  capture when the broken `BlockType#getExplosionReactionState()` is non-blank or
  `getExplosionConfig()` is non-null (both getters exist on 0.7.4): a detonation is not a world edit.
- **Resolve store paths against `getDataDirectory()`.** A relative jdbc url
  (`jdbc:sqlite:plugin.db`) resolves against the server process CWD, so the database appears in the
  server root and survives neither backup nor data-dir cleanup. Build the absolute path from the
  plugin data dir before the DAO is constructed.

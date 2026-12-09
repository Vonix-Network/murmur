# Build profiles, loom-conflict fallback, and cross-cell parity porting

## Build-profile → cell mapping (read `settings.gradle` to confirm)

`settings.gradle` gates which cells are configured by `-PbuildProfile=<p>`:

- `coreonly` (legacy alias `core`) = `:core` only (fast engine iteration).
- `hytale` = `:core` + `:hytale` (Hytale 0.7.4 adapter lane; no MC cells — the cheapest lane config).
- `mc1201` = `:mc-1.20.1:forge` + `:mc-1.20.1:fabric`.
- `mc1211` = `:mc-1.21.1:neoforge` + `:mc-1.21.1:fabric`.
- `mc1192` = `:mc-1.19.2:forge` + `:mc-1.19.2:fabric`.
- `mc1182` = `:mc-1.18.2:forge` + `:mc-1.18.2:fabric`.
- `forgeonly` = every Forge + NeoForge cell, **skipping Fabric** (built
  specifically to avoid the fabric-loom cross-version conflict).
- `all` = every MC version + loader. Default when `buildProfile` is unset
  (except bare `printVersion`, which is metadata-only and stays `coreonly`).

Always read `settings.gradle` for the current mapping before guessing — the set
of versions grows over time.

## Pitfall: `all` trips a fabric-loom classloader conflict at CONFIGURE time

Running a single cell under the `all` profile, e.g.:

    ./gradlew :mc-1.20.1:forge:compileJava -PbuildProfile=all

fails during **configuration** (before compile) with:

    An exception occurred applying plugin request [id: 'fabric-loom', version: '1.7.4']
    > Failed to apply plugin 'fabric-loom'.
      > Could not create task ':mc-1.20.1:fabric:remapJar'.
        > class ...BuildSharedServiceManager$Inject cannot be cast to class
          ...BuildSharedServiceManager (different VisitableURLClassLoaders)

This is a fabric-loom cross-version limitation, NOT your code. It never reaches
javac, so it tells you nothing about whether your edits compile.

**Fallback:** run the target cell under its single-version profile:

    ./gradlew :mc-1.20.1:forge:compileJava -PbuildProfile=mc1201   # 1.20.1
    ./gradlew :mc-1.21.1:neoforge:compileJava -PbuildProfile=mc1211 # 1.21.1

That configures only that MC version's cells (fabric of that one version still
configures, but a single loom version is fine) and compiles clean. Observed
clean tail: `:core:compileJava UP-TO-DATE`, `:mc-1.20.1:forge:compileJava`,
`BUILD SUCCESSFUL` (deprecation notes only).

If NO single-cell profile exists for the target version, that is a genuine
BLOCKER: report it with the `settings.gradle` mapping you found, and still
apply the source edits.

## Pitfall: a new cell can need a Gradle newer than the pinned wrapper

`gradle/wrapper/gradle-wrapper.properties` pins one Gradle for the repo. A cell whose
loader plugin is compiled for a newer JDK than that Gradle can parse fails at
**configuration**, before any project code, with a message that names the bytecode and
nothing about Gradle:

```
BUG! exception in phase 'semantic analysis' in source unit '_BuildScript_'
Unsupported class file major version 69
```

Major 69 is Java 25. Gradle 8.10.2's Groovy cannot read it, so running the old wrapper
*under* JDK 25 does not help — the wrapper itself is too old.

**Do not bump the root wrapper.** The shipping lanes are built and released on it; moving
it to satisfy the newest cell risks every older cell for no gain. Install the newer Gradle
outside the repo and invoke it for that lane only:

```bash
curl -sL -o /tmp/g92.zip https://services.gradle.org/distributions/gradle-9.2.0-bin.zip
unzip -q /tmp/g92.zip -d /opt
JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64 \
  /opt/gradle-9.2.0/bin/gradle -PbuildProfile=mc263 :mc-26.3:neoforge:compileJava --no-daemon
```

Requirements differ per cell within one MC family, so read `settings.gradle` for the actual
floors rather than assuming one version covers all of them (a Fabric-Loom cell frequently
needs a higher Gradle than the NeoForge cell of the same MC version). Record the matrix in
`docs/BUILD-<family>.md` with the measured command per cell.

A first run of a new cell spends minutes decompiling and patching Minecraft (`applyNeoforgePatches`,
`DiffPatch`). That is progress, not a hang — do not kill it.

### Measured matrix: building every cell for a release

Verified by building all thirteen shipping cells in one pass. Toolchain is **not**
implied by the MC version — read the table, and re-measure when a cell is added.

| Cells | Gradle | `JAVA_HOME` |
|---|---|---|
| 1.18.2 / 1.19.2 / 1.20.1 (forge + fabric) | wrapper 8.10.2 | `java-17-openjdk-amd64` |
| 1.21.1 neoforge + fabric | wrapper 8.10.2 | **`java-25-openjdk-amd64`** |
| 26.1.2 / 26.2 / 26.3 neoforge | **9.2.0** (external) | `java-25-openjdk-amd64` |
| 26.2 fabric | **9.5.0** (external) | `java-25-openjdk-amd64` |
| 26.3 fabric | **9.6.0** (external) | `java-25-openjdk-amd64` |

**The 1.21.1 trap: it declares Java 21 and needs 25.** The cell's own build script
sets `toolchain { languageVersion = JavaLanguageVersion.of(21) }` and
`options.release = 21`, and building it under JDK 21 fails inside the loader plugin
rather than in your code:

```
Caused by: java.lang.IllegalArgumentException: error: release version 21 not supported
> Task :mc-1.21.1:neoforge:createMinecraftArtifacts FAILED
```

The declared release level describes the *output* target, not the JDK that must run
the build. A failure attributed to `createMinecraftArtifacts` is toolchain, never
source — do not go looking for a compile error in the cell.

Loop the whole matrix in one command so a single failure does not need a full restart,
and read the error count per cell rather than the exit code alone:

```bash
for p in mc1182 mc1192 mc1201; do
  JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
    ./gradlew -PbuildProfile=$p build -x test --no-daemon -q > /tmp/cell-$p.log 2>&1
  echo "$p exit=$?"
done
```

`build` (not `compileJava`) is required: it is what produces the distributable jar.
Collect the artifacts with an exclusion filter, because `build` also emits `slim`,
`-all`, `-sources` and `common` jars that must never be uploaded to a release:

```bash
find mc-* -path '*build/libs*' -name '*<ver>*.jar' \
  | grep -v sources | grep -v slim | grep -v common | grep -v '\-all'
```

## Cross-cell parity porting (mirror one cell's diff into another)

When told to port a reference cell's change (e.g. `mc-1.21.1/neoforge`) into a
target cell (e.g. `mc-1.20.1/forge`), map by **behavior / sink site**, not by
copying the reference's method structure. Cells diverge in shape.

Worked example — C2 fire-causer wiring:
- Reference (neoforge) routes fire through discrete `fireBurn` / `fireIgnite`
  bridge methods in `NeoForgeMixinBridge`.
- Target (1.20.1 forge) has NO such bridge methods; it emits fire **inline** in
  `ForgeEvents.java`: fresh-fire IGNITE in `onNaturalBlockNeighborNotify`, plus
  BURN + IGNITE in the `classifyAndSubmit` helper.

Procedure:
1. `search_files` the target cell for every relevant `submit*` sink
   (`submitBurn|submitIgnite|submitEntityChangeBlock`) and the gating predicate
   (`shouldRecord`). Wire each site, don't assume a single method.
2. Adapt to local accessors: `g()` / `VonixGuardianForge.guardian()` vs the
   reference's `VonixGuardianNeoForge.guardian()`.
3. Adapt to local event/bootstrap types: `LivingDestroyBlockEvent`,
   `ForgeBootstrap.resolver` (Forge) vs the neoforge equivalents.
4. Prefer a helper signature that fits ALL local call sites. Here `resolveFire`
   took a `worldId` String (already in scope at every fire sink) instead of the
   reference's `Level` param, since `Level` wasn't available inside
   `classifyAndSubmit`.
5. Shared core API is identical across cells — confirm signatures once against
   `core/` and reuse verbatim:
   - `Guardian.fireCauserMemory()` → `FireCauserMemory`
   - `FireCauserMemory.CauserRecord.suppressed(sentinel, now)` /
     `.allowlisted(uuid, name, entityKey, sentinel, now, now)`
   - `UniversalAttribution.resolveFireCauser(mem, worldId, x, y, z)` →
     `FireCauser` with `.verdict` (`FireVerdict.PAIR|SUPPRESS|PASSTHROUGH`),
     `.actorUuid`, `.actorName`, `.sourceTag`.
6. Keep the reference's guard discipline: mixin/event bridges swallow
   `Throwable` and return PASSTHROUGH on failure — never let fire resolution
   escape into the server thread.

### Cell-shape divergence: fabric vs forge/neoforge (C2 worked example, part 2)

Porting the same C2 change into a **fabric** cell (`mc-1.19.2/fabric`,
verified via `-PbuildProfile=mc1192`) differs from both the neoforge reference
and the forge target above:

- Fire DOES route through discrete `fireBurn` / `fireIgnite` methods in
  `FabricMixinBridge` (like neoforge) — so `resolveFire` + the private
  `FireCauserResolution` carrier copy over nearly verbatim; only the guardian
  accessor changes to `VonixGuardianFabric.guardian()`.
- BUT the `VanillaGrieferSet.shouldRecord(...)` allowlist gate is
  **forge/neoforge-only**. `shouldRecord` lives in `ForgeEvents`/`NeoForgeEvents`;
  the fabric entity-break path (`FabricMixinBridge.livingDestroyBlock`, driven
  by `LivingDestroyBlockMixin`) has NO such gate and always submits. To wire the
  C2 entity-break recording you must *introduce* the gate into
  `livingDestroyBlock`: add `import network.vonix.guardian.core.filter.VanillaGrieferSet;`,
  reach config via `g.config().actions().entityChangeAllowlist()` /
  `.entityChangeLogAllEntities()`, add a local `stripMobPrefix` helper
  (fabric `EntitySentinel` has both `of(Entity)` and `of(EntityType<?>)`), then
  branch: non-allowlisted → `fireCauserMemory().record(... CauserRecord.suppressed(...))`
  + return; allowlisted → `record(... CauserRecord.allowlisted(...))` before
  `submitEntityChangeBlock`.
- Lesson generalizes step 1: don't just map the *fire sink* — also confirm
  whether the target cell has the **gating predicate** at all. If it doesn't,
  the port includes adding it, not just calling it.

## Hytale port lane (verified from main @ `81a4bdb`)

The Hytale lane ports the ADAPTER, not the engine: `core/` has ZERO Minecraft
imports (verified: 137 files, no `net.minecraft`/`com.mojang`/bukkit imports),
so the lane module `hytale/` implements the loader SPI and calls the facade:

- `Guardian.boot(GuardianConfig, Path dataDir, WorldMutator, OpLevelFallback,
  Executor mainThreadExec, ThreadFactory)` is the ONLY engine entry
  (`core/.../core/Guardian.java`).
- Loader SPI to implement: `EventSubmitter` (event capture; `submit(Action)`),
  `WorldMutator` (`trySetBlock`/`tryGiveOrDrop` checked paths — the void legacy
  defaults delegate to them), `OpLevelFallback` (`getOpLevel(UUID)`).
- Bundle in the lane (the Hytale server ships none of these): HikariCP 5.1.0,
  gson 2.10.1, sqlite-jdbc 3.46.1.0, slf4j 2.0.16 + slf4j-jdk14 + log4j-api +
  log4j-to-slf4j; server API stays `compileOnly com.hypixel.hytale:Server:0.7.4`.
  Core deps are `compileOnly` in `core/` by design — the lane declares what to ship.
- Lane repo: `/home/vibegonex/DEV/vonixguardian-hytale`; pinned lane docs in
  `docs/hytale-rebuild/` (PLAN.md, API-REFERENCE.md, briefs/); per-cell gate =
  `scripts/hytale-compile-check-linux.sh`. Build with
  `vg-hytale-deps/tools/gradle-9.2.0/bin/gradle -PbuildProfile=hytale :hytale:jar`
  (the repo wrapper 8.10.2 cannot build the lane). Follow
  `hytale-plugin-development` for Hytale-side API facts and the gate ladder.

# Build-profile map & single-cell compile verification

`settings.gradle` gates which Gradle subprojects get included by the
`buildProfile` property. Read it before choosing a verify command — the profile
determines whether your target cell is even configured.

## Profiles → cells (as of 1.19.2/1.20.1/1.21.1 tree)

| profile     | cells included                                                        |
|-------------|-----------------------------------------------------------------------|
| `coreonly`  | `:core` only (alias: `core`). Default for bare `printVersion`.        |
| `mc1211`    | `:core` + `:mc-1.21.1:neoforge` + `:mc-1.21.1:fabric`                 |
| `mc1201`/`mc1192`/`mc1182` | `:core` + that MC's `forge`/`neoforge` + `fabric` cell |
| `forgeonly` | `:core` + **every Forge + NeoForge cell**, skips ALL Fabric cells     |
| `all`       | `:core` + every MC version + loader (default for build/test tasks)    |

A cell like `:mc-1.19.2:forge` is included by `mc1192`, `all`, AND `forgeonly`.

## PITFALL: `-PbuildProfile=all` hits a fabric-loom classloader conflict

Running any task with `-PbuildProfile=all` (or `mc12xx` that pulls a Fabric
cell) can fail at **configure time** — before your target module compiles —
with fabric-loom 1.7.4:

```
> Failed to apply plugin 'fabric-loom'.
   > Could not create task ':mc-1.20.1:fabric:remapJar'.
      > class ...BuildSharedServiceManager$Inject cannot be cast to
        class ...BuildSharedServiceManager (... different classloaders ...)
```

This is a **known cross-version loom conflict** documented in `settings.gradle`
itself (the comments describing `forgeonly` and why `printVersion` is
core-only). It is NOT your code and NOT an environment breakage — it is
structural to configuring multiple Fabric cells in one build.

## Fix / workaround: verify Forge/NeoForge cells via `forgeonly`

`forgeonly` includes every Forge + NeoForge cell but zero Fabric cells, so it
sidesteps the loom conflict while compiling the exact same target module:

```bash
cd /root/DEV/VonixGuardian
./gradlew :mc-1.19.2:forge:compileJava -PbuildProfile=forgeonly 2>&1 | tail -30
```

When a task asks you to verify with `-PbuildProfile=all` and it dies on the loom
conflict: report the `all` failure + the settings.gradle profile mapping as a
BLOCKER, then STILL verify your edits compile using `forgeonly` (same cell) and
report BUILD SUCCESSFUL from that run. Apply the requested edits regardless of
the `all` blocker.

## Fabric fire-path cells differ from Forge/NeoForge

When mirroring a change across loader cells, do NOT assume the file layout
matches. Example (C2 fire-causer wiring):
- 1.21.1 neoforge + 1.19.2 **fabric** handle fire in `*MixinBridge.java`
  (`fireBurn`/`fireIgnite` methods).
- 1.19.2 **forge** has NO `fireBurn`/`fireIgnite` in its bridge — fire is
  handled in `ForgeEvents.java` (`onNaturalBlockNeighborNotify` fresh-ignite
  site + `classifyAndSubmit` burn/ignite sites via `submitBurn`/`submitIgnite`).

So the same logical wiring lands in different files/methods per cell. Search the
target cell for the actual submit calls (`submitBurn|submitIgnite|world:burn|
#fire`) rather than porting by filename.

## 1.19.2 API drift vs 1.21.1

- `Entity.level` is a **field** in 1.19.2 (`WorldKey.of(e.level)`), not the
  `level()` method used in 1.21.1 (`e.level()`).
- Core attribution API is shared, so `FireCauserMemory.record(...)`,
  `CauserRecord.allowlisted(uuid,name,entityKey,sourceTag,pairId,now)`,
  `CauserRecord.suppressed(entityKey,now)`, and
  `UniversalAttribution.resolveFireCauser(memory,worldId,x,y,z)` are identical
  across cells — verify signatures in `core/.../attribution/` once, reuse.
- Cells expose a `g()`/`guardian()` accessor and `WorldKey`/`EntitySentinel`
  imports already; the `resolveFire` helper + `FireCauserResolution` carrier
  from the reference diff port over with only the logger call adapted
  (`LOG.warn(Guardian.MARKER, ...)`).

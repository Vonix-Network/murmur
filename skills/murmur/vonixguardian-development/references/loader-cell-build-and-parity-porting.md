# Loader-cell build verification & cross-loader parity porting

## Verifying a single Fabric cell — use an isolating buildProfile, NOT `all`

`settings.gradle` gates which cells configure via `-PbuildProfile=<profile>` (read it
first). Profiles seen in this repo: `coreonly`/`core`, `mc1211`, `mc1201`, `mc1192`,
`mc1182`, `all`, `forgeonly`. Per-MC profiles like `mc1182` include ONLY that version's
`:forge` + `:fabric` cells; `forgeonly` includes every Forge/NeoForge cell but skips all
Fabric.

`-PbuildProfile=all` configures every Fabric cell together and reliably dies at
**configure time** with the fabric-loom cross-version classloader conflict — before any
target module's `compileJava` runs:

```
Failed to apply plugin 'fabric-loom' [1.7.4]
> Could not create task ':mc-1.20.1:fabric:remapJar'.
  > class ...BuildSharedServiceManager$Inject cannot be cast to ...BuildSharedServiceManager
    (different VisitableURLClassLoader instances)
```

This is a known, pre-existing repo condition (it's literally why `forgeonly` exists and
why bare `./gradlew printVersion` is pinned to `coreonly`), NOT your code.

When a task hands you `-PbuildProfile=all` to verify one Fabric cell:
- **Report it as a BLOCKER** and name the mapping: fabric-loom cross-version loom conflict
  at configure time on a *sibling* Fabric cell (e.g. `:mc-1.20.1:fabric:remapJar`), not the
  target module.
- **Still apply the edits** (the task usually says so explicitly), then **prove them clean
  via the single-version isolating profile**:
  `./gradlew :mc-1.18.2:fabric:compileJava -PbuildProfile=mc1182`
  (substitute the matching `mcXXXX` profile). That profile pulls in no other Fabric cell,
  so loom configures cleanly and `compileJava` actually runs and succeeds.
- The clean isolating-profile compile is the real verification. The `all` failure is
  orthogonal infra and does not mean your port failed. State both outcomes in the summary.

## Porting a change across loader cells (C2-style parity)

Cells mirror each other, but the *decision point* moves per loader. When porting a diff
from a reference cell (e.g. `mc-1.21.1/neoforge`) into a target cell
(`mc-1.18.2/fabric`), do not assume the same file/method holds the hook:

- **NeoForge** often gates in the `*Events.java` event handler (e.g. `onLivingDestroyBlock`
  in `NeoForgeEvents`, using `VanillaGrieferSet.shouldRecord(...)`).
- **Fabric** analog is usually the `*MixinBridge.java` dispatcher method the mixin calls
  (e.g. `livingDestroyBlock` in `FabricMixinBridge`). The mixin (`LivingDestroyBlockMixin`)
  just forwards; the bridge is where you add attribution/gating.
- The target cell may **submit unconditionally where the reference gates** — meaning you
  ADD the gate (shouldRecord + record calls) rather than tweak an existing one. Grep the
  target cell for the core API you're wiring (`shouldRecord`, `fireCauserMemory`,
  `resolveFireCauser`, `VanillaGrieferSet`) to locate (or confirm the absence of) the gate
  before editing.

### Per-cell mapping gotchas to verify before copying
- `EntitySentinel.of(...)` overloads: both `Entity` and `EntityType<?>` exist in 1.18.2;
  reference uses `.of(e.getType())` for the key and `.of(e)` for the unknown fallback —
  keep that split.
- Registry class differs by MC version: `BuiltInRegistries` (1.21.x) vs `Registry`
  (1.18.2). The `blockId(...)` helper already abstracts this per cell — reuse it.
- Core classes are referenced **fully-qualified** in these bridges (e.g.
  `network.vonix.guardian.core.attribution.FireCauserMemory.CauserRecord.suppressed(...)`)
  because mixin pre-processing runs before shaded core classes are visible on the
  dev-launch classpath. Copy that fully-qualified style verbatim; do not add imports for
  core types in mixin-adjacent bridge classes.
- `FireCauserMemory.CauserRecord` factories: `.suppressed(entitySentinel, now)` for
  non-allowlisted, `.allowlisted(uuid, name, entityKey, sourceTag, pairId, now)` for
  allowlisted. `UniversalAttribution.resolveFireCauser(...)` returns a `FireCauser` with a
  `FireVerdict verdict` of `PAIR` / `SUPPRESS` / `PASSTHROUGH`.

## C2 fire-causer wiring shape (reference)
Two coupled edit sites per cell:
1. **Entity-break path** (`livingDestroyBlock` / `onLivingDestroyBlock`): gate on
   `shouldRecord`; on fail record `CauserRecord.suppressed`; on pass record
   `CauserRecord.allowlisted` then submit the entity-change-block.
2. **Fire path** (`fireBurn` / `fireIgnite`): call a local `resolveFire(level,pos)` →
   `FireCauserResolution` carrier; SUPPRESS → early return, PAIR → use actor + `"entity:"+tag`,
   PASSTHROUGH → keep existing `world:burn`/`world:ignite`.

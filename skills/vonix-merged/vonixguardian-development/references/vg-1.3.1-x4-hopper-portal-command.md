# v1.3.1 X4 — hopper/portal/fill/setblock producer wiring (Ledger G-Led-4 + G-Led-5)

**Scope.** Wave X4 of the v1.3.1 β-fan-out. Ledger G-Led-4 (`/fill` and
`/setblock` per-block audit rows) + G-Led-5 (portal-block creation) + Ledger
G-Led-6-adjacent (vanilla hopper push/pull producers; copper-golem
`TransportItemsBetweenContainers` deferred to post-1.3.1).

Base commit: `74a84d7` (feature/v1.3.0-integration).
Branch: `feature/v1.3.1-x4-hopper-portal-command` → commit `907f08a`.

## Recipe: mixin-based producer across all 8 cells

This is the shape that ships cleanly for any "add a new producer via mixin"
wave. Every step is mechanical; deviate only when the wave prompt calls for
it explicitly.

### 1. Sentinel additions FIRST (`core/event/Sentinel.java`)

Contract-additive. The frozen registry has TWO strict membership tests that
BOTH must be satisfied — miss either and `Sentinel.isSentinel()` silently
returns `false`:

```java
public static final String X = "#x";          // the constant

static {
    ...
    s.add(X);                                  // the static-block registration
    ...
}
```

X4 reserved three:

- `Sentinel.PORTAL`  = `"#portal"`  — portal-frame producer
- `Sentinel.COMMAND` = `"#command"` — `/fill` / `/setblock` non-player source
- `Sentinel.HOPPER`  = `"#hopper"`  — vanilla hopper transfer

Any future producer wave for these classes MUST reuse these — do not
reinvent.

**Regression assertion shape** (drop into the wave's parity test):

```java
assertThat(Sentinel.PORTAL).isEqualTo("#portal");
assertThat(Sentinel.ALL).contains(Sentinel.PORTAL, Sentinel.COMMAND, Sentinel.HOPPER);
assertThat(Sentinel.isSentinel(Sentinel.PORTAL)).isTrue();
```

### 2. Bridge dispatchers per loader family

**Fabric (×4 cells).** Append `public static void <verb>(...)` methods to
each `FabricMixinBridge.java`. Every method uses the existing helpers:

- `sub()` — resolves the live `EventSubmitter` or returns `null`
- `WorldKey.of(level)` — dimension key
- `blockId(state)` / `itemId(stack)` — registry-name resolution
- `warn(label, t)` — try/catch tail

Imports already in scope on all 4 fabric cells: `Sentinel`, `UUID`,
`EventSubmitter`, `WorldKey`, `BlockPos`, `Level`, `Player`, `ItemStack`,
`BlockState`. No import additions needed — verified across 1.18.2/1.19.2/
1.20.1/1.21.1.

**8-cell Python-recipe anchor.** The invariant anchor for injection is the
final method signature line, byte-identical across all 4 fabric bridges:

```
    private static void warn(String label, Throwable t) {
```

Injecting the dispatcher block immediately before this line puts the new
methods at the end of the class body, above the private tail helper —
consistent placement across cells.

**NeoForge (×1 cell).** `NeoForgeMixinBridge.java` has a slightly different
warn form: `LOG.warn("... failed: {}", t.toString())` (no `Guardian.MARKER`).
`Sentinel` is NOT pre-imported — add the import when injecting. Everything
else is analogous to fabric.

**Forge (×3 cells) — NEW pattern.** Before X4, the Forge cells had NO shared
`*MixinBridge` class. Each Forge mixin resolved `VonixGuardianForge.guardian()`
inline (see e.g. `mc-1.20.1/forge/.../mixin/FireBlockMixin.java`'s
`vg$submitBurn`). This was fine when a wave added one mixin with one
dispatcher.

**When to introduce a new `ForgeMixinBridge.java` per Forge cell:** any wave
adding ≥3 dispatchers across ≥2 new mixins should consolidate rather than
duplicate `sub()`/`warn()`/`blockId()`/`itemId()` inline into each mixin.
X4 crossed that threshold (5 dispatchers × 4 mixin classes = 20 duplication
sites) so ships `ForgeMixinBridge.java` in each Forge cell as a fresh class.

Existing per-mixin inline resolvers in Fire/Ice/Leaves/etc. are LEFT
UNTOUCHED — the new bridge is additive only.

Registry API for the bridge's `blockId` / `itemId` helpers per cell:

| MC version | registry class                       |
|------------|--------------------------------------|
| 1.18.2     | `net.minecraft.core.Registry`        |
| 1.19.2     | `net.minecraft.core.Registry`        |
| 1.20.1     | `net.minecraft.core.registries.BuiltInRegistries` |
| 1.21.1     | `net.minecraft.core.registries.BuiltInRegistries` |

(Same table already in the main SKILL.md registry section — mirror it in
the bridge template to avoid a per-cell fix-up round.)

### 3. Mixin classes per cell (8 files per mixin type)

**`require = 0` on every `@Inject`/`@Redirect`.** Mapping-name drift across
MC 1.18.2 → 1.21.1 will otherwise crash boot on the first cell that lags.
This is the same discipline used for the existing FireBlockMixin's Redirects.

**Prefer `@Redirect` at the true write callsite** so you observe the actual
write success, not a HEAD/RETURN broad-brush inject:

- Portal → `LevelAccessor.setBlock` INVOKE inside `createPortalBlocks`
- Fill/SetBlock → `BlockInput.place(ServerLevel, BlockPos, int)` INVOKE

For pure attempt-tracking (hopper transfers, where per-slot diff would be
allocation-heavy), `@Inject(RETURN)` reading `cir.getReturnValue()` is fine —
Ledger's `TransportItemsBetweenContainersMixin` takes the same trade-off.

**Pitfall: `Hopper` extends `Container` — pattern match is a compile error.**
When writing a `HopperBlockEntityMixin` or similar the tempting pattern:

```java
if (hopper instanceof Container c) { ... }   // COMPILE ERROR
```

fails on Java 17+ with `"expression type Hopper is a subtype of pattern type
Container"`. `net.minecraft.world.level.block.entity.Hopper extends
Container`. Use a plain cast:

```java
Container c = (Container) hopper;
```

This shows up on every cell simultaneously — expect an 8-cell fix-up pass if
you author with the pattern-match form. Same rule applies to any interface-
narrows-to-superinterface refactor: Java's `instanceof pattern` requires a
subtype relationship strictly narrower than the expression's static type.

**Method-name-only mixin targets tolerate MC-version signature drift.** X4's
hopper mixin uses `method = "ejectItems"` and `method = "suckInItems"`
without descriptors. Combined with `require = 0`, this handles the case
where the return type or a parameter type widened between MC versions
(e.g. `Level` → `ServerLevel`) — the mixin binds if the name exists, is
silently a no-op otherwise.

### 4. Mixins.json registration

Add the four new class names to:
- 4 × Fabric `vg.mixins.json`
- 1 × NeoForge `vg-neoforge.mixins.json`

Class name only (no package prefix; the `package` field at the top of the
config carries the prefix). Idempotent Python append:

```python
import json
from pathlib import Path
NEW = ["HopperBlockEntityMixin", "PortalShapeMixin",
       "FillCommandMixin", "SetBlockCommandMixin"]
for cfg in CONFIGS:
    p = Path(cfg)
    data = json.loads(p.read_text())
    for name in NEW:
        if name not in data["mixins"]:
            data["mixins"].append(name)
    p.write_text(json.dumps(data, indent=2) + "\n")
```

**Forge cells rely on classpath scanning — no mixin.json in this repo.**
The Forge mixin classes are picked up by ForgeGradle's built-in Mixin
integration via the `mixin.refmap` metadata written into the jar manifest at
`shadowJar` time. Do NOT create Fabric-style `vg.mixins.json` files for Forge
cells; they're not read.

### 5. Regression tests

Location: `core/src/test/.../event/X<N>ProducerParityTest.java`. Use a
per-file recording `EventSubmitter` stub — do NOT try to share
`NoopEventSubmitter` across test files. The interface widens over time and a
shared stub drifts (see the same warning in the W3 reference).

Include:

1. **Sentinel-frozen membership asserts** — `Sentinel.ALL.contains(...)` +
   `Sentinel.isSentinel(...)` for each new sentinel.
2. **Per-producer shape asserts** — one test per producer verifying the
   emitted Action type, actor name/uuid, source tag, target id, and any
   integer amount. Anchor on `Sentinel.<X>` symbolic references, not raw
   strings, so a future Sentinel rename catches at compile time.
3. **Paired-row assertions** for command mixins (`/fill` / `/setblock`) —
   BLOCK_BREAK first, BLOCK_PLACE second, both scoped with the same source
   tag (`cmd:fill` / `cmd:setblock`).
4. **Non-player attribution** — set actorUuid=null + actorName=Sentinel.X
   to model command-block / console sources.
5. **Oversized smoke test** for command mixins — 5,000 positions × 2 rows
   = 10,000 rows on the recording submitter, no drop. Pins that per-position
   work stays bounded: no unbounded string joining, no ExplosionJoinWorker-
   style batching needed because `/fill` emits per-position atomic Actions
   with fixed-size payloads.

### 6. Docs pass

Append a `## X<N> — <topic>` section to `docs/PERF-NOTES-1.<minor>.md`.
Enumerate:
- Mixin targets and injection kind (`@Redirect` vs `@Inject(RETURN)`)
- Attribution sentinels used
- Server-thread bounded-work discipline (why an ExplosionJoinWorker-shape
  batcher is / isn't needed)
- Bridge additions per loader family (with the Forge-bridge introduction
  called out if new)
- Sentinel registry additions (from → to entry count)
- Regression-test filename and scenarios covered
- Build verification matrix
- Deferred followups (be explicit about what's NOT in this wave)

### 7. Build verification order

1. `./gradlew -PbuildProfile=coreonly :core:build`
2. `./gradlew -PbuildProfile=coreonly :core:test --tests "X<N>ProducerParityTest"`
3. `JAVA_HOME=…java-21… ./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:compileJava`
   — catches Java-21-only issues (pattern matching, sealed types, etc.)
4. `./gradlew -PbuildProfile=forgeonly :mc-1.18.2:forge:compileJava :mc-1.19.2:forge:compileJava :mc-1.20.1:forge:compileJava`
5. Per-cell fabric compile: `mc1182 mc1192 mc1201 mc1211` each with their
   `:fabric:compileJava` — the aggregate fabricloom bug still applies (see
   main SKILL.md build-commands section).
6. Full `./gradlew -PbuildProfile=coreonly :core:test --rerun-tasks` at the
   end to catch flakes (per W2 discipline).

## Signature drift you WILL hit

- Vanilla `PortalShape.createPortalBlocks` exists on all MC 1.16 → 1.21.
  Renamed to `createPortalBlocks(BlockPos)` on some newer variants; the
  `require=0` `@Redirect` on the inner `LevelAccessor.setBlock` INVOKE
  captures both shapes because it targets the inner call, not the outer
  method's own signature.
- `SetBlockCommand.setBlock` and `FillCommand.fillBlocks` are both static
  helpers whose parameter lists drifted (added `strict` flag around 1.19.4).
  Redirecting on `BlockInput.place` INVOKE inside them insulates from that
  drift for the same reason.
- `HopperBlockEntity.ejectItems(Level, BlockPos, HopperBlockEntity)` and
  `HopperBlockEntity.suckInItems(Level, Hopper)` — signatures stable
  1.18.2 → 1.21.1 (verified across all 8 X4 cells; all compile clean).

## Deferred (post-1.3.1)

- **Ledger G-Led-6 `TransportItemsBetweenContainersMixin` (copper golem).**
  The `TransportItemsBetweenContainers` behavior class exists only on 1.21+
  and requires additional attribution plumbing (per-entity `WeakHashMap`
  tracking target pos). Not in X4.
- **Exact hopper source/dest slot-delta diffing.** X4's `@Inject(RETURN)`
  path submits a "witness stack" (the first non-empty slot) with the moved
  count as the stack's current count — matches Ledger's semantics but is
  coarser than a true slot-diff. A follow-up wave can hook `tryMoveItems`
  inner path with source+dest snapshots.

## Files touched (for the wave record)

- `core/src/main/java/network/vonix/guardian/core/event/Sentinel.java`
  (+3 constants, +3 registry entries)
- `core/src/test/java/network/vonix/guardian/core/event/X4ProducerParityTest.java`
  (NEW — 6 test methods)
- `docs/PERF-NOTES-1.3.1.md` (appended X4 section)
- `mc-1.18.2/{fabric,forge}/src/main/java/**/FabricMixinBridge.java`
  and `**/ForgeMixinBridge.java` (NEW for Forge)
- `mc-1.19.2/{fabric,forge}/…/*MixinBridge.java` (same)
- `mc-1.20.1/{fabric,forge}/…/*MixinBridge.java` (same)
- `mc-1.21.1/fabric/…/FabricMixinBridge.java` and
  `mc-1.21.1/neoforge/…/NeoForgeMixinBridge.java`
- 32 new mixin `.java` files (4 mixin types × 8 cells)
- 5 mixin `.json` config updates (4 fabric + 1 neoforge)

Total: 8 modified + 44 new files. All 8 cells `compileJava` clean.

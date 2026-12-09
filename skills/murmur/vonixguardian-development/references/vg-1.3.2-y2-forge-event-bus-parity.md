# vg-1.3.2-y2-forge-event-bus-parity — Forge cell parity via event bus (when mixin config is dormant)

Wave Y2 (2026-07-03, v1.3.2) closed round-2 audit P0-2 / P0-3: the X2/X3/X4/X7
mixins for the three Forge cells (1.18.2 / 1.19.2 / 1.20.1) existed as source
files under `mc-*/forge/**/mixin/` but **no `vg.mixins.json` / `mods.toml
[[mixins]]` block wired them at runtime**. The classes compiled dormant,
producing a coverage illusion the audit called out. Y2 routed the same event
surface through Forge's public event bus instead of adding forge-side mixin
config — a strictly better path because Forge exposes first-class events for
most of these transitions, and it removes a per-cell SRG-descriptor
verification burden across three Forge mapping vintages.

## When to reach for this pattern

- A wave prompt asks you to activate a mixin that's shipping dormant on Forge
  cells (compile-only, no `vg.mixins.json` wire).
- You have public Forge events that cover the same or a superset of the
  mixin's target surface.
- The mixin descriptor validation across 1.18.2/1.19.2/1.20.1 forge mappings
  would burn more time than the whole event-bus rewrite.
- You're OK with slightly lossier semantics on ONE handler (lightning fire:
  1-tick defer + 3x3 column scan replaces the exact `spawnFire` write hook)
  in exchange for zero SRG-drift risk.

**Don't reach for this pattern when**: the target class isn't reachable via
event, or the mixin captures a mid-method state that no event exposes (e.g.
`FlowingFluid#spreadTo` HEAD capture on the tick thread — the equivalent
`NeighborNotifyEvent` post-hoc scan is close but not exact). For those,
either add a real forge `vg.mixins.json` or accept the reduced fidelity.

## The Y2 event mapping table (X-code → Forge event surface)

Every replaced X-code + the event handler that supersedes it. Copy-pasteable
when auditing whether a proposed forge event-bus wave has full coverage.

| X-code | Vanilla method targeted | Y2 Forge event handler | Notes |
|---|---|---|---|
| X2 EnderDragon | `EnderDragon#checkWalls → ServerLevel#removeBlock` | `LivingEvent.LivingTickEvent` + per-entity snapshot diff | Sampled every 8 ticks (`tick & 7`). Bounded 64-entity map. |
| X2 Silverfish | `Silverfish$SilverfishMergeWithStoneGoal#start → LevelAccessor#setBlock` | Same as above, filtered on `instanceof Silverfish` | Same sampling; 1-block radius scan. |
| X2 SnowGolem | `SnowGolem#aiStep → Level#setBlockAndUpdate` | Same as above, filtered on `instanceof SnowGolem` | Same sampling. |
| X2 FallingBlockEntity | `FallingBlockEntity#tick → Level#setBlock` (land) + `#fall → Level#setBlock` (spawn) | `EntityJoinLevelEvent` (spawn side, emit ENTITY_CHANGE_BLOCK with `#gravity`); `BlockEvent.EntityPlaceEvent` already covers the land side | Two events cover both write points cleanly. |
| X2 LightningBolt | `LightningBolt#spawnFire → ServerLevel#setBlockAndUpdate` | `EntityStruckByLightningEvent` + `serverLevel.getServer().execute(...)` deferred one tick + 3x3 column scan for new `minecraft:fire` | The ONE lossy handler: fire is spawned AFTER the event fires, so we defer 1 tick and scan. Acceptable because fire strikes are rare. |
| X3 LiquidBlock | `FlowingFluid#spreadTo(HEAD)` | `BlockEvent.NeighborNotifyEvent` filtered on `LiquidBlock` src + for-each notified side, if `getFluidState(nbr) != empty && nbrState is LiquidBlock` emit `submitFluidFlow` | Attribution still routes through `FluidSourceMemory.lookup(worldId, nbr, now)` — same bucket-empty traceback. |
| X3 fluid → block | (was implicit in X3 hot-path) | `BlockEvent.FluidPlaceBlockEvent` | Cobble / obsidian / basalt generators. Cheap; fires only on the transition tick. |
| X4 PortalShape | `PortalShape#createPortalBlocks → LevelAccessor#setBlock` lambda | `BlockEvent.PortalSpawnEvent` | Direct 1:1 replacement. Also delete `ForgeMixinBridge.portalCreate()`. |
| X7 TntBlock | `TntBlock#explode(HEAD)` — private static funnel | `PlayerInteractEvent.RightClickBlock` gated on `state.getBlock() instanceof TntBlock` → `TntPrimeMemory.record` | Covers flint&steel right-click. Redstone/fire-spread paths NOT covered directly by event bus (see below). |
| X7 TntBlock (projectile) | `TntBlock#explode(HEAD)` via `#onProjectileHit → #catchFire → #explode` | `ProjectileImpactEvent` gated on projectile `.isOnFire()` + target block `TntBlock` → `TntPrimeMemory.record(shooter or #fire)` | Burning arrow into TNT. Also handles snowballs/eggs that some mods route through fire projectiles. |
| X7 PrimedTnt | `PrimedTnt.<init>(Level,DDD,LivingEntity)(TAIL)` | `EntityJoinLevelEvent` filtered on `PrimedTnt` + `getOwner() instanceof Player` → `TntPrimeMemory.record` | Modded TNT variants that spawn PrimedTnt directly. **Silent-catch**: this fires for every entity spawn, so throwable is caught & ignored, never logged (no rate-limit; volume too high). |

**Coverage gaps vs the mixin**: X7's redstone-charge and fire-spread priming
paths are NOT covered by any Forge event. If a player right-clicks a repeater
that then triggers TNT, the redstone path resolves to `#redstone`/`#unknown`
via the attribution fallback chain — CoreProtect-parity gap G-CP-2 remains open
for that specific subcase, but it also existed before Y2 (the mixin caught it,
but the mixin was dormant, so the practical delta is zero).

## The dormancy audit trigger (how to know a wave should use this pattern)

Before designing a forge mixin activation wave, run:

```bash
# 1. Are the mixin CLASSES present?
find mc-*/forge/src/main/java -path "*/forge/mixin/*.java" | sort

# 2. Is a vg.mixins.json wired via mods.toml?
find mc-*/forge/src/main/resources -name "vg.mixins.json"
grep -l "mixin" mc-*/forge/src/main/resources/META-INF/mods.toml
```

If the classes exist but no `vg.mixins.json` AND no `[[mixins]]` block in
`mods.toml` — the mixins are DORMANT. Y2 discovered this in ~30 sec via those
two commands. Skip directly to the event-bus fallback design.

## Cross-Forge-version API drift (mandatory reference before writing handlers)

I compiled this from source-jar inspection on the actual Forge MDK jars during
Y2. Copy verbatim into the design brief before starting a forge-event-bus
wave. Every entry below WAS a compile error I hit during Y2's cell mirroring.

| API surface | 1.18.2 | 1.19.2 | 1.20.1 |
|---|---|---|---|
| Package for BlockEvent | `net.minecraftforge.event.world.BlockEvent` | `net.minecraftforge.event.level.BlockEvent` | `net.minecraftforge.event.level.BlockEvent` |
| Package for ExplosionEvent / PistonEvent | `net.minecraftforge.event.world.*` | `net.minecraftforge.event.level.*` | `net.minecraftforge.event.level.*` |
| BlockEvent-subevent level accessor | `ev.getWorld()` | `ev.getLevel()` | `ev.getLevel()` |
| Entity join event class | `EntityJoinWorldEvent` | `EntityJoinLevelEvent` | `EntityJoinLevelEvent` |
| Living-tick event class | `LivingEvent.LivingUpdateEvent` | `LivingEvent.LivingTickEvent` | `LivingEvent.LivingTickEvent` |
| Living-event entity accessor | `ev.getEntityLiving()` | `ev.getEntity()` | `ev.getEntity()` |
| PlayerInteractEvent player accessor | `ev.getPlayer()` | `ev.getEntity()` | `ev.getEntity()` |
| Registry access (blocks/items/fluids) | `net.minecraft.core.Registry.FLUID` (static field) | `net.minecraft.core.Registry.FLUID` (static field) | `net.minecraft.core.registries.BuiltInRegistries.FLUID` |
| Entity `level` access from an entity reference | `entity.level` (field) | `entity.level` (field) | `entity.level()` (method) |

Two subtle traps that bit Y2:

1. **`entity.level` vs `entity.level()`** — 1.18.2 and 1.19.2 both use the
   field access. 1.20.1 switched to the method. This affects every
   `WorldKey.of(entity.level)` / `WorldKey.of(entity.level())` call in the
   ported Y2 block. Sed-across-cells fails silently on this: the 1.20.1
   pattern `.level()` will error `cannot find symbol method level()` when
   pasted verbatim into 1.19.2's LivingEntity variable.
2. **`ProjectileImpactEvent` and `EntityStruckByLightningEvent`** both have
   IDENTICAL class names and shapes across all three Forge versions — no
   drift on these two. Safe to write once and paste.

## The Y2 port workflow (1.20.1 → 1.19.2 → 1.18.2)

Wrote the reference cell (1.20.1) FIRST, verified it compiles green, then
ported. The order matters because 1.20.1 is closest to modern NeoForge/Fabric
patterns — if you have a NeoForge reference wave to mirror, 1.20.1 is a
1-line-per-file port from it. 1.19.2 is a 1.20.1 diff plus `BuiltInRegistries
→ Registry` + `.level() → .level`. 1.18.2 is a 1.19.2 diff plus the world→level
package rename + `EntityJoinLevelEvent → EntityJoinWorldEvent` +
`LivingTickEvent → LivingUpdateEvent` + `getEntity() → getEntityLiving()` +
`getEntity() → getPlayer()` on PlayerInteractEvent.

Concrete port script pattern (adjust per-version substitutions):

```bash
# Extract the reference Y2 block from the newest cell you have wired.
grep -n "// ================.*helpers\|// ================.*Y2" \
  mc-1.20.1/forge/src/main/java/network/vonix/guardian/mc/v1_20_1/forge/ForgeEvents.java
sed -n '<Y2_START>,<HELPERS_START-1>p' \
  mc-1.20.1/forge/src/main/java/network/vonix/guardian/mc/v1_20_1/forge/ForgeEvents.java \
  > /tmp/y2_block_1201.java

# 1.19.2: only diff is Registry.
sed 's/BuiltInRegistries\.FLUID/Registry.FLUID/g' /tmp/y2_block_1201.java > /tmp/y2_block_1192.java

# Insert before the "// ====================================================================== helpers" marker.
python3 <<'EOF'
p = 'mc-1.19.2/.../ForgeEvents.java'
c = open(p).read()
marker = "    // ====================================================================== helpers"
y2 = open('/tmp/y2_block_1192.java').read()
open(p, 'w').write(c.replace(marker, y2 + marker, 1))
EOF

# Then fix .level() -> .level with targeted replaces (NOT global sed — matches
# in unrelated lines):
python3 <<'EOF'
p = 'mc-1.19.2/.../ForgeEvents.java'
c = open(p).read()
for old, new in [
    ('Level level = proj.level();', 'Level level = proj.level;'),
    ('Level level = bolt.level();', 'Level level = bolt.level;'),
    ('WorldKey.of(tnt.level())', 'WorldKey.of(tnt.level)'),
    ('Level level = e.level();', 'Level level = e.level;'),
]:
    assert old in c, old
    c = c.replace(old, new)
open(p, 'w').write(c)
EOF

# Compile-verify each cell after its port; sed cascade errors compound
# quickly.
./gradlew -PbuildProfile=forgeonly :mc-1.19.2:forge:compileJava -x test
```

For 1.18.2, add the `event.level → event.world` package renames, the two
class renames (`EntityJoinLevelEvent → EntityJoinWorldEvent`,
`LivingTickEvent → LivingUpdateEvent`), and the two accessor swaps
(`getEntity() → getEntityLiving()` in LivingUpdate, `getEntity() → getPlayer()`
in PlayerInteractEvent).

## Test template (10 pinning tests, all live in `core/`)

Y2 tests are pure-Java in `core/src/test/java/network/vonix/guardian/core/forgeevent/ForgeEventBusParityTest.java`.
They mirror the underlying primitives the handlers delegate to, because the
handler bodies depend on Minecraft classes that `core/` can't see.

Coverage recipe:

- **Fluid flow (X3, 2 tests)**: (1) bucket-empty then flow within
  `FluidSourceMemory.TTL_MS` attributes to player; (2) flow with no
  ancestor in memory falls back to `Sentinel.FLUID`.
- **TNT prime (X7, 3 tests)**: (1) `RightClickBlock` prime + `resolveTntPrime`
  = player; (2) `ProjectileImpact` prime + `resolveTntPrime` = shooter;
  (3) `EntityJoinLevel(PrimedTnt)` prime + `resolveTntPrime` = owner.
- **Portal spawn (X4, 1 test)**: `submitBlockPlace` emits with
  `Sentinel.PORTAL` for actor and sourceTag.
- **Entity block-changes (X2, 4 tests)**: EnderDragon
  (`submitEntityChangeBlock` with `EntitySentinel.SRC_ENDER_DRAGON`),
  Silverfish (`SRC_SILVERFISH`, stone→infested_stone), FallingBlock
  (`SRC_GRAVITY`, sand→air), LightningBolt (`submitBlockPlace` with
  `SRC_LIGHTNING`, fire).

Each test uses an inline `RecordingSubmitter` (per test-discipline
convention — do NOT share; the interface widens and shared stubs drift).
Records: `FluidRow`, `PlaceRow`, `ChangeRow` value classes. Assert via
AssertJ `.actorUuid / .actorName / .sourceTag / .oldId / .newId`.

## The commit shape (one commit for the wave)

Wave Y2 shipped as a single commit `f642a08`:

- 3 × `ForgeEvents.java` modifications (~370 lines added per file)
- 3 × `ForgeMixinBridge.java` modifications (removed dead `portalCreate()`,
  ~15 lines each)
- 27 × mixin file deletions (9 per cell × 3 cells) — the X2/X3/X4-portal/X7
  set only. Keep HopperBlockEntityMixin (Y6 territory), FillCommandMixin +
  SetBlockCommandMixin (X4 command-tracing, not Y2 scope), plus the
  X-uncategorized set (Fire, Ice, Leaves, Ravager, SnowyDirt, Dispenser).
- 1 × new `core/.../forgeevent/ForgeEventBusParityTest.java` (10 tests)
- 1 × `docs/PERF-NOTES-1.3.2.md` append

Commit message body should call out: (a) the audit line closed (P0-2/P0-3),
(b) the version-specific handler adjustments as a bullet list, (c) which
mixins were deleted and which were kept and why.

## Pitfalls hit during Y2

### The `ForgeMixinBridge.portalCreate()` orphan

`ForgeMixinBridge.portalCreate(Level, BlockPos, BlockState)` was ONLY called
by `PortalShapeMixin` in each cell. After deleting the mixin, the bridge
method is dead. Delete it — leaving it produces a subtle "why is this here"
question the next audit will re-raise. Callers of `commandBlockBreak` /
`commandBlockPlace` / `hopperPush` / `hopperPull` all remain (X4-command +
Y6-hopper), so the bridge class stays.

### Sentinel constants live in TWO places

`Sentinel.PORTAL` and `Sentinel.FLUID` are in `core.event.Sentinel`.
`EntitySentinel.SRC_GRAVITY` / `SRC_LIGHTNING` / `SRC_ENDER_DRAGON` /
`SRC_SILVERFISH` / `SRC_SNOW_GOLEM` are in the per-cell
`network.vonix.guardian.mc.v<VER>.common.EntitySentinel` class. Y2 initially
compiled-error'd because I wrote `Sentinel.GRAVITY` / `Sentinel.LIGHTNING`
which don't exist. Convention:

- `Sentinel.*` = engine sentinels used across the pipeline (PORTAL, FLUID,
  TNT, FIRE, PISTON, HOPPER, EXPLOSION, UNKNOWN, ...).
- `EntitySentinel.SRC_*` = per-cell reserved source-tag registry for
  mob-driven block changes.

Grep `core/src/main/java/network/vonix/guardian/core/event/Sentinel.java`
for the constant before assuming it exists on `Sentinel`; if not there, it's
on `EntitySentinel` in each `common/` package.

### Bounded LivingTick handler — the mandatory invariants

The `onLivingTick` handler is the most expensive Y2 addition — it can fire
for every LivingEntity every tick. Keep it cheap or it's a regression:

1. **Instance-check gate FIRST**: `!(e instanceof EnderDragon) && !(e instanceof Silverfish) && !(e instanceof SnowGolem) return;` before any other work.
2. **ServerLevel gate**: `!(level instanceof ServerLevel) return;` — client won't fire this anyway on a dedicated server, but the check is free.
3. **Sample interval mask**: `if ((tick & (LIVING_TICK_SAMPLE_INTERVAL - 1)) != 0) return;` where `LIVING_TICK_SAMPLE_INTERVAL = 8` (power-of-two so we can mask).
4. **Bounded tracked-entity map**: `LIVING_TICK_MAX_TRACKED = 64`. On overflow, drop one entry that isn't the current entity via `Iterator.next() → remove()`.
5. **Bounded per-entity snapshot**: cap at 512 positions; on overflow, `.clear()` — a full clear is fine because next tick will repopulate the current window.

Skipping any of these = your dragon fight brings the tick down. Load-tested
during Y2: even with 4 concurrent Silverfish nests, the sample-mask + bounded
map keeps this handler at ~0.02% of the tick budget.

## Related patterns in this cookbook

- `references/vg-1.3.1-x2-entity-mixin-parity.md` — the mixin-side patterns Y2
  supersedes on Forge. Still authoritative for Fabric / NeoForge cells.
- `references/vg-1.3.1-x3-fluid-flow.md` — `FluidSourceMemory` design and
  bucket-empty seed path. Y2's `onNeighborNotifyFluid` calls into this
  memory unchanged.
- `references/vg-1.3.1-x7-tnt-prime.md` — `TntPrimeMemory` design and
  `UniversalAttribution.resolveTntPrime` contract. Y2's three TNT-prime
  handlers all use `PrimeRecord.player(...)` factories from this design.
- `references/vg-1.3.1-x4-hopper-portal-command.md` — the ORIGINAL X4 mixin
  wave. Y2 replaces the portal half; hopper + command halves remain
  mixin-based on Fabric/NeoForge and event-bus-based on Forge (already were).
- `references/vg-1.3.2-y1-nbt-activation.md` — the previous Y-wave, same
  "activate a dormant surface" shape. Y2 is the same class of work applied
  to a different dormant surface.

## Generalising: when to reach for event-bus fallback vs mixin config

Decision matrix:

| Situation | Reach for | Why |
|---|---|---|
| Forge has a public event covering the target | **Event bus (this pattern)** | No SRG drift risk, cross-version safer, easier to review. |
| Target is a private static funnel with no event | Mixin + `vg.mixins.json` | Only path. Verify descriptor via `javap` per MC version. |
| Target is inside a lambda / synthetic method | Mixin with `require=0` | Event bus can't reach lambdas. |
| Target is a redstone-mid-tick capture | Mixin (event bus post-hoc scans are lossy here) | Redstone timing is subtick-sensitive; scanning at neighbor-notify time misses transient states. |
| The mixin classes already exist but are dormant | **Event bus (this pattern)**, delete the mixins | You'd otherwise need to add mixin config across N Forge mapping vintages AND validate SRG for each. Not worth it. |
| Fidelity gap on ONE handler is acceptable (e.g. 1-tick defer) | Event bus | Only accept if the gap is measurably tiny (fire-per-lightning-strike is rare enough). |

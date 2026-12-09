# v1.3.1 X3 — Fluid-flow attribution producer + 2-min bucket traceback

Ships CoreProtect-parity for `BlockFromToEvent` (G-CP-1) on modded loaders.
This document captures the reusable patterns; the wave itself is committed at
`489ecbe` on `feature/v1.3.1-x3-fluid` off base `74a84d7`.

## Reusable patterns

### 1. Positioned short-term memory for cross-event actor traceback

`core/attribution/FluidSourceMemory` — a bounded `HashMap<(worldId, x, y, z),
Record> + ArrayDeque<Key>` FIFO used to attribute a downstream effect (fluid
spread) back to the actor of an upstream event (bucket empty). Contract:

- **TTL = 2 min** (`TTL_MS = 2 * 60 * 1000L`). Opportunistically evicts on
  `lookup(...)`.
- **Manhattan radius = 8 blocks** — generous to CoreProtect's 7-per-source
  water spread / 3-per-source lava spread, absorbs bucket-thrown-one-over.
  Manhattan, not Euclidean, so hot-tick pays only `Math.abs`+`+` — three
  integer subtractions per candidate.
- **Ring buffer cap 4096.** Under 200 KiB peak in a bucket-spam raid.
- **Server-thread only** in normal use, but wrapped in `ReentrantLock` so a
  mod that off-threads the fluid tick doesn't corrupt the map (Ledger has
  observed off-threaded fluid ticks in the wild).
- **Injectable clock via constructor arg for test determinism** (long ttl,
  int radius, int maxEntries) — same shape as `TntPrimeMemory` and
  `DamageHistory`. Reuse this constructor pattern for any future positioned
  memory.

**Generalises to any "capture at T0, consume at T0+N" attribution** where the
effect is bounded in both time and space from the actor's action. Candidates:

- Piston-chain block moves back to the redstone-toggle actor (v1.3.2?).
- Firework-caused damage back to the crossbow-shooter (bounded arc + a few
  ticks TTL).
- Vine/mushroom growth back to the bone-meal user (short window, tight
  radius).

### 2. Mixin target: `FlowingFluid#spreadTo`

**Naming trap.** The wave prompt asked for `LiquidBlockMixin` — a
CoreProtect-vocabulary filename after `BlockFromToListener`. But the Mojang
class that owns fluid spread is `net.minecraft.world.level.material.FlowingFluid`,
not `LiquidBlock`. **Keep the filename** (matches parity vocabulary) but
mixin the fluid class:

```java
@Mixin(FlowingFluid.class)
public abstract class LiquidBlockMixin {
    @Inject(method = "spreadTo", at = @At("HEAD"))
    private void vg$captureSpread(LevelAccessor level, BlockPos pos, BlockState state,
                                  Direction direction, FluidState fluidState, CallbackInfo ci) {
        ...
    }
}
```

**Signature stability.** `spreadTo(LevelAccessor, BlockPos, BlockState,
Direction, FluidState)` has been byte-stable since MC 1.13 — no per-cell
descriptor drift 1.18.2 → 1.21.1. Same mixin body works across all 8 cells;
only the package + bridge class name changes. Verified this claim by
inspection (no direct descompile of `FlowingFluid.class` — the sources JAR
on hand only had Forge patches which don't touch the descriptor).

### 3. Bridge-side attribution wire-up (2 hooks per cell)

The pattern is the same in every cell:

1. **Bucket-empty side** (existing `bucketUse` / `onFillBucket` handler):
   after the existing `submitBucketEmpty(...)`, seed the memory:
   ```java
   Guardian g = <Cell>.guardian();
   if (g != null) {
       FluidSourceMemory mem = g.fluidSourceMemory();
       if (mem != null) {
           mem.recordBucketEmpty(worldId, pos.getX(), pos.getY(), pos.getZ(),
                   player.getUUID(), player.getName().getString(),
                   System.currentTimeMillis());
       }
   }
   ```
2. **Spread side** (new `fluidFlow` bridge method or inline `vg$submitFluidFlow`
   helper for forge cells that lack a bridge class): look up, promote,
   fall back to `Sentinel.FLUID`:
   ```java
   FluidSourceMemory.Record rec = mem.lookup(worldId, x, y, z, now);
   UUID actorUuid = null;
   String actorName = Sentinel.FLUID;
   if (rec != null && rec.actorUuid != null) {
       actorUuid = rec.actorUuid;
       actorName = rec.actorName;
   }
   s.submitFluidFlow(actorUuid, actorName, worldId, x, y, z, fluidBlockId,
           MixinHotEventFilter.PREFIX_FLUID + ":" + kind);
   ```

### 4. Reserved `#fluid` sourceTag prefix for the kill-switch

Every fluid-flow submission tags with `sourceTag = "#fluid:" + kind` where
`kind ∈ {"water", "lava"}`. `MixinHotEventFilter.PREFIX_FLUID = "#fluid"`
was added to the filter, so `actions.mixinHotEvents=false` now
short-circuits fluid-tick storms alongside `#fire`/`#natural`/`#dispenser`.

**Reserved prefix registry** (as of X3):
- `#fire` — W1a FireBlockMixin
- `#natural` — W1b/c SpreadingSnowyDirt / Leaves / Ice / ConcretePowder
- `#dispenser` — W1c DispenserBlockMixin
- `#fluid` — X3 LiquidBlockMixin (this wave)

Do NOT reinvent prefixes. If your wave adds a new hot-tick mixin producer,
either reuse `#natural` (default for growth/spread/form/fade/decay) or add a
new PREFIX_* constant to `MixinHotEventFilter` in the same commit.

### 5. Fluid registry access — MC-version split

- 1.18.2 / 1.19.2 — `Registry.FLUID.getKey(fluid)`
- 1.20.1 / 1.21.1 — `BuiltInRegistries.FLUID.getKey(fluid)`

Add the appropriate import per cell. Same split as `Registry.ITEM` /
`BuiltInRegistries.ITEM` documented in the main skill's registry table.
`Fluid`-side check: `path.contains("lava")` distinguishes water from lava
across every vanilla + modded fluid, since modded lava-likes uniformly
carry "lava" somewhere in the path.

## Wave close-out artifacts

### Test coverage (720/720 pass)

- `FluidSourceMemoryTest` (9 tests) — radius / TTL / cross-world / eviction /
  overwrite / constructor validation / 2-min-exactly.
- `BucketSpillTracebackTest` (5 tests) — end-to-end attribution chain using a
  fake `EventSubmitter` at file bottom (per test-file discipline).
- `FluidFlowRollbackTest` (4 tests) — engine `isRollbackable`, plan admission,
  rollback clears to air, restore re-applies fluid.
- `RollbackExpansionParityTest` — added `FLUID_FLOW` to the supported list.
- `ActionTypeTest.idsAreUniqueContiguousAndExpanded` — 39 → 40.

### Ring-buffer eviction test trap

First cut of `FluidSourceMemoryTest.ringBufferEvictsOldestEntriesOverCap`
inserted 8 entries at `(i, 64, 0)` and checked `lookup(0, 64, 0)` returned
null. It failed because entries 4..7 were still within the 8-block radius of
the check point. Fix: insert entries at `(i*100, 64, 0)` so they're all
outside each other's radius, then check `lookup(0, 64, 0) == null` AND
`lookup(400, 64, 0) != null`. **Rule for future positioned-memory tests:**
when asserting eviction, use insert positions that are farther apart than
the memory's radius, so eviction is provable independently of the radius
filter.

## Followups (opened, not scoped for X3)

- CoreProtect `WATER_FLOW` / `LAVA_FLOW` / `LIQUID_TRACKING` config keys
  have no VG equivalent. If operators ask, add three booleans under
  `actions` in v1.3.2.
- Forge cells (1.18.2/1.19.2/1.20.1) ship `LiquidBlockMixin` source files
  for parity but no runtime mixin JSON — same convention as all other Forge
  mixins in this repo. Bucket-empty seed side still works via
  `ForgeEvents.onFillBucket`; spread producer is dormant until a future
  wave wires Forge mixin JSON.
- CoreProtect's `flowDuplicateCache` suppresses re-fires in a flood-tick
  loop. VG's coalescer does not fold successive fluid-flow rows at the
  same coord within a short window. Track as an X6-style follow-up if
  drop rate on the fluid stream shows up in production `/vg status`.
- The wave shipped a new `network.vonix.guardian.core.attribution.Sources`
  class carrying `Sources.FLUID` for future `/vg lookup src:<name>` filter
  work. If X4/X5 adds other source classifiers (`#hopper`, `#portal`,
  `#command`), append to `Sources` alongside; keep it as a frozen registry
  parallel to `Sentinel.ALL`.

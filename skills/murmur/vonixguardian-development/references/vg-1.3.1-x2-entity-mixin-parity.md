# v1.3.1 X2 — Ledger-parity per-entity mixins (field notes)

Use when adding a **per-entity dedicated mixin** (Ravager, EnderDragon, SnowGolem,
FallingBlockEntity, LightningBolt, Silverfish, Wolf, Cat, Sheep, Evoker,
CopperGolem, etc.) to reach Ledger coverage on entity-caused block-changes.
Companion to `references/mixin-tighten-redirect-pattern.md` which covers the
block-side (fire/spread/leaves/ice/dispenser) variant.

## When per-entity vs generic

- Generic `LivingDestroyBlockEvent` (Forge/NeoForge) + `LivingDestroyBlockMixin`
  (Fabric) catches the *break-half* of most entity griefing but loses the
  entity-type sentinel to a generic `#unknown` or aggregate mob attribution.
- **Per-entity dedicated mixin** is what gives you the `#<entity>` sourceTag
  and lets operators `/vg lookup a:#ravager r:5` cleanly. That's the whole
  parity gap Ledger closes and X2 closed.
- Ship a per-entity mixin when:
  1. The vanilla mutation is NOT via `Level.destroyBlock` on a `LivingEntity`
     source (SnowGolem trail, Silverfish infest, LightningBolt fire spawn,
     FallingBlockEntity land — none of these fire `LivingDestroyBlockEvent`).
  2. The event fires but you want a stable `sourceTag` (Ravager, EnderDragon).
  3. The mutation is a **state change** not a break-then-place (Silverfish
     stone→infested_stone) — `entityChange` dispatcher, not break/place.

## Three dispatcher surfaces

Add to each loader bridge (`FabricMixinBridge`, `NeoForgeMixinBridge`) once,
reuse across every entity mixin in that cell:

```java
public static void entityBreak(Entity entity, Level level, BlockPos pos,
                               BlockState oldState, String sourceTag)  // → old→air
public static void entityPlace(Entity entity, Level level, BlockPos pos,
                               BlockState newState, String sourceTag)  // → air→new
public static void entityChange(Entity entity, Level level, BlockPos pos,
                                BlockState oldState, BlockState newState,
                                String sourceTag)                       // → old→new
```

All three produce `ENTITY_CHANGE_BLOCK` actions with:
- `actorUuid = null`
- `actorName = EntitySentinel.of(entity)` → `#mob:<ns>:<path>`
- `sourceTag = one of EntitySentinel.SRC_*`

The `entity == null` case is legitimate for `FallingBlockEntityMixin.fall`
(static method, no `this`) — the dispatcher must handle it and fall back to
`EntitySentinel.UNKNOWN` cleanly.

## Sourcetag registry (X2 additions)

Add as `public static final String SRC_*` constants on every cell's
`EntitySentinel.java`. Mirror the `#fire`/`#natural`/`#dispenser` mixin
kill-switch convention. X2 shipped:

```
SRC_ENDER_DRAGON  = "#enderdragon"
SRC_RAVAGER       = "#ravager"
SRC_SNOW_GOLEM    = "#snow_golem"
SRC_GRAVITY       = "#gravity"
SRC_LIGHTNING     = "#lightning"
SRC_SILVERFISH    = "#silverfish"
```

Follow-on waves should extend the same file with `SRC_EVOKER`, `SRC_COPPER_GOLEM`,
`SRC_CAT`, `SRC_WOLF`, `SRC_SHEEP` for the remaining P0-Ledger gaps in
`docs/audit`. **The `MixinHotEventFilter` reserved-prefix registry does NOT
yet include these** — plan to fold them in during the diagnostics wave
(X6 in v1.3.1, or the equivalent kill-switch wave) so operators get
per-category toggle.

## The 6 mixin shapes verified in X2 (byte-copyable)

### 1. Break-only via `@Redirect(removeBlock)` — EnderDragon

Target `checkWalls(AABB)` → `ServerLevel.removeBlock(BlockPos, Z)Z`. Snapshot
old state pre-invoke, submit only when `removed == true && !isAir(old)`.

### 2. Break-only via `@Redirect(destroyBlock)` — Ravager

Target `aiStep()` → `Level.destroyBlock(BlockPos, Z, Entity)Z`. Same shape.
The `Entity` parameter is the ravager itself — pass it through to the
underlying call, use `(Ravager)(Object)this` for actor.

### 3. Place-only via `@Redirect(setBlockAndUpdate)` — SnowGolem, LightningBolt

Target the vanilla-mapped `Level.setBlockAndUpdate(BlockPos, BlockState)Z`
or `ServerLevel.setBlockAndUpdate(...)`. LightningBolt's `spawnFire` has
TWO ordinals of this call (impact + spread) — a single `@Redirect` on the
mapped signature **auto-multiplexes across both invoke sites**. Do NOT
copy Ledger's two `@Inject(ordinal=0/1)` pair unnecessarily.

### 4. Two-hook break+place — FallingBlockEntity

`fall(Level,BlockPos,BlockState)` is **static** in vanilla — the redirect
handler must be `private static`, pass `null` as the entity to the bridge.
`tick()` is instance-scoped — normal handler, use `(FallingBlockEntity)(Object)this`.
Ledger uses `@ModifyArgs` on the tick path to capture `blockState` from a
`@Shadow` field; the guarded `@Redirect` variant is cleaner and gets both
halves tagged `#gravity`.

### 5. Full state-change — Silverfish infest

**Inner-class goal target.** Use `@Mixin(targets = "...Silverfish$SilverfishMergeWithStoneGoal")`
because the goal is a package-private inner class not reachable via `Class`.
The mixin **MUST extend `RandomStrollGoal`** (which the vanilla goal extends)
or MixinExtras rejects the extends chain at apply time:

```java
@Mixin(targets = "net.minecraft.world.entity.monster.Silverfish$SilverfishMergeWithStoneGoal")
public abstract class SilverfishMixin extends RandomStrollGoal {
    public SilverfishMixin(PathfinderMob mob, double speed) { super(mob, speed); }
    ...
}
```

Target `start()` → `LevelAccessor.setBlock(BlockPos, BlockState, I)Z`. Snapshot
old state via `access.getBlockState(pos)` pre-invoke, dispatch to `entityChange`
(old→new, both non-air).

Access to the enclosing mob is `this.mob` (inherited from `RandomStrollGoal`).
See `.level` field vs `.level()` method note below — Silverfish is the only
X2 mixin that trips on this because it's the only one that calls `<mob>.level`
from inside the mixin body.

### 6. WrapOperation is a Ledger detail, not required

Ledger uses `@WrapOperation` (MixinExtras) for its silverfish call-for-help
and infest hooks. Guarded `@Redirect` gets the same coverage without the
extra dep. Do not import mixinextras just for parity.

## MC-version drift (X2 verified 1.18.2 → 1.21.1)

| Symbol / signature                                       | 1.18.2 | 1.19.2 | 1.20.1 | 1.21.1 |
|----------------------------------------------------------|--------|--------|--------|--------|
| `EnderDragon.checkWalls(AABB) → boolean`                 | ✅     | ✅     | ✅     | ✅     |
| `Ravager.aiStep()` calls `Level.destroyBlock(pos,Z,Entity)` | ✅   | ✅     | ✅     | ✅     |
| `SnowGolem` at `net.minecraft.world.entity.animal.SnowGolem` | ✅ | ✅   | ✅     | ✅     |
| `FallingBlockEntity.fall(Level,BlockPos,BlockState)` static | ✅  | ✅     | ✅     | ✅     |
| `LightningBolt.spawnFire(int)` uses `setBlockAndUpdate`  | ✅     | ✅     | ✅     | ✅     |
| `Silverfish$SilverfishMergeWithStoneGoal` inner class    | ✅     | ✅     | ✅     | ✅     |
| `Entity.level` accessor                                  | field  | field  | method | method |
| `Registry.BLOCK` vs `BuiltInRegistries.BLOCK`            | Registry | Registry | BuiltInRegistries | BuiltInRegistries |

The cookbook's older warning about "`EnderDragon.checkWalls` signature
changed between 1.18.2 and 1.20+" was misleading — the signature stayed
`boolean checkWalls(AABB)`; only the surrounding call site changed
(now `flag1 = this.level().removeBlock(...)` uses the method, previously
was field). The `@Redirect` target descriptor is unaffected because it
matches on the inner `removeBlock` INVOKE, not on `checkWalls` itself.

## The `.level()` vs `.level` gotcha for Silverfish

X2 shipped a bug during first pass: `SilverfishMixin` used
`this.mob.level().dimension()` (method), which fails to compile on 1.18.2
and 1.19.2 where `Entity.level` is a **public field**. Fix: use
`this.mob.level` (no parens) on 1.18.2/1.19.2 cells, keep `.level()` on
1.20.1/1.21.1 cells.

This ONLY affects mixins that reach an entity variable from inside the
mixin body. Mixins that receive `Level` as a redirect parameter (Ravager,
FallingBlockEntity land side, LightningBolt) have no version conditional
because the parameter carries the type already.

The generic detection recipe:

```bash
# From the worktree root:
grep -rn "\.level()" mc-1.18.2/*/src/main/java/**/mixin/  # should be empty
grep -rn "\.level()" mc-1.19.2/*/src/main/java/**/mixin/  # should be empty
```

## Forge cells (1.18.2 / 1.19.2 / 1.20.1) — no wired mixin JSON

The 3 Forge cells have a `mixin/` source directory but no
`.mixins.json` config — the classes compile but are never applied at
runtime on Forge. **Ship source parity anyway** (mirroring how W1a/b/c
ships FireBlockMixin on Forge cells). Runtime coverage on those loaders
continues through the aggregate `LivingDestroyBlockEvent` handler in
`ForgeEvents.java`.

Forge cells have no `ForgeMixinBridge` class — the FireBlockMixin.java
pattern is to inline the helpers as `private static vg$submitXxx` methods
at the bottom of each mixin file, referencing `VonixGuardianForge.guardian()`
directly. Byte-copy that shape for entity mixins too; do NOT introduce a
new `ForgeMixinBridge` for a wave that already has no wired JSON.

## Mixin JSON registration checklist

For each of the 4 Fabric cells:
`mc-<ver>/fabric/src/main/resources/vg.mixins.json` — append the 6 (or N)
new class names to the `"mixins"` array, keep sorted.

For NeoForge 1.21.1:
`mc-1.21.1/neoforge/src/main/resources/vg-neoforge.mixins.json` — same shape.

**Do NOT** hand-edit these five JSONs individually — use a Python script
that JSON-parses, deduplicates via `set`, resorts, and re-emits with
`indent=2`. Silent drift between cells is otherwise a matter of when.

## Test harness template

Model the bridge dispatcher trio dep-free (no MC imports) so the tests run
under `:core:test`. Mirrors `FireGuardHarness` from W1a. Ship as
`core/src/test/java/network/vonix/guardian/core/mixinperf/EntityMixinGuardHarness.java`.

Public surface:

```java
public static boolean guardedEntityBreak(EventSubmitter s, String actorSentinel,
        String worldId, int x, int y, int z, String oldBlockId, boolean oldWasAir,
        String sourceTag, boolean changed) {
    if (changed && oldBlockId != null && !oldWasAir) {
        s.submitEntityChangeBlock(null, actorSentinel, worldId, x, y, z,
                oldBlockId, "minecraft:air", sourceTag);
    }
    return changed;
}

// symmetrical guardedEntityPlace + guardedEntityChange
```

Plus a `Recording implements EventSubmitter` with a `List<Captured>` for
`submitEntityChangeBlock` calls and no-op stubs for every other method
(the interface is wide — inline them at the bottom of the harness, do NOT
share across test files, per the FireGuardHarness rule).

Per-entity test file asserts:
- 1 row on a real mutation with the right sourceTag / actorName / old / new IDs.
- 0 rows when `changed=false` (protected region, hot biome, etc.).
- 0 rows when the guard predicate rejects (`oldWasAir=true` for breaks,
  `newWasAir=true` for places).
- The `SRC_*` constant string is stable — one pin per test class so a
  sloppy rename doesn't silently drop operator lookup filters.

## Docs discipline

Append a **Wave X<N> section** to `docs/PERF-NOTES-1.3.1.md` (or the
current major's PERF-NOTES) with:
- Coverage lift per entity (before/after, per loader).
- Reserved sourceTag registry addition.
- MC-version drift discoveries.
- Which cells got wired JSON vs shipped source-only.
- Hot-path budget claim (usually "zero after warmup, same as W2 baseline"
  — entity mutations fire at O(entity × tick), not O(random-tick × block),
  so allocation dominance is not the right lens; no JMH bench needed).

## Related waves and files

- `references/mixin-tighten-redirect-pattern.md` — the block-side variant
  (FireBlock/SpreadingSnowyDirt/Leaves/Ice/ConcretePowder/Dispenser).
- `references/vg-1.3.0-w4-diagnostics-kill-switch.md` — reserved
  sourceTag-prefix registry (`#fire`, `#natural`, `#dispenser`) that new
  X2 tags should join in the follow-on diagnostics wave.
- `references/vg-ledger-comparison-2026-07.md` — the ongoing Ledger-parity
  scoreboard; update it when a wave closes a P0 gap.

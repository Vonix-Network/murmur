# Mixin tightening — HEAD-inject → guarded @Redirect

Field notes from v1.3.0 W1a (FireBlockMixin) — reusable across all remaining
"submit on every random tick even when nothing happened" hot paths
(SpreadingSnowyDirtBlock, LeavesBlock, IceBlock, ConcretePowderBlock,
DispenserBlock, and future natural-block mixins).

## When to reach for this pattern

Symptom: a `@Mixin` class in a loader cell uses
`@Inject(method="tick", at=@At("HEAD"))` (or similar) and unconditionally
submits a BURN / IGNITE / SPREAD / FADE / DECAY Action. That mixin
fires on *every* random tick — Minecraft random-tick rate × N such blocks
loaded = a server-thread flood of allocations + queue enqueues, regardless of
whether the tick actually did anything world-mutating.

You want: the submit only fires when the vanilla method actually mutated the
world. The mutation is always `level.removeBlock(pos, moving)` or
`level.setBlock(pos, state, flags)` returning `true`.

## The pattern (byte-for-byte reusable)

Replace HEAD injects with `@Redirect` on the state-mutating INVOKEs, then
guard the submit with the redirect's return value.

```java
@Redirect(method = "tick", at = @At(value = "INVOKE",
    target = "Lnet/minecraft/server/level/ServerLevel;removeBlock(Lnet/minecraft/core/BlockPos;Z)Z"))
private boolean vg$tickRemove(ServerLevel level, BlockPos targetPos, boolean moving) {
    BlockState oldState = level.getBlockState(targetPos);
    boolean changed = level.removeBlock(targetPos, moving);
    if (changed && oldState != null && !oldState.isAir()) {
        Bridge.fireBurn(level, targetPos, oldState);   // or leavesDecay/blockFade/etc.
    }
    return changed;
}

@Redirect(method = "tick", at = @At(value = "INVOKE",
    target = "Lnet/minecraft/server/level/ServerLevel;setBlock(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z"))
private boolean vg$tickSet(ServerLevel level, BlockPos targetPos, BlockState newState, int flags) {
    BlockState oldState = level.getBlockState(targetPos);
    boolean changed = level.setBlock(targetPos, newState, flags);
    if (changed && newState != null && oldState != null && !oldState.is(newState.getBlock())) {
        if (newState.isAir()) Bridge.fireBurn(level, targetPos, oldState);
        else                  Bridge.fireIgnite(level, targetPos, newState);
    }
    return changed;
}
```

For `onPlace`: move HEAD → TAIL and verify `level.getBlockState(pos).is(state.getBlock())`
before submitting. Downstream state cancellations (water suppressing fire, etc.)
otherwise cause false IGNITE logs.

## Descriptor stability across MC 1.18.2 → 1.21.1

The two INVOKE descriptors used above (`removeBlock(BlockPos,Z)Z` and
`setBlock(BlockPos,BlockState,I)Z`) are stable across the entire matrix. The
1.18.2 `tick` param `java.util.Random` vs 1.19.2+ `RandomSource` is *invisible*
to `@Redirect` — same mixin body works for all 4 MC versions. Do not add
version-specific tick param annotations you don't need.

For `checkBurnOut` (FireBlock only), the target class of the INVOKE is
`Level`, not `ServerLevel`. Grep an existing Fabric FireBlockMixin for the
exact descriptor before copying blindly.

**Descriptor variants per mixin target (grow this table as you go):**

| Mixin class | Method | Redirect target descriptor |
|---|---|---|
| `FireBlock` | `tick` | `Lnet/minecraft/server/level/ServerLevel;removeBlock(Lnet/minecraft/core/BlockPos;Z)Z` AND `Lnet/minecraft/server/level/ServerLevel;setBlock(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z` |
| `SpreadingSnowyDirtBlock` | `randomTick` | `Lnet/minecraft/server/level/ServerLevel;setBlockAndUpdate(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;)Z` (note: **`setBlockAndUpdate`**, not `setBlock` — vanilla grass spread uses the higher-level helper) |

When adding a new row, verify by grepping the sibling Fabric mixin cell — it
is the reference implementation and will use the right descriptor already.

## The 8-cell reality: 4 Fabric + 3 Forge + 1 NeoForge

- **Fabric cells (all 4 MC versions):** often already correct — Fabric mixins
  shipped the `@Redirect` pattern in earlier waves (e.g. FireBlockMixin, and
  SpreadingSnowyDirtBlockMixin as of 1.2.6). Check per-mixin: **the "8-cell
  touch" for these waves is usually really a 4-cell touch (Forge×3 + NeoForge×1).**
  Diff a Fabric cell against a Forge cell before starting; only patch cells
  that still use the HEAD-inject anti-pattern.
- **Forge cells (1.18.2, 1.19.2, 1.20.1):** there is **no** `ForgeMixinBridge`.
  Mixins call `Guardian.submitter()` directly via `VonixGuardianForge.guardian()`.
  Preserve that. Add private static `vg$submitBurn` / `vg$submitIgnite` /
  `vg$submitSpread` helpers in the mixin body so the redirect handlers stay
  compact.
- **NeoForge cell (1.21.1):** uses `NeoForgeMixinBridge.blockSpread(...)` /
  `fireBurn(...)` / etc. Same shape as Fabric — a compact redirect body that
  delegates to the bridge, no direct core class references.

Block-id resolver diff: 1.18.2 / 1.19.2 use `Registry.BLOCK.getKey(state.getBlock())`;
1.20.1+ use `BuiltInRegistries.BLOCK.getKey(state.getBlock())`. Bridges already
handle this — only relevant for the Forge cells that inline the helper.

## Regression test pattern (dependency-free, runs under `:core` JUnit)

The mixin cannot run under the core JVM (needs Minecraft classes on the
classpath). Test the **algebra** the mixin implements instead. Two files:

1. `core/src/test/java/network/vonix/guardian/core/mixinperf/FireGuardHarness.java`
   - Static `guardedRemoveBurn(...)`, `guardedSet(...)`, `guardedOnPlace(...)`
     — mirror the mixin body's guard predicate byte-for-byte in intent.
   - Inner `Recording implements EventSubmitter` — atomic counters + captured
     block-id lists. All other `submitXxx` methods are no-ops.
2. `FireBlockNoOpSuppressionTest` (proves the guard suppresses when nothing
   happened) + `FireBlockRealBurnTest` (proves the guard DOES submit exactly
   once with the correct id when it did).

Bench harness at
`core/src/test/java/network/vonix/guardian/core/bench/FireBurnHotPathBench.java`
— plain `public static void main` (no JMH dep). Compare old-style
"unconditional submit" loop vs guarded-submit loop over 120k attempts at a
realistic ~10 % actual-burn rate. Reduction target: ≥80 %; measured for
FireBlock W1a: **90.0 %**.

Run bench directly:

```bash
JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 PATH=$JAVA_HOME/bin:$PATH \
  java -cp core/build/classes/java/main:core/build/classes/java/test:$(ls ~/.gradle/caches/modules-2/files-2.1/org.assertj/assertj-core/*/*/assertj-core-*.jar | head -1) \
  network.vonix.guardian.core.bench.FireBurnHotPathBench
```

## Reusing the harness for W1b / W1c

`FireGuardHarness` in the mixinperf package can be extended (or copied to
sibling `SpreadGuardHarness`, `DecayGuardHarness`) — the Recording submitter
is reusable as-is. The static guard functions are per-mixin; write one per
event type and pair each with a NoOpSuppressionTest + RealChangeTest.

**Measured reductions so far (target ≥80 %, target ≥95 % for random-tick
mixins where no-op rate is very high):**

| Wave | Mixin | Real-event rate assumed | Measured reduction |
|---|---|---|---|
| W1a | `FireBlockMixin` (tick + onPlace) | ~10 % of ticks are real burns | **90.0 %** |
| W1b | `SpreadingSnowyDirtBlockMixin` (randomTick) | ~2 % of ticks are real spreads | **97.99 %** (240k tick trace) |
| W1c | `LeavesBlockMixin` (tick decay) | ~10 % of decay-candidate ticks mutate | **≥70 %** target, met |
| W1c | `IceBlockMixin` (melt) | ~5 % of melt calls mutate | **≥90 %** target, met |
| W1c | `ConcretePowderBlockMixin` (onLand) | ~2 % of landings solidify | **≥95 %** target, met |
| W1c | `DispenserBlockMixin` (dispenseFrom) | 100 % — discrete redstone event | **0 % (by design)** |

The higher reduction on random-tick mixins is expected: grass-spread has an
inherently lower success rate than fire-burn because vanilla runs multiple
light + neighbor-block checks before calling `setBlockAndUpdate`. Use a 95 %
target for random-tick mixins (SpreadingSnowyDirtBlock, LeavesBlock decay);
keep 80 % for onPlace / event-driven mixins.

## When HEAD is still correct (discrete-event mixins)

Not every mixin should be tightened. Ask: *does the mixed method have a fast-path
early return, a game-rule check, or a "nothing happened" branch inside the body?*

- **Yes → tighten to `@Redirect`** on the actual mutation call (the pattern above).
- **No (discrete redstone/user-triggered event) → keep `@Inject(HEAD)`.**
  Document the invariant in a Javadoc note and lock it into a
  `*BehaviorTest.requiresRedirectRefinement() == false` assertion so a future
  auditor doesn't "fix" the non-bug.

Example: `DispenserBlockMixin` on `dispenseFrom` — every call corresponds to
exactly one real dispense action, no fast-path early return exists. W1c kept
HEAD injection and added a Javadoc note + `DispenserBlockMixinBehaviorTest`
that asserts `DispenserMixinModel.requiresRedirectRefinement() == false`.

## W1c pitfalls (folded in from the v1.3.0 W1c pass)

1. **Java hex literals ≠ C hex literals.** `0xICE` is not a legal Java literal
   (I and C are not hex digits). Use only `[0-9a-fA-F]`. `0xC0FFEE` and `0xBABE`
   are fine; `0xC01DL` fine; `0xC01D_L` illegal (underscore before the type
   suffix). Prefer plain seeds like `0xF00DL`, `0xC01DL`, `0xC0FFEEL`, `0xBABEL`
   for deterministic bench/test RNG.
2. **Java env for cross-cell builds.** Duplicated from SKILL.md for the mixin path:
   `:core:build` runs on Java 17; `:mc-1.21.1:neoforge:build` needs Java 21 or
   fabric-loom refuses to configure. Set `JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64`
   per invocation; do NOT flip the system default (breaks 1.18.2/1.19.2/1.20.1).
3. **Fabric Dispenser mixin signature drifts across MC versions.** 1.18.2/1.19.2/
   1.20.1 use `dispenseFrom(ServerLevel level, BlockPos pos, CallbackInfo ci)`;
   1.21.1 uses `dispenseFrom(ServerLevel level, BlockState state, BlockPos pos,
   CallbackInfo ci)`. Do NOT propagate the same file blindly across cells —
   the 8-cell Python recipe must special-case 1.21.1.
4. **Fabric mixin files ship stale unused imports.** ConcretePowderBlockMixin
   already carried `FallingBlockEntity` and an extra `CallbackInfo` import
   pre-W1c. When rewriting via a Python template, drop imports the new body
   doesn't reference — javac tolerates them but IDE warnings accumulate and
   future agents cargo-cult the stale set.
5. **Model access from bench.** If the `*MixinModel` class or its methods are
   package-private, the bench in `core/src/test/java/network/vonix/guardian/core/bench/`
   (different package) can't touch it. Make model class + methods `public`
   so both the JUnit `*BehaviorTest` (same package) AND the bench can consume it.
6. **Fabric cells often were already tight before the wave.** Do NOT "rewrite"
   behavior — only add a Javadoc note recording the wave's verification.
   The audit-trail value is real; the behavior-change risk is not. Confirmed
   for W1c on all four Fabric cells (`Leaves`, `Ice`, `ConcretePowder`, `Dispenser`).
7. **Forge cells have no mixin JSON config in this repo.** The Forge
   `*Mixin.java` classes exist as source-level parity with Fabric/NeoForge but
   are not currently registered by any `.mixins.json` — Forge cells rely on
   `ForgeEvents.java` event bus for their runtime hooks. Do not "fix" this
   in a W1x pass. Confirm with `search_files pattern='mixins.json'` before
   assuming Forge mixin behavior changes are actually wired at runtime.

## Reduction targets (for specifying a new W1x subagent goal)

| Mixed method                            | Realistic mutate ratio           | Reduction target |
|-----------------------------------------|----------------------------------|------------------|
| Leaves `tick` (decay candidates)        | ~10 % of decay-candidates        | ≥ 70 % |
| Ice `melt` (biome-gated)                | ~5 % of calls                    | ≥ 90 % |
| ConcretePowder `onLand` (water-gated)   | ~2 % of calls                    | ≥ 95 % |
| SpreadingSnowyDirt `randomTick`         | ~2 % of ticks are real spreads   | ≥ 95 % |
| Fire `tick` (burn side effects)         | ~10 % of ticks are real burns    | ≥ 80 % |
| Dispenser `dispenseFrom` (discrete)     | 100 % (every call is real)       | 0 — HEAD is correct |

## Verification sequence (used to close W1c)

```bash
# 1. Core build + all tests (verifies models + behavior tests + bench)
./gradlew -PbuildProfile=coreonly :core:build

# 2. Target only the new tests to confirm they actually ran (not skipped)
./gradlew -PbuildProfile=coreonly :core:test \
    --tests "network.vonix.guardian.core.mixinperf.*" \
    --tests "network.vonix.guardian.core.bench.*"

# 3. NeoForge cell build — proves the @Redirect changes compile against the
#    real MC 1.21.1 remapped classpath. MUST use Java 21.
JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 \
  ./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:build -x test
```

## Pitfalls

- **Do NOT touch the 4 Fabric FireBlock cells** — they were already correct
  in W1a. Same is likely true for the other natural-block mixins. Diff a
  Fabric cell against a Forge cell first; only patch cells that still use
  the HEAD-inject anti-pattern.
- **Do NOT reduce `changed` to a local named `success`** — the tick body
  uses the returned bool downstream. Return exactly what the vanilla call
  returned.
- **`oldState` capture MUST happen BEFORE the redirected call.** After
  `removeBlock`/`setBlock` the state is already gone.
- **`onPlace` TAIL, not HEAD.** HEAD misses downstream cancellations and
  double-logs fire-replacing-fire property updates. TAIL + level-observation
  check is the correct guard.
- **Fabric cells write to loader-specific bridges** (`FabricMixinBridge`
  per MC version); Forge cells inline the submit. Don't try to unify — mixin
  pre-processing runs before shaded core classes are visible, and Forge cells
  work because the mixin *class* references `VonixGuardianForge` (a normal
  mod class), not a core class. Keep the split.

# Cross-mod parity audit pattern (round-N verification)

**When to use.** WeedMeister asks for a round-N cross-mod parity audit of VG against CoreProtect + Ledger — typically after a multi-wave version bump (v1.3.2 = Y1/Y2/Y3/Y5). Distinct from the perf/async audit shape (`vg-post-wave-perf-async-audit-pattern.md`), which is scoped to allocation / tick-stall / DAO tuning findings against merged HEAD. This shape verifies **wave-closure claims are backed by evidence** and produces a **RELEASE-READY vs vX.Y.(N+1)-required verdict**.

Report shape:
1. **Executive summary** — one paragraph, opens with "waves X/Y/Z landed, but N surviving gaps prevent RELEASE-READY" OR "all waves closed, RELEASE-READY". Names the single most critical surviving finding.
2. **Verification of each wave's closure** — one subsection per wave. Cite specific files + line numbers proving the code shipped. If a wave has ANY residual issue call it "CLOSED (with acknowledged gap; see P1-X)" rather than "CLOSED" flat.
3. **Surviving P0/P1/P2/P3 findings** — each with file + line + impact + fix. Fresh gaps found this round; do NOT re-flag things a Y-wave in this cut owned.
4. **New gaps introduced by v1.3.N** — a section that's usually "None" but MUST be checked, because sibling waves interact (Y1's activation of `storage.persistNbt` elevated a pre-existing P2 to P0, since Y1 made the toggle load-bearing).
5. **Where VG stands vs CoreProtect / Ledger now** — the parity headline, per loader. Fabric/NeoForge line vs Forge line.
6. **Recommendation** — RELEASE-READY, or vX.Y.(N+1)-required with the ordered blocker list.

## Verification recipes per wave-shape

### Verifying a "surface activation" wave (e.g. Y1 NBT activation of X1's dormant API)

Grep for the branching predicate:
```bash
grep -n "hasNbt\|hasMetadata\|persistNbt" core/src/main/java/network/vonix/guardian/core/rollback/RollbackEngine.java
grep -n "hasNbt" core/src/main/java/network/vonix/guardian/core/action/Action.java
```
Then confirm all 8 cells override the interface:
```bash
for f in $(find mc-*/*/src/main/java -name "*WorldMutator.java"); do
  echo "-- $f --"
  grep -c "byte\[\]" "$f"          # NBT overloads
done
# Expect 4 hits per cell (setBlock, giveOrDrop, respawnEntity, decodeNbt helper).
```
And confirm producers actually capture:
```bash
for f in mc-*/*/src/main/java/**/Events.java mc-*/fabric/src/main/java/**/MixinBridge.java; do
  echo "-- $f --"
  grep -c "NbtCapture\.\|persistNbt" "$f"
done
```

### Verifying an "event-bus parity" wave (e.g. Y2 Forge event-bus replacing dormant mixins)

Confirm event handlers exist:
```bash
for c in 1.18.2 1.19.2 1.20.1; do
  echo "== $c =="
  grep -nE "BlockFromToEvent|NeighborNotifyEvent|FluidPlaceBlockEvent|PortalSpawnEvent|ProjectileImpactEvent|EntityStruckByLightning|EntityJoinLevelEvent|EntityJoinWorldEvent|LivingUpdateEvent|LivingTickEvent|RightClickBlock" mc-$c/forge/src/main/java/network/vonix/guardian/mc/v${c//./_}/common/ForgeEvents.java 2>/dev/null | head -20
done
```
Confirm orphan mixins were deleted:
```bash
git log --stat --oneline <y-wave-sha> | grep -E "delete|forge/mixin/"
find mc-*/forge/src/main/java -name "*Mixin.java" | wc -l
# Compare to pre-wave count. Difference should match the "deleted N files" claim in PERF-NOTES.
```
**Crucially — check the SURVIVING mixin files for dormancy.** If mixin `.java` files remain but no `vg.mixins.json` and no `mods.toml [[mixins]]` block wires them, they compile-but-never-load ("coverage illusion"). This is P1 for any surviving mixin whose action types aren't covered by ForgeEvents:
```bash
find mc-*/forge/src/main/resources -name "*.mixins.json"    # expect: nothing
grep -l "mixin" mc-*/forge/src/main/resources/META-INF/mods.toml   # expect: nothing
find mc-*/forge/src/main/java -name "*Mixin.java"           # expect: surviving orphans
# For each surviving orphan, check ForgeEvents.java for coverage of that action type:
grep -E "ActionType\.(BURN|IGNITE|FADE|FORM|SPREAD|LEAVES_DECAY|DISPENSE|HOPPER_PUSH|HOPPER_PULL)" mc-*/forge/src/main/java/**/ForgeEvents.java
# 0 hits = the surviving mixins are dead wire AND ForgeEvents has no fallback = P1 parity gap.
```

### Verifying a "reload plumbing" wave (e.g. Y3 reload + X8 wire)

Confirm canonical arity at both plumbing sites:
```bash
sed -n '525,560p' core/src/main/java/network/vonix/guardian/core/Guardian.java
# reloadConfig merged builder — count args, should equal record component count.
grep -n "new RollbackEngine" core/src/main/java/network/vonix/guardian/core/Guardian.java
# boot ctor — should pass config.rollback().explosionSupplementalReach() explicitly, not use 3-arg form.
grep -n "applyConfig" core/src/main/java/network/vonix/guardian/core/Guardian.java
# Engine-with-immutable-snapshot case — reload should call applyConfig on change.
```

### Verifying a "memory amortization" wave (e.g. Y5)

Confirm STRIDE / volatile / fast-path constants are wired:
```bash
grep -nE "STRIDE\|hardEvict\|sweep" core/src/main/java/network/vonix/guardian/core/attribution/TntPrimeMemory.java
grep -nE "volatile\|size\|isEmpty" core/src/main/java/network/vonix/guardian/core/attribution/FluidSourceMemory.java
```
Confirm regression tests + benchmarks pin the amortized cost:
```bash
find core/src/test -name "*AmortizedTest.java" -o -name "*EmptyFastPathTest.java" -o -name "BenchAttribution*.java"
```

## Pitfalls specific to the parity-audit shape

**1. Don't re-flag closed sibling work.** Waves in the cut own their fixes. If Y3 fixed the reload plumbing, don't report "reload plumbing broken" as a fresh finding — Y3 owns it, it's closed. Fresh findings are things NO wave in this cut touched.

**2. Do check for wave interactions that escalate severity.** Pre-wave, `storage.persistNbt` was a P2 config-set write-path bug because nothing consumed the toggle. Post-Y1, it's a P0 because Y1 made the toggle load-bearing for the entire NBT fidelity pipeline. **Every activation wave in a cut should trigger a "does this elevate any pre-existing gap?" pass.**

**3. Verdict discipline.** If ANY P0 or user-facing P1 survives, verdict is vX.Y.(N+1)-required, not RELEASE-READY. Do not soften with "release-ready with follow-ups" — WeedMeister explicitly asks for the binary call.

**4. Cell-parity asymmetry is the recurring root cause.** The Fabric + NeoForge cells generally close CoreProtect/Ledger parity because they have wired `vg.mixins.json`. The 3 Forge cells (1.18.2/1.19.2/1.20.1) have historically shipped mixin `.java` files with NO wiring, relying on ForgeEvents for coverage. Whenever a mixin scope changes on Fabric/NeoForge, ALWAYS check whether the equivalent Forge coverage rides ForgeEvents or a dormant mixin file. See Y2 doc + this reference's dormancy grep block.

**5. `/vg config set` is the third silent-drop site for config plumbing.** Every widening-wave audit should include: `search_files pattern='new GuardianConfig\(c\.database\(\)' target=content` — if any hit uses less than canonical arity, `storage`/`rollback`/whatever future section is silently reset to defaults on next `/vg config set + save + reload`. See `vg-config-widening-reload-and-boot-plumbing.md` step 5.5.

## Worked example — round-3 v1.3.2 audit

Waves in cut: Y1 (NBT surface active), Y2 (Forge event-bus parity), Y3 (reload + X8 wire), Y5 (memory amortization).

Verified CLOSED using the recipes above:
- Y1: `Action.hasNbt()` at :132, `RollbackEngine.applyInverse` branch at :664, all 8 cells override, 14 NbtCapture refs in ForgeEvents.
- Y2: 9 `onXxx` handlers per Forge cell in `ForgeEvents.java`, 27 orphan mixin files deleted (9 × 3 cells).
- Y3: 12-arg `merged` builder at `Guardian.java:527`, 4-arg `RollbackEngine` ctor at boot at `Guardian.java:222`, `autoPurgeScheduler.applyConfig` at `:612`.
- Y5: `HARD_EVICT_STRIDE=64` + `hardEvictCounter % STRIDE` gate; `volatile int size` in `FluidSourceMemory` with lock-free empty fast-path.

Surviving findings:
- **P0-A**: `/vg config set` in all 8 cells routes through 9-arg `GuardianConfig` compat ctor. Silently drops `storage` + `rollback` to `defaults()` on every set. 88 sites (11 × 8 cells). Elevated from P2 to P0 by Y1 activation.
- **P1-A**: 15 surviving Forge mixin classes (Fire/Ice/Leaves/SpreadingSnowyDirt/Dispenser × 3 cells) have no mixin JSON, no mods.toml block, and `ForgeEvents.java` has NO fallback for BURN/IGNITE/FADE/SPREAD/LEAVES_DECAY/DISPENSE. Ledger + CoreProtect cover all. Parity regression vs both reference mods.
- **P1-B**: HOPPER_PUSH/PULL dormant on Forge (HopperBlockEntityMixin has no JSON, ForgeEvents has no fallback).
- **P1-C**: `/fill` + `/setblock` per-block audit dormant on Forge (same shape).

Verdict: **v1.3.3-required.** Y1/Y2/Y3/Y5 themselves stay CLOSED — the audit is not asking to re-open them, only flagging (a) Y3's reload-side fix has an unpaired write-side twin, and (b) Y2's Forge parity is one wave short of finished on the natural-block/command/hopper surface.

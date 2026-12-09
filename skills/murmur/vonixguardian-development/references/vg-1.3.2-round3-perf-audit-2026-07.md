# v1.3.2 Round-3 perf/async audit — findings + calibration lessons

**Base commit:** `7e2d4b1` (mod_version 1.3.2, 2026-07-03)
**Audit scope:** verify Y1/Y2/Y3/Y5 landed; hunt regressions introduced by NBT
capture, Forge event-bus parity, reload atomic swap, volatile field changes.

Companion to `vg-post-wave-perf-async-audit-pattern.md` (which codifies the
report shape). This file captures the ROUND-3-SPECIFIC calibration lessons
and the one finding that warranted a v1.3.3.

## Recommendation delivered

**v1.3.3-required** for finding G-Y3-3 (below). Nothing else warranted
blocking release; two P2 nits (reload swap order, AutoPurge reschedule race)
noted as v1.3.3 nice-to-haves.

## The finding that broke the tie: G-Y3-3

`GuardianCommands.withValue` / `withActions` (all 4 loader cells) STILL uses
the 9-arg `theme`-shim `GuardianConfig(...)` overload:

```java
private static GuardianConfig withActions(GuardianConfig c, GuardianConfig.Actions a) {
    return new GuardianConfig(c.database(), c.queue(), c.logFile(), a,
        c.permissions(), c.lookup(), c.privacy(), c.purge(), c.theme());
    // ↑ 9-arg = theme-shim ctor. Silently fills:
    //   storage → Storage.defaults()          (persistNbt=false)
    //   rollback → Rollback.defaults()        (reach=16)
    //   language → "en_us"
}
```

`Guardian.reloadConfig` (Y3 P0-1 fix) uses the canonical 12-arg ctor and
preserves everything. But `/vg config set actions.logBlocks true` calls
`withActions` → reloadConfig → and the "merged" config carries the FRESH
`.storage()` etc., not the OLD ones. **Net result:** every `/vg config set`
undoes the exact damage Y3 fixed for `/vg reload`.

**Confirmed present in all four cells** via
`grep -c "new GuardianConfig(c.database(), c.queue()" mc-*/*/src/main/java/*/common/GuardianCommands.java`
→ 11 occurrences each cell.

**Same defect class as round-2 P0-1.** Y3 tightened one plumbing site;
`/vg config set` is a third plumbing site nobody audited.

## Calibration lessons (report-shape refinements)

### Lesson 1: documented same-thread invariants are NOT findings

`ForgeEvents.onNeighborNotifyFluid` runs synchronously on tick. It walks up
to 6 neighbours × `FluidSourceMemory.lookup` per fluid tick. Instinct says
"scan-on-tick, flag it P1". Actual analysis: Y5 gave `FluidSourceMemory` a
lock-free volatile-size fast-path so empty-case (99.9 % of ticks on
non-griefed servers) is O(1); griefed-case is bounded by the 4096-entry cap.
This is by-design CoreProtect-parity behavior explicitly documented at
`docs/PERF-NOTES-1.3.2.md:236,267`. **Not a finding.** Downgrade to P3
informational or drop entirely.

**Rule:** before flagging any "runs on tick" hazard, grep the perf-notes
doc for the same subsystem name — if it's documented as an intentional
same-thread invariant with a fast-path escape hatch, do not flag it.

### Lesson 2: JavaDoc claims that don't match the code ARE findings

`AutoPurgeScheduler.java:269-272` JavaDoc says:

> `retentionSeconds` is captured atomically for the next run — an in-flight
> `runNow()` continues under the old cutoff and the next scheduled run picks
> up the new one.

But `retentionSeconds` is read INSIDE `runNow()` at line 217, AFTER the
volatile write in `applyConfig` could land. So the claim is wrong: an
in-flight run DOES observe the new value if applyConfig races it. **Impact
in practice:** benign (either window is valid to purge with) but the
misleading JavaDoc will burn the next author who reads it. **P2, not
blocking, but log it.**

**Rule:** treat JavaDoc that documents a memory-model claim (volatile
timing, happens-before ordering, atomic capture) with the same rigor as
code — read the actual field access ordering and verify the doc matches.
Mismatch = P2 finding.

### Lesson 3: swap-order asymmetry is only a finding when the READ path matters

`Guardian.reloadConfig` writes `this.config = merged` at line 587 BEFORE
`this.gate = localGate` at line 703. Instinct: "race window between the two
volatile stores". Actual analysis:

- Consumers reading `this.gate` in `submit()` care ONLY about the gate's
  internal `Actions` snapshot, which is baked in at gate construction (line
  588 uses `merged.actions()`). Config swap doesn't affect an in-flight
  `submit()`.
- Consumers reading `this.config` for `persistNbt()` gate checks may
  observe new config + old gate. New config's `persistNbt=true` while old
  gate's action filters run means one extra NBT capture per event during
  the ~ms window — wasted work, not a correctness bug.

**P2, not blocking.** Fix is trivial (swap the two lines) but the impact is
"wasted allocations for a ms during reload" — not worth blocking release.

**Rule:** race-window findings need three concrete answers before promotion
to P1:
1. What thread reads the mismatched pair? (usually server thread)
2. What does the mismatch actually cause? (correctness bug, or wasted work?)
3. What's the window in wall-clock terms? (ns, ms, sustained?)
If the answer is "wasted work for a ms", it's P2 or P3 at most.

## Priority-read order that worked for Round-3

Order optimizes for hitting the wave's four target subsystems fastest:

1. `Guardian.java` (top-level: reload path 449-732, boot 173-292, submit
   hot path 778-793) — the reload atomic-swap is the entry point for every
   Y3 change.
2. `AutoPurgeScheduler.java` — new Y3 `applyConfig` method, plus proves Y3
   reload actually calls it.
3. `RollbackEngine.java:1-150` (volatile field + setter + constructor
   wiring for X8 hot-swap).
4. `TntPrimeMemory.java`, `FluidSourceMemory.java` — Y5 fast-path patterns;
   verify STRIDE gate + volatile-size read.
5. NBT capture: one cell (`NeoForgeEvents.java` for 1.21.1 mojmap), then
   spot-check one Forge cell for Y1 wiring and one Fabric cell for the
   two-file producer split.
6. `NeoForgeWorldMutator.java`, `ForgeWorldMutator.java` — the decode side.
7. `GuardianCommands.java` — `/vg config set` + `/vg reload` command
   surfaces. **This is where G-Y3-3 lives; do not skip this file.**
8. Version emission surfaces (`GuardianAPI.PLUGIN_VERSION`,
   `GuardianStatus.render`, `gradle.properties#mod_version`, CHANGELOG).

Approximate call budget: 15-20 read_file / search_files calls sufficient
for a full 4-wave audit if you batch independent reads. Do NOT read every
file end-to-end; use `search_files pattern=<something-specific>` to jump
to the relevant lines.

## Reusable finding classes for future audits

For any wave that widens a config record OR adds volatile fields:

1. **Third-plumbing-site check** — grep `GuardianCommands.java` cells for
   the shim ctor. This is where G-Y3-3 lived; it will live in the next
   config-widening wave too until we fix the pattern.
2. **JavaDoc-vs-code volatility claim audit** — grep for JavaDoc mentions
   of "volatile" + "captured atomically" + "in-flight" and verify the
   sentence matches actual field read ordering.
3. **Swap-order asymmetry** — when `Guardian.reloadConfig` writes multiple
   `this.X = ...`, verify that consumers reading two of them don't observe
   a stale/fresh mismatch. Fix by moving the "read second" field to be
   written first.
4. **Scheduler cancel-race** — every `ScheduledFuture.cancel(false)` +
   `finally { scheduleAt(...); }` pattern has a double-schedule window.
   Guard `scheduleAt` with the same monitor as `applyConfig`.

## What v1.3.2 did NOT introduce (verified clean)

Cleared during audit — do not re-flag in future rounds:

- NBT capture thread-model. `saveWithoutMetadata` / `ItemStack.save` /
  `saveAsPassenger` all run on tick because `BreakEvent` / `LivingDeath` /
  `ItemToss` / `ContainerClose` fire synchronously on tick. Byte[] hand-off
  to async queue is immutable + safe.
- `TntPrimeMemory.hardEvict` — STRIDE=64 gate + HARD_EVICT_ARBITRARY_CAP=128
  bound both present at `TntPrimeMemory.java:75-88,141-151,254-274`.
- `FluidSourceMemory.lookup` fast-path — volatile size read at line 170,
  fast-path exit at line 170 skips the ReentrantLock cycle entirely when
  empty.
- Forge Y2 event-bus parity — three cells (1.18/1.19/1.20) have full
  handler set at `ForgeEvents.java:1111-1298`: fluid/portal/lightning/
  falling-block/TNT-right-click/TNT-projectile/TNT-primed-join.
- Version emission consistency — `gradle.properties`, `GuardianAPI.PLUGIN_VERSION`,
  `GuardianStatus`, CHANGELOG all say 1.3.2.

## When to re-run this audit

Trigger for another Round-N audit:

1. Every wave that touches `Guardian.java` reload OR boot paths.
2. Every wave that widens a config record (steps 5.6 / 5.7 / 5.8 above).
3. Every wave that adds a new volatile field or a new `ScheduledFuture`
   surface (cancel-race candidate).
4. Every wave that adds a new event handler on tick (same-thread invariant
   documented in perf-notes required).

Skip re-audit for waves that are pure tests, pure docs, or pure release
mechanics — those don't shift the perf/async surface.

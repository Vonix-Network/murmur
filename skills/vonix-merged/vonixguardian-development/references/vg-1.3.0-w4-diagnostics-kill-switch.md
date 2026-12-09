# v1.3.0 W4 — Diagnostics + kill-switch config wave

Concrete details from the W4 branch (`feature/v1.3.0-w4-diagnostics`, base `2557a2e`).
Use as a template when adding another operator kill-switch or hot-path rate meter.

## Deliverable shape

1. New `boolean` field on `GuardianConfig.Actions` — `mixinHotEvents` (default `true`).
2. Fast-path predicate in `Guardian.submit(Action)` that gates any action whose `sourceTag`
   begins with reserved mixin prefixes (`#fire`, `#natural`, `#dispenser`).
3. Sliding-window submit-rate meter in `BatchedAsyncWriteQueue` — per-`ActionType` and
   aggregate ("allocation rate"), 30 s window, 1 s bucket granularity.
4. New `/vg status` "Mixin hot events" section that renders the flag state + allocation
   rate + one row per hot-tick mixin ActionType (BURN, SPREAD, IGNITE, FADE, FORM,
   LEAVES_DECAY, DISPENSE, ENTITY_CHANGE_BLOCK).
5. `/vg config get|set actions.mixinHotEvents` in all 8 loader cells.
6. `docs/PERF-NOTES-1.3.0.md` per-wave paragraph + operator playbook.
7. 15 regression tests across 3 new test classes.

## Files that were touched

Modified: `core/Guardian.java`, `core/config/GuardianConfig.java`,
`core/config/ConfigLoader.java`, `core/config/PerWorldConfigStore.java`,
`core/diagnostics/GuardianStatus.java`, `core/queue/BatchedAsyncWriteQueue.java`,
8 × cell `GuardianCommands.java`.

Added: `core/diagnostics/MixinHotEventFilter.java`, `docs/PERF-NOTES-1.3.0.md`,
`core/src/test/java/network/vonix/guardian/core/config/GuardianConfigMixinHotEventsTest.java`,
`core/src/test/java/network/vonix/guardian/core/queue/BatchedAsyncWriteQueueSubmitRateTest.java`,
`core/src/test/java/network/vonix/guardian/core/diagnostics/GuardianStatusMixinSectionTest.java`.

Commit: `dff91d1 feat(1.3.0-w4): mixinHotEvents kill-switch + sliding submit-rate meter`.

## Reusable classification helper

`core/diagnostics/MixinHotEventFilter` is a tiny stateless utility used by
`Guardian.submit` to decide whether a given `sourceTag` came from one of the
W1a/b/c hot-tick mixin pipelines. The contract with W1 is that every mixin-authored
submission carries a `sourceTag` starting with one of three reserved prefixes:

| Prefix        | Mixin family                                                              |
|---------------|---------------------------------------------------------------------------|
| `#fire`       | W1a `FireBlockMixin` (burn / ignite)                                      |
| `#natural`    | W1b/c `SpreadingSnowyDirtBlockMixin`, `LeavesBlockMixin`, `IceBlockMixin`, `ConcretePowderBlockMixin` |
| `#dispenser`  | W1c `DispenserBlockMixin`                                                 |

Zero-allocation on the hot path: `startsWith` against interned string constants, with
a fast-path early return when the tag is null / empty / doesn't start with `#`.

## Fast-path placement pragma

The predicate lives at the top of `Guardian.submit(Action)`, BEFORE
`gate.shouldLog(a)`. It has an explicit `NOTE(W2)` comment marking that W2's
allocation-cut pass will fold it into `EventGate` as a first-class short-circuit
step. When you patch `Guardian.submit()` in a wave, respect that pragma unless the
wave charter says to refactor the gate.

## Backfill heuristic in `ConfigLoader.migrateForwardCompat`

Pre-W4 configs on disk have no `mixinHotEvents` key. Gson deserialises the missing
field to `false` — the UNSAFE value. The migrator paired the backfill with the
already-established W5-07 "all 13 toggles false" heuristic:

```java
boolean vMixinHotEvents = w5_07AllFalse ? true : a.mixinHotEvents();
```

Rationale: a config that predates W5-07 (all 13 toggles false) also predates W4,
so backfilling `mixinHotEvents=true` is safe. A modern config where the operator
has explicitly written `mixinHotEvents=false` (which requires post-W5-07 shape)
is preserved because `w5_07AllFalse` is false in that case.

Generalise this pattern for any future default-true boolean field: piggyback on
the newest known epoch marker in the migrator; do NOT try to disambiguate the
new field alone.

## Sliding-window rate meter internals

`BatchedAsyncWriteQueue.RateBuckets`:

- `AtomicLongArray bucketTimestampSec` — one cell per bucket, stores the second
  the bucket currently represents (or `Long.MIN_VALUE` if never used).
- `LongAdder[] bucketCounts` — one adder per bucket.
- `tick(nowNs)`: `sec = TimeUnit.NANOSECONDS.toSeconds(nowNs)`,
  `idx = floorMod(sec, N)`. If the bucket's stamp ≠ sec, CAS a fresh stamp and
  reset the adder; then increment the adder. The CAS loser observes the winner's
  stamp and just increments.
- `eventsPerSecond(nowNs)`: sum adders whose stamp is in `[nowSec - N + 1, nowSec]`,
  divide by N.

Constants:

- `RATE_WINDOW_SECONDS = 30`
- `RATE_BUCKETS = RATE_WINDOW_SECONDS` (1 second per bucket)

Public API on the queue:

- `Map<String, Double> submitRateByType()` — unmodifiable, omits types whose window
  has fully aged out (rate == 0.0).
- `double allocationRatePerSecond()` — aggregate across all types.

Precision: rounded to 1-second bucket boundaries, so a full-window burst of N
events gives exactly `N/30 events/sec`. Test bands use
`Offset.offset(0.001)` and don't try to freeze time — the meter's write path uses
`System.nanoTime()` directly.

## Sub-tests worth cargo-culting

- `GuardianConfigMixinHotEventsTest.migrate_preW4_config_backfills_mixinHotEvents_true`
  — writes a minimal pre-W4 JSON to a temp path and calls `ConfigLoader.load`,
  asserts the flag came back `true`. Model for future field-backfill tests.
- `GuardianConfigMixinHotEventsTest.modern_config_with_explicit_false_is_preserved`
  — the CRITICAL companion test. Writes a config where at least one W5-07 toggle
  is true and `mixinHotEvents=false`, asserts the false was preserved. Without
  this test the backfill silently clobbers operator intent.
- `BatchedAsyncWriteQueueSubmitRateTest.submitRateReflectsKnownBurstPerType`
  — the template for any sliding-window rate-meter regression test.
- `GuardianStatusMixinSectionTest.guardianSubmitFastPathGatesMixinTaggedActionsWhenFlagOff`
  — exercises the entire path (config → Guardian.submit → gated counter). Model
  for future kill-switch acceptance tests.

## 8-cell command widening (Python anchor recipe)

For `/vg config get|set actions.<newField>`, the structural anchor to insert after
is the `entityChangeLogAllEntities` case. Both get and set switch tables use it as
the last actions case, in every cell. Insert immediately after that case's line
via `t.replace(GET_OLD, GET_NEW, 1)` / `t.replace(SET_OLD_TAIL, SET_NEW, 1)`. The
SET case for the new field MUST use the canonical (widest) `GuardianConfig.Actions`
constructor listing every component, because the compat constructor defaults the
new field, not the existing fields.

## Operator playbook (from `docs/PERF-NOTES-1.3.0.md`)

```
/vg config set actions.mixinHotEvents false
/vg reload
```

Verify with `/vg status`: the "Mixin hot events" section should switch to
`enabled  no (kill-switch engaged)`, and per-type rates trend to `0.00/s` inside
the 30 s window. To re-enable, flip the flag back on and reload. The flag is
hot-swappable because `Guardian.reloadConfig` already treats the `actions`
subsection as HOT (whole-subsection swap on any inequality — see `Guardian.java`
line ~458).

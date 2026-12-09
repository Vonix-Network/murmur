# v1.3.1 X8 — bounding the W5 supplemental EXPLOSION scan

Corollary to `vg-1.3.0-w5-explosion-rollback-fidelity.md`. W5 introduced a
supplemental EXPLOSION scan that dropped the DAO spatial predicate entirely so
the affected-list check could catch blasts whose center sat outside the
caller's radius. Correct semantics, wrong shape: on a griefing-storm server
with 200k unrelated EXPLOSION rows in the caller's time window, the DAO
returned all 200k rows and `RollbackOptions.maxScannedActions` was blown
before the interesting rows were reached.

## The rule

**When a "wider net" scan is needed to catch edge-case rows, widen the DAO
predicate — don't drop it.** Dropping a spatial predicate turns the scan into
"every row in the world in the time window", which is exactly what the
predicate was there to prevent. Widening keeps the scan bounded while still
catching everything the un-widened predicate would miss.

For EXPLOSION rows the widening constant is `MAX_TNT_REACH = 16` blocks
(vanilla TNT affects a ~7-block radius; 16 gives headroom). Modded
mega-explosives can raise it via config.

## The pattern

```java
// Before (W5): supplemental drops the predicate entirely
private static QueryFilter withExplosionOnlyNoSpatial(QueryFilter base) {
    return new QueryFilter(
        ..., /* radius */ null, ..., /* center */ null, null, null, ...);
}

// After (X8): keep predicate, widen by reach
private static QueryFilter withExplosionOnlyWidenedSpatial(QueryFilter base, int reach) {
    Integer r = base.radius();
    Integer widenedRadius = (r == null || r < 0) ? r : r + reach;
    return new QueryFilter(
        ..., /* radius */ widenedRadius, ...,
        base.centerX(), base.centerY(), base.centerZ(), ...);
}
```

The row-admission logic (`ExplosionAffectedList.anyWithinRadius`) is unchanged
— widening only relaxes the pre-filter, so it never over-admits. Blasts whose
center sits farther than `reach` from the caller's radius edge cannot have an
affected-list that reaches into the caller's radius (vanilla TNT's
affected-list stays within its blast radius).

## Config knob shape

`GuardianConfig.Rollback(int explosionSupplementalReach)` — new nested record,
default 16, `validate()` clamped to `[0, 1024]`. 1024 is the sanity cap;
beyond it the supplemental becomes effectively unbounded again, which is
exactly what X8 fixes.

## Compact-canonical null-backfill trick (widening a config record without touching ConfigLoader)

The `vonixguardian-development` "widen a config record" recipe lists 5 steps
including "update `ConfigLoader.migrateForwardCompat()` to backfill a sensible
default for old configs on disk". For an X8-shaped widening where the new
field is a **nested record whose absence in JSON is a legitimate legacy
condition** (Gson deserialises absent keys to `null`), you can skip the
`ConfigLoader` step by adding a defensive compact-canonical constructor:

```java
public record GuardianConfig(..., Rollback rollback, ...) {

    /** Compact canonical constructor — backfills rollback for legacy configs. */
    public GuardianConfig {
        if (rollback == null) rollback = Rollback.defaults();
    }
    ...
}
```

This backfills at record-construction time (which Gson does) rather than at
config-load time, so no `ConfigLoader` change is required. Trade-off: it only
handles the `null` case; if the record shape drifts internally (e.g. a Rollback
field grows), you still need a normal migration. Use for pure additive nesting;
use `migrateForwardCompat` for anything more complex.

**Do NOT combine this with a default-true boolean.** The Gson boolean ambiguity
pitfall documented in `vonixguardian-development` (missing JSON key
deserialises to `false`, clobbering a legitimate operator-set `false`) still
applies to fields inside the nested record. If the widened record contains a
default-true boolean, use the epoch-marker heuristic (see W4 kill-switch notes)
in `migrateForwardCompat` for that boolean specifically.

## Regression coverage shape

Every "wider net" scan MUST have a regression test that captures the DAO query
via `ArgumentCaptor<QueryFilter>` and asserts the predicate shape — not just
that the plan is correct. Two failure modes:

1. **Correctness regression**: someone drops the predicate again "for
   correctness". Caught by the affected-list-reach test.
2. **Shape regression**: someone silently reverts the widening to `null`. NOT
   caught by any correctness test because the result set is a superset of
   correct — the plan still contains the right rows, it just took 100k DAO
   rows to find them. MUST be caught explicitly with:

   ```java
   ArgumentCaptor<QueryFilter> captor = ArgumentCaptor.forClass(QueryFilter.class);
   verify(dao, times(2)).query(captor.capture(), anyInt(), anyInt());
   QueryFilter supplemental = captor.getAllValues().get(1);
   assertThat(supplemental.radius()).isEqualTo(baseRadius + expectedReach);
   assertThat(supplemental.centerX()).isNotNull();
   ```

Also test the config-driven reach with a smaller override (e.g. `reach=4`) so a
future refactor that hard-codes `MAX_TNT_REACH` back into the shim gets caught.

For the "griefing storm doesn't blow budget" test, model the widened DAO's
behavior by returning an empty supplemental page — not a page of far-away rows.
The pre-X8 code would have received a page of 200 far rows and burned budget
on `anyWithinRadius` false negatives; under X8 the DAO drops them at query
time, so the correct model is "supplemental returns nothing". Then set a tight
`maxScannedActions=500` in `RollbackOptions` and assert the plan completes.

## Related patterns to check when you see this shape

Grep for `null` in any `with*NoSpatial` / `without*Predicate` shim in the
codebase. Every one is a candidate for the same widening fix. Not all are
wrong — some genuinely need the wider net (e.g. a `#global` search) — but if
the caller ever passes a bounded filter to one of these shims, it's a shape
bug of the W5→X8 kind.

Owner filter shims to inspect (as of v1.3.1):
- `RollbackEngine.withExplosionOnlyWidenedSpatial` — X8 owns this; correct.
- Any future `withXxxOnlyNoSpatial` shim for a producer whose affected-list
  can reach outside a stored coord (piston chains, WorldEdit-shaped effects,
  large modded explosives). Apply the same widen-don't-drop rule.

## Files touched by X8 (canonical example)

- `core/src/main/java/network/vonix/guardian/core/rollback/RollbackEngine.java`
  — `MAX_TNT_REACH` constant, 4-arg constructor, `supplementExplosions()` uses
  widened shim.
- `core/src/main/java/network/vonix/guardian/core/config/GuardianConfig.java`
  — `Rollback` nested record, `defaults()`, `validate()`, compact canonical
  constructor null-backfill.
- `core/src/test/java/network/vonix/guardian/core/rollback/SupplementalScanBoundedTest.java`
  — 6 regression cases (widened-predicate capture, config-driven reach,
  vanilla-reach correctness, griefing-storm budget, `#global` skip, radius
  regression guard).
- `docs/PERF-NOTES-1.3.1.md` — X8 section.

Commit shape: `feat(v1.3.1 X8): bound W5 supplemental explosion scan by MAX_TNT_REACH`.
Base commit: `74a84d7`. Branch: `feature/v1.3.1-x8-w5-bounding`.

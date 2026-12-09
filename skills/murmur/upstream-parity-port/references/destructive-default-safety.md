# Destructive defaults: keep absence of evidence away from deletion

Use when a ported (or newly written) code path decides whether to DELETE, EVICT,
KICK, or otherwise destroy live state. The defect class: a lookup fails, the failure
is normalised to an empty value, and the destructive branch reads
"nothing is there" instead of "I do not know".

## The shape

```text
lookup() -> error
  .ok() / unwrap_or_default() / ?? [] / catch { return null }
  -> empty collection
  -> count == 0
  -> DELETE
```

Every step is individually defensible. The composition is a live-data deletion
triggered by a network error, a wrong endpoint, or a permission the process lacks.

## Encode the three-state answer in the type

```rust
pub enum Decision { Keep, Delete, RetryLater, DropRowOnly }

pub fn empty_decision(occupants: Option<usize>, exists: bool) -> Decision {
    if !exists { return Decision::DropRowOnly }
    match occupants {
        None => Decision::RetryLater,   // unknowable is NOT empty
        Some(0) => Decision::Delete,
        Some(_) => Decision::Keep,
    }
}
```

A caller that cannot answer passes `None`. There is no path from `None` to `Delete`,
so the mistake is unrepresentable rather than merely discouraged.

## Checklist before shipping a destructive path

1. **Read the reference implementation's guard, not just its happy path.** An original
   gating on `hasKnownMemberCollection(x) && x.size === 0` already refused on unknown
   state. Mirror the guard before inventing a richer source of truth.
2. **Prefer state the process already maintains.** A map updated on every event cannot
   fail to answer and cannot 404. A fresh query per decision adds a failure mode the
   original did not have.
3. **Seed that state at boot** from whatever the initial handshake discloses. Often
   there is no later endpoint to recover pre-existing state (a gateway's guild-create
   payload is frequently the only place member/voice occupancy is ever reported). An
   unseeded map answers "empty" for everything until the next event.
4. **Audit every swallow that reaches a destructive branch.**
   ```bash
grep -rn 'unwrap_or_default\|unwrap_or(\[]\|catch (.\{0,3}\?)\|\?\? \[\]' <module>
   ```
   Each hit is a candidate. Log-and-continue is correct for a report; never for a
   delete.
5. **A debounce is not protection unless the re-check can disagree.** If the deferred
   verification calls the same broken source, it always confirms, and the delay only
   widens the window in which the wrong answer is acted on.
6. **Get the ordering right for recoverability.** Delete the external resource first,
   then the tracking row. The reverse leaves an untracked orphan that no reconciler
   will ever retry, because the row identifying it is gone.
7. **Distinguish route-missing from resource-missing.** `404 {"code":0}` is typically
   "no such route"; a 404 carrying a real error code is "no such resource". Probe a
   known-good control URL through the same client before believing a 404 means "gone".

## The regression test

Replay the production sequence, not just the pure rule:

```rust
#[tokio::test]
async fn a_leave_does_not_delete_a_room_with_people_in_it() {
    // populate: three members join
    // act: one leaves, exactly as the real event does
    assert_eq!(occupants_of(&map, "room").await, Some(2));
    assert_eq!(decision(occupants_of(&map, "room").await, true), Decision::Keep);
    // and the debounced re-check must also refuse
    assert_eq!(decision(occupants_of(&map, "room").await, true), Decision::Keep);
    // only when the last one leaves does it legitimately delete
}
```

A test of the pure rule alone passes against the broken caller — the rule was never
wrong, the input was.

## Reporting it

Name the endpoint or query that failed, the swallow that hid it, and the observable
consequence ("rooms deleted two minutes after creation while occupied"). Timestamped
production log lines showing create-then-delete for the same id are the strongest
evidence and are usually already in the journal.

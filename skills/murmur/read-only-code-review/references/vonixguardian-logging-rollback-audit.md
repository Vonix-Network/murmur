# VonixGuardian logging/rollback audit reference

Reusable notes from the pinned candidate audit. Keep source claims grounded in the current tree; these are probes and failure patterns, not acceptance evidence.

## Pin and state evidence

- Read session/risk pin metadata first.
- Verify the producer's canonical digest rule. For the audited pin, the matching form was SHA-256 over sorted compact JSON with `pin_digest` omitted; raw file hashing did not match by design.
- Record `HEAD`, upstream ref, published tag, tree hash, dirty paths, binary diff hash, and `git diff --check` before and after.

## Effect-state matrix

Track separate counters/states:

| State | Meaning | Unsafe shortcut |
|---|---|---|
| submitted | accepted by producer API | treated as persisted |
| queued | resident in memory | treated as durable |
| dispatched | executor task submitted | treated as world mutation applied |
| applied | mutator confirmed the requested state change | inferred from no thrown exception |
| persisted | DB transaction committed | treated as world state |
| forensic | complete enough for incident reconstruction | reduced JSON side-channel |

For rollback systems, inspect whether DB `rolled_back` flags and batch completion are updated only after confirmed world mutation. Swallowed mutator exceptions, fallback/no-op behavior, or asynchronous executor submission require explicit partial/failure outcomes.

## High-risk source probes

```text
grep/search for:
  openRollbackBatch
  markRolledBack
  closeRollbackBatch
  mainThreadExecutor.execute
  permanentlyDropped
  sink.flush
  append(Action)
  undoStack.pop / undoStack.push
  maxResultRows / pageSize / limit + 1
```

Inspect:

1. rollback planner selection and ordering;
2. explicit action-ID replay;
3. SQL-side rolled-back filtering;
4. pagination and DAO result caps;
5. mutation completion/acknowledgement;
6. partial failure and retry;
7. crash-recovery records;
8. undo pop timing.

A global DAO cap can create a short page that is not end-of-results. If the planner terminates on short pages, require a cap-aware continuation signal or fail closed.

## Queue loss probes

Check full-queue rejection, shutdown/close races, sink retry classification, poison-row bisection, deadline handling, and permanent-drop reporting. `dropped`/`permanentlyDropped` counters plus WARN logs are observability, not recovery. For correctness-sensitive audit, look for a durable spool/dead-letter path or an explicit operator-visible maintenance policy.

## Side-channel forensic probes

For JSON-lines or similar audit files, verify:

- database/file failure coupling and ordering;
- append, flush, rotation, fsync, and close failure behavior;
- action ID and rollback-state serialization;
- sign/state/NBT fidelity fields;
- privacy/redaction at the core boundary, not only loader callers;
- whether file loss is surfaced as a durable incident rather than swallowed.

A reduced side-channel may be valid, but must be documented as non-lossless and must not be treated as independent forensic truth.

## Migration and dialect probes

Inspect schema bootstrap separately from migration runner. Verify old unversioned schemas cannot be stamped as current before required ALTER steps run. For MySQL/MariaDB, account for implicit DDL commits and rerun safety. For PostgreSQL and SQLite, verify transactional/idempotent behavior. SQLite-only migration tests do not prove remote-dialect behavior.

## Loader matrix probes

For eight VonixGuardian cells (1.18.2 Fabric/Forge, 1.19.2 Fabric/Forge, 1.20.1 Fabric/Forge, 1.21.1 Fabric/NeoForge), check:

- entrypoint/bootstrap reachability;
- command registration;
- event callback registration;
- mixin metadata and class names;
- attribution and NBT producer overloads;
- world mutator implementation;
- packaged artifact and shaded/JarInJar dependencies.

Representative compile passes prove syntax/API compatibility only. Require independent matrix builds and runtime event evidence before acceptance.

## Silent non-application: the drop that no counter records

A rollback engine can refuse to apply a matched row in several distinct ways, and
the dangerous one is the refusal that is **not a failure**. Trace all four:

| Refusal | Where | Operator-visible? |
|---|---|---|
| unsupported type at plan time | planner's rollbackable predicate | via `skipped` count |
| unsupported at dispatch | engine type/mode guard | via `skipped` count |
| mutator returned false | mutation result | via `failed`/`repair` counters |
| **positional de-dupe** | planner's coordinate set | **no — the row vanishes** |

**Positional de-dupe is the silent one.** A planner that keeps only the newest
row per `(world,x,y,z)` for state-changing types drops older rows with a bare
`continue`: they are not added to the ordered list **and not added to the skipped
list**, so they appear in no counter, no message, and no log line. `planned` is
`ordered.size()`, so `planned + skipped` is less than the rows the filter
matched, and nothing states the difference.

Probe it by compiling the planner and building the minimal case — one coordinate,
three real events:

```java
// same position, three distinct events
break diamond_ore  @t0
place cobblestone  @t0+2s
place cobblestone  @t0+4s
RollbackPlan p = RollbackPlan.build(events, null, null, null);
// p.size() == 1, p.skippedIds().size() == 0, events.size() == 3
```

Two rows are unreachable and the operator is told nothing. Whether de-dupe is
*correct* depends on the ordering invariant (execution newest-first, one touch per
slot, so the newest inverse wins) — the defect is not the policy, it is that the
policy is silent. A rollback tool whose job is "undo what happened" must never
discard a matched row without saying so; report the dropped count and the reason
even when the resulting world state is right.

**Check the dedupe allow-list for types where older rows are still meaningful.**
A coordinate set is safe for pure block-state writes. Extend it to a type that
pairs or accumulates at one position — container transactions, item flows,
entity changes with a `pair_id` — and the older halves are discarded rather than
inverted. Read which `ActionType`s the predicate returns true for and justify each
one against the pairing model.

## Pairing, ordering, and undo durability

- Prefer newest-first execution with one touch per positional slot; that is what
  makes the newest inverse authoritative.
- Inventory actions are the exception — replay them oldest-to-newest so a
  replacement pair separated by unrelated rows still nets out correctly. Verify
the executor actually reorders rather than assuming it.
- **An in-memory undo stack is not undo.** If undo history lives in a map on the
  engine and the batch tables are persisted separately, then after a restart the
  operator cannot reverse their last rollback while the data to do it still
  exists in the database. Check whether any code path reads the persisted batch
  membership back; if none does, the persistence is write-only and undo is
  session-scoped. Say so plainly rather than implying durable undo.

## Report shape

Return a compact but exhaustive packet with:

- `VERDICT` without claiming deployment acceptance;
- `PIN/STATE` and before/after tree state;
- `FILES-OPENED` grouped by subsystem;
- P0–P3 findings with exact `path:line`, impact, and remediation direction;
- defect-class sweep counts/status;
- verified passes with exact command results;
- missing runtime gates/external blockers;
- exact commands run;
- explicit statement that no files/Git/services/artifacts/remotes were modified.

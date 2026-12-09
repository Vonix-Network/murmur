# Re-entrant event hot-path fixes

Use this reference after the runtime loop has been independently confirmed and before choosing a patch boundary.

## Boundary decision table

| Observed mechanism | Preferred correction | Reject |
|---|---|---|
| A host override calls the same setter or event hook again | Guard or correct the host override at the re-entry point, preserving ordinary setter semantics | Cancelling every event of that type |
| A listener throws and its retry/re-entry causes the cycle | Make the listener's failure path safe and non-throwing, or guard only the exact recursive operation | Swallowing all listener failures without preserving normal behavior |
| The cycle crosses both layers and ownership is uncertain | Map the full call path from bytecode/source and add a control before editing | Guessing a broad event filter |
| The event is a steady-state hot path with no loop | Use a cheap inactive fast path and narrowly scoped state | Per-event allocation, global locks, or unbounded maps |

## Guard-shape checklist

- Key state by the exact operation/entity relation that re-enters; do not suppress unrelated entities or target changes.
- Use the smallest proven lifetime: same invocation, same thread, or same tick. Do not widen it to a global cooldown unless gameplay evidence requires that behavior.
- Make cleanup unconditional with `finally` or the equivalent lifecycle primitive; a thrown callback must not leave the guard permanently active.
- Keep diagnostics bounded and rate-limited. A safeguard that logs on every recursive attempt can recreate the original logger-pressure failure.
- Test the guard under the server's actual threading model. Do not infer tick safety from a single-threaded unit test when callbacks can cross executors.

## Controlled reproduction matrix

Capture separate evidence for each row and bind it to the exact pre- or post-patch artifact:

1. **Baseline loop:** force the known host interaction and record first occurrence, listener/call cycle, repetition count or bounded observation window, and logger/tick impact.
2. **Candidate loop:** repeat the identical interaction; require no recursive event storm, no guard exception, and no logger-pressure stall.
3. **Positive gameplay control:** perform an ordinary minion target acquisition and retarget; require the target to be acquired/retained normally.
4. **Negative scope control:** trigger an unrelated entity or target-change event; require it to remain observable and unaffected.
5. **Failure control:** exercise the guarded callback's exceptional path; require server liveness, bounded diagnostics, and no leaked active-guard state.

A mixin-application line, a clean boot, or a source-level test alone proves none of these behavioral properties. Compile, package, inspect the runtime metadata/refmap when applicable, and force-load the target path on a disposable dedicated server before requesting review.

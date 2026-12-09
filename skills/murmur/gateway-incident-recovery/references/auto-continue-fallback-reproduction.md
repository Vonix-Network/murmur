# Auto-continue generic-fallback reproduction

Use this reference for a Hermes gateway that is configured for continuation but emits the canned unexpected-error/reset response after an interrupted or synthetic-resume turn.

## Observed failure shape

- `agent.gateway_empty_resume_mode: continue` was already present in the active config.
- The live gateway logged an agent traceback in the queued-follow-up path.
- The exception was `NameError: name 'ctx' is not defined`.
- The delivery layer then emitted the fixed-length generic fallback, so the fallback was a symptom of the traceback rather than proof of transcript corruption.

## Reproduction and repair checks

1. Search the application log for the traceback and record the exact source line.
2. Compare the installed runtime module with the reviewed candidate; do not assume the candidate is the loaded code.
3. Trace the queued/synthetic-resume branch into its turn-context owner. A branch using context fields must reference the live context object consistently; an undefined compatibility local can fail only when queued recovery is exercised.
4. Preserve a byte-for-byte backup before replacing the installed module.
5. Run `py_compile` and the focused restart/resume regression suite against the candidate and installed source.
6. Compare SHA-256 values and require installed==candidate before activation.
7. Read back the service unit, PID, start time, and post-start logs after an authorized external refresh. A source hash and passing tests do not prove that the running process loaded it.

## Evidence boundary

Configuration, startup scheduling, a non-empty assistant response, or a generic “back online” acknowledgement is not continuation proof. Require substantive resumed progress plus correct `resume_pending` disposition and fresh user-path evidence. If refresh authority or a complete independent verdict is unavailable, report the candidate as blocked rather than live or accepted.

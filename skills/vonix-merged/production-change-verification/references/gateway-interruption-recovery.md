# Gateway-interruption recovery for delegated builds

Use this when a gateway restart, connection drop, or worker transport interruption occurs during a delegated implementation.

## Recovery contract

1. **Inspect before retrying.** Check the exact worker/session handle, durable output files, process tree, worktree, candidate pin, partial logs, and generated artifacts. A missing or zero-byte result is not completion evidence.
2. **Resume exact lineage first.** Prefer the original worker/session with the original model, workspace, task brief, and candidate pin. Do not start a fresh worker just because the gateway is back.
3. **If lineage is unavailable, use a successor explicitly.** Preserve all partial edits and artifacts, record the provider/session loss, then run a bounded successor using the same scope and brief. Mark it `SUCCESSOR_AFTER_SESSION_LOSS`; it is a new candidate attempt and invalidates prior worker-specific gates.
4. **Never overwrite evidence blindly.** Keep the interrupted output and error durable. Do not overwrite a non-empty candidate or rerun against an uninspected dirty worktree.
5. **Rerun parent gates.** Worker prose, exit status, provider usage-limit messages, and confidence are not candidate evidence. Inspect the exact diff and rerun all required tests/builds/checks after recovery.
6. **Keep effect boundaries.** Recovery does not authorize deployment, restart, publication, billing, credentials, migrations, or other external effects. Those remain separately pinned and owner-authorized.

## Required recovery disposition

Record exactly one:

- `RESUMED_EXACT_SESSION`
- `SUCCESSOR_AFTER_SESSION_LOSS`
- `BLOCKED_NO_RECOVERABLE_ARTIFACT`

## Known successful pattern

For the Tectonic dashboard pricing candidate, the first Grok Build output was zero bytes after a gateway interruption. Inspection found no recoverable session and no active worker. A bounded Grok 4.5 successor was launched with the original task brief and pin, then the parent independently checked the worktree, verified changed paths against the pin, ran typecheck/build/lint/diff gates, and only later staged a separate dashboard preview release. The usage-limit error itself was recorded as provider state, not as a build verdict.

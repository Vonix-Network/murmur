# User-correction and background-job learning

## Trigger

Use this reference when a user corrects agent style, workflow, sequencing, or tool usage, especially after a long delegated/build/review session.

## Durable background-job workflow

The correct pattern for bounded background work is:

1. Before launching, inspect the active process/job list and exact candidate lineage. Do not start a duplicate for the same candidate and role while an older run is live; stop obsolete runs only through scoped process control. If the old run is valid, reuse or wait for its terminal boundary.
2. Start one tracked background job per bounded long-running work item.
3. Set an explicit timeout and `notify_on_complete=true` for jobs that should produce a result.
4. Give the job a durable result/log path and a machine-readable terminal status.
5. Continue independent work without progress polling.
6. Treat a watch-pattern notification as a log observation, not proof of job completion or current process state; delivery can lag behind process cleanup.
7. At a notification, query the original session once with `tool_call(name="process_manage", arguments={"action":"poll","session_id":"<session_id>"})`. If it reports `not_found`, verify only the run-scoped process signature and expected ports from the runtime packet with `pgrep -af '<known process signature>'` and `ss -ltnp | grep -E '<known ports>' || true`. If a listener belongs to an unknown process, stop and report ambiguity; never terminate an unrelated process.
8. Classify from durable logs plus current process/listener evidence: a server `Done (...)` line proves it reached startup readiness at that timestamp, not that it is still live or that the client path works; a client `Connecting to ...` line proves only an attempt, not a successful join. If the session is absent, no matching process remains, and expected ports are closed, call the alert delayed and the runtime cleaned up. If evidence conflicts or is incomplete, report status as unknown rather than guessing.
9. Read the durable result once at the terminal boundary; then independently verify candidate paths/artifacts. Do not infer success from the watch-pattern match alone.
10. Never turn a timeout, reconnect, kill, missing report, or partial worker narrative into acceptance evidence.
11. Retry only after changing a concrete precondition; repeated identical retries waste tokens and stop.

Polling is justified only when the user asks for it, a tool reports a suspected hang/intervention condition, or a bounded post-completion diagnostic is required. If notification is unavailable, use one bounded wait or an honest blocker—not a manual polling loop.

## Library-maintenance rule

Embed this lesson in the governing class skill, not only in memory. Prefer patching the existing delegation/orchestration umbrella; if it is protected, state that and update the curator-managed curation skill as a fallback. Do not create a one-session skill named after the incident.


# Worker economy and token discipline

Use this reference when a task could be handled either directly or through delegation/background execution.

## Default decision

Prefer the smallest direct tool sequence that can complete and verify the work. Mechanical edits, deterministic inspection, one bounded read-only probe, and a single reviewer call should normally run directly/foreground. Do not create a worker merely because a task has multiple shell commands or because a background route is available.

## Dispatch gate

Before launching a worker, answer all four:

1. **Independent reasoning:** Does the lane need a separate model/family judgment that Luna cannot safely provide itself?
2. **Concurrency:** Is there a genuinely independent lane whose overlap materially reduces elapsed time?
3. **Isolation:** Is the work long-running enough that foreground execution would block a necessary owner interaction or another required gate?
4. **Evidence:** Is there a pinned scope, durable artifact/output path, completion contract, and terminal notification?

If none applies, use a direct tool. If only one applies, use one bounded worker—not a fan-out.

## Cost controls

- Reuse a valid candidate-bound review or deterministic result when the candidate and scope are unchanged.
- Do not launch duplicate reviewers, repair workers, or “just in case” probes.
- Do not manually poll healthy background jobs; use `notify_on_complete` and inspect only after completion or an actionable failure.
- Stop stale, redundant, or superseded workers promptly.
- Prefer one consolidated prompt over repeated steering/listing calls.
- For a single Sol review, use a bounded foreground `codex exec -s read-only` with `--output-last-message` when the timeout permits.
- If a worker is required, cap the number of lanes to the minimum justified by the ticket and record why each lane is independent.

## Evidence boundary

Worker completion, exit 0, confidence, and transport success are not acceptance. A worker returns a candidate or advisory report; Hermes reruns deterministic gates and obtains independent verification where risk requires it. Token savings never justify dropping candidate pins, fresh gates, verifier independence, or owner effect authority.

## Anti-patterns

- Delegating mechanical file reads, hashing, formatting, or one-command checks.
- Fan-out for a single implementation/review path.
- Polling because a process is still running without an actionable signal.
- Starting a replacement worker before inspecting the prior worker's output and process state.
- Treating a timeout as proof of failure or silently retrying the same lane.

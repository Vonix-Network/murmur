# Long-running progress read-back

Use when a bot or detached worker reports status for a transfer, hash, scan, backup, build, or transform that may run for minutes or hours.

## Operator visibility

Meaningful status is part of correctness. Phase-change-only messages are insufficient when the owner is waiting on a long-running job. Use a detached notifier with a default cadence of 60 seconds or less and send the first update promptly after notifier restart when an earlier update already exists.

Each update should include the exact phase, concrete progress/total when available, measured rate with explicit units when valid, worker state/identity when useful, the safety boundary and effects not performed, and the next gate or exact blocker. Avoid vague repeated messages such as only “still running.”

## Counter augmentation

Read the managed worker's atomic status first. If that sidecar lacks a useful counter, perform one bounded, read-only probe of the existing worker rather than launching another scan. For file hashes/scans, a scoped `/proc/<pid>/io` read can provide `read_bytes` or `rchar`; pair it with the sample time, exact PID, process state, and wait channel.

Derive a rate only from consecutive samples of the same PID and counter. A progressing counter is operational evidence that the worker is reading; it is not completion, integrity acceptance, or permission to start a downstream mutation. If the PID changes, counters regress, the worker disappears, or the probe is unavailable, report that plainly and do not infer completion.

## Duplicate prevention and delivery

Use one tracked worker per large artifact and serialize full-file hashes, archive listings, extraction, and verification. Progress probes must never create a competing reader. Send from a lock-protected detached notifier with a file-backed message, then read back the exact returned Discord/Slack/Telegram message and compare its ID, destination, and full body. On uncertain delivery, fail closed instead of blindly retrying and creating duplicate updates. Send the terminal state once and stop.

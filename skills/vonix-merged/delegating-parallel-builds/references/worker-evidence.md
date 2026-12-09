# Worker evidence and no-op detection

Worker completion is a candidate signal only. Verify the claimed paths, diff, base/candidate identity, artifact hashes, and exact gate output independently. Reject empty/no-op work unless the ticket explicitly expected no change and the proof matches the pinned state.

A valid independent verifier starts from the pinned candidate, reads an expected check plan before worker conclusions, reruns gates, checks activation/regression paths, and lacks effect authority. Same worker, same execution, same-family self-review, screenshots, or service-active output are not independent acceptance evidence.

Detailed branches: `references/optimized-split/when-a-subagent-says-completed-but-lies.md`, `references/no-op-subagent-detection.md`, `references/worker-side-isolated-verification.md`, and `references/provider-timeout-watchdogs-and-durable-reports.md`.

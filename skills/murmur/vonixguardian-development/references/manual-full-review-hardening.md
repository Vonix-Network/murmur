# Manual Full-Review / Hardening Rules

Use during explicit full-manual VonixGuardian audit passes.

- Avoid delegation/subagents unless the operator explicitly authorizes them.
- Perform deterministic parent-level file-by-file tracing and maintain durable ledgers/checkpoints for long-running audits.
- Treat async/performance auditing as part of correctness review.

Required checks:
- bounded backpressure on queues/executors,
- safe shutdown/drain semantics,
- no server-thread DB/disk blocking,
- no unsafe off-thread world access,
- migration consistency under concurrent producer load.

Executor policy:
- Never use unbounded `Executors.newFixedThreadPool(...)` for production command/query workloads.
- Prefer bounded `ThreadPoolExecutor + ArrayBlockingQueue` plus explicit rejection handling and operator feedback.

Migration policy:
- During storage/backend migrations, block new writes and drain async queues before snapshot copy begins.
- Validate migration consistency with real tests/builds before release.

Release hygiene:
- For major repair waves, update README + CHANGELOG + SemVer together once verification stabilizes.
- Always validate with real Gradle tests and full loader matrix builds before claiming completion.

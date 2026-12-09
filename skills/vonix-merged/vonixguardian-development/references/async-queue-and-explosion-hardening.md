# Async queue + explosion hardening lessons

Use this when changing VonixGuardian hot-path async code: `ExplosionJoinWorker`, `BatchedAsyncWriteQueue`, queue diagnostics, or benchmark tests.

## Explosion async handoff

- Loader cells may pass reusable `ThreadLocal` scratch arrays into `ExplosionJoinWorker.submit(...)`.
- The worker must copy the valid `[0,count)` ranges of `xs`, `ys`, `zs`, and `blockIds` **before** `worker.execute(...)`; capturing array references is an async aliasing bug.
- Do not silently clamp mismatched scratch lengths into partial audit rows. Treat `count > min(array lengths)` or null arrays as a producer invariant violation: WARN and drop the entire explosion (or add an explicit partial-loss metric if a future design intentionally permits partial rows).
- Catch `RejectedExecutionException` at the async boundary; loader event handlers should not crash because the worker was closed/rejecting.
- Regression tests should use a manual/delayed executor: call `submit`, mutate caller arrays, then run the queued task and assert the emitted row uses the original snapshot.

## Queue poison-row isolation

If adding bisection to `BatchedAsyncWriteQueue` to save good rows from a poison row:

- Keep the normal whole-batch retry/backoff path first.
- Only bisect likely row-specific failures (`IllegalArgumentException`, `SQLDataException`, `DataTruncation`, `SQLIntegrityConstraintViolationException`, or a future explicit row-poison exception). Do **not** bisect global/transient outages; otherwise one default-size batch can explode into thousands of retries and minutes of writer blockage.
- Child probes after the root retry path should be cheap single probes, not full `MAX_SINK_RETRIES` + backoff at every subtree.
- Carry an absolute deadline through shutdown/drain paths. If `drainAndFlush(timeoutMs)` times out while the worker is still inside the sink, do not start a second concurrent caller-side sink flush; count/report the abandoned queued tail once.
- Surface permanent sink drops separately from queue-overflow drops. `/vg status` should show both `dropped` and `sinkDrops`/`permanentlyDropped` so operators do not see `dropped 0` while sink failures discarded rows.

## Tests to require

- Mixed good + one poison action: good rows flush, only poison is permanently dropped.
- All-poison actions: permanently dropped count equals action count.
- Global outage / always-failing sink: does not bisect; attempts are bounded to the root retry policy.
- Shutdown timeout with worker blocked in sink: `drainAndFlush` returns within budget and does not perform concurrent caller-side sink writes.
- `/vg status` renders permanent sink drops.

## Benchmark discipline

When correctness adds snapshot copies, update microbenchmarks to compare against a correctness-equivalent old path (e.g. inline chunked join, not an outdated single-row/truncating path). Keep perf targets high but realistic enough not to be CI-flaky after the correctness fix.

# VonixGuardian Ultracode adversarial review patterns (2026-07-04)

Session context: adversarial severity-bucket review of integrated Ultracode changes over `/root/DEV/VonixGuardian`, producing `.workflow/ultracode/.../results/05-adversarial.md`. The reviewed packet touched `ExplosionJoinWorker`, `BatchedAsyncWriteQueue`, `GuardianAPIVersionSyncTest`, `settings.gradle`, and `docs/ARCHITECTURE.md`.

Use this reference when reviewing future VonixGuardian performance/queue/explosion packets, especially when the change appears to fix one incident class but may amplify another.

## Queue poison-isolation review recipe

When a batched writer introduces bisection/poison-row isolation:

1. **Model global outage, not just deterministic poison rows.** A test sink that rejects only one row proves bisection works; it does not prove production safety when the database/log sink is globally down or transiently unavailable.
2. **Count the retry tree.** If each subtree repeats the full retry+backoff loop, a batch of `N` all-failing actions walks `2N-1` node-batches. With `MAX_SINK_RETRIES=3` and two sleeps per failed node, default `N=1000` means 5,997 flush attempts and 3,998 sleeps (~999.5s at 250ms), before sink call cost.
3. **Carry shutdown deadlines through recursive helpers.** A bounded `worker.join(timeout)` is not enough if the caller force-drains leftovers and calls the same recursive flush path with no deadline.
4. **Avoid dual sink ownership during shutdown.** If the worker remains alive inside recursive isolation and `drainAndFlush` also starts caller-side flushing, the sink may see concurrent writes despite the queue design assuming a single writer.
5. **Distinguish permanent drops from queue overflow drops.** If isolated poison increments `permanentlyDropped()` while `dropped()` remains zero, `/vg status` must render permanent sink losses or operators will see false health.

Concrete sweep queries:

```text
flushWithRetry\(|isolateAndFlushFailedBatch|MAX_SINK_RETRIES|RETRY_BACKOFF_MS
permanentlyDropped\(|dropped\(\)|GuardianStatus|Writer queue
drainAndFlush\(|worker\.join\(|close\(\)
```

Report shape:

- HIGH when global/transient outage can stall the single writer for unbounded or near-unbounded time.
- HIGH when shutdown timeout is not end-to-end and can block far beyond its advertised deadline.
- MEDIUM when tests only cover deterministic poison rows and omit global-outage/shutdown budget assertions.
- MEDIUM when permanent sink drops are hidden from operator status.

Recommended fix language:

- Classify transient/global failures (`SQLTransientException`, connection/health failures, DAO unavailable) and skip bisection for those.
- Add absolute deadlines/max-subtree budgets and cheap child probes; do not run the full retry/backoff loop at every subtree.
- Ensure `drainAndFlush` has one sink owner and carries the remaining deadline through all flush helpers.
- Add always-failing multi-action sink tests with bounded attempts/wall time and status rendering assertions.

## Explosion async-boundary review recipe

When `ExplosionJoinWorker` or loader scratch buffers change:

1. **Verify the async boundary copies caller-owned scratch arrays.** Loader cells reuse `ThreadLocal<ExplosionScratch>` arrays immediately after `submit()` returns; the worker must not retain `xs/ys/zs/ids` references.
2. **Do not accept silent partial explosion rows.** Clamping `count` to the shortest array prevents crashes, but if `count > min(lengths)` or any array is null, that is a producer invariant violation. Silent prefix logging can corrupt audit/rollback fidelity.
3. **Sweep every loader call site.** All Fabric, Forge, and NeoForge cells should grow scratch to `affected.size()` and pass the actual populated `idx`.

Concrete sweep queries:

```text
explosionJoinWorker\(\)\.submit|ExplosionScratch|ThreadLocal<ExplosionScratch>|scratch\.grow\(|scratch\.xs
validCount\(|Arrays\.copyOf\(|worker\.execute\(\(\) -> joinAndSubmit
```

Report shape:

- Verified-clean if arrays are copied before `worker.execute` and current loader sites pass correctly grown arrays + `idx`.
- MEDIUM if mismatch handling silently truncates or no-ops without WARN/metric.
- LOW if post-close executor rejection can still throw from core but all current loader callers catch `Throwable`.

## Gradle/version/doc sanity checks for this packet class

For small metadata tasks mixed into code packets:

- Run targeted tests for the new test class plus touched core tests.
- Verify `./gradlew -q printVersion` does not configure all loader cells when settings special-case metadata-only tasks.
- Verify explicit `-PbuildProfile` still wins (e.g. `mc1211` still includes expected modules).
- For Forge coverage docs, sweep actual mixin configs and loader wiring before accepting coverage claims; dormant Forge mixin source without `vg.mixins.json`/mods.toml wiring is not coverage.

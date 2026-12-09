# VG Post-Wave Perf/Async Audit Pattern

**When to use.** After a merged wave (typically a `feature/vX.Y.Z-w<N>-*` branch has been merged to `main`), WeedMeister asks for a "fresh audit against merged HEAD, skip anything already fixed in this wave". This reference codifies what a good audit looks like, what to inspect, and how to structure the report so the next wave (`vX.Y.(Z+1)`) can be planned directly from it.

Sibling references cover the WAVES themselves (`vg-1.3.0-w2-*`, `-w3-*`, `-w4-*`, `-w5-*`). This one covers what to do BETWEEN waves.

## Deliverable shape

The user wants a report in this exact structure. Do not restructure it or split it into multiple messages:

1. **Executive summary** — 1 paragraph. What survived from prior audits vs what got fixed. Whether any new regressions were introduced by the merged wave itself. No fluff.
2. **P0** — real bugs / correctness regressions. Almost always empty on a merged wave. Say "None" explicitly, do not omit the section.
3. **P1** — perf-critical or shape-of-scan issues that a public server will hit within a week. Each with file+line, "Today" (what the code does), "Fix" (the specific patch shape), "Effort" (S/M/L).
4. **P2** — quality-of-implementation issues (shutdown ordering, race windows during reload, unfair semaphores that should be fair, cache growth that only bites at scale).
5. **P3** — polish. Small allocations left behind, missing shutdown, small round-trip savings, missing config knobs.
6. **Regressions introduced by the wave** — explicit callout. Even if the shape is "not a correctness regression, but a scan-shape regression", say so. This is what the user is really asking about.
7. **Suggested v1.3.(Z+1) wave layout** — parallelizable lanes with file lists per lane, mapped to which findings each lane delivers. This is the direct input to the NEXT `delegating-parallel-builds` dispatch.

Do NOT include: a "methodology" section, a "how I audited this" section, an epilogue, a TL;DR at the top AND a summary at the bottom. One executive summary, then findings, then the wave layout. The user is a professional operator; they want the report, not a report about the report.

## Grading rubric

- **P0** — Data loss, crash, silent corruption, tick-thread stall > 1 s at prod scale, deadlock. If in doubt whether something is P0 or P1, ask "does a real Berk/SB4-scale operator hit this today?" — if yes and it's user-visible, P0.
- **P1** — Backend tuning gap that costs measurable throughput (HikariCP prep-stmt cache), O(n) work on tick that fires per event at cap, DAO scan un-bounded by a spatial predicate. Public server hits within a week.
- **P2** — Race window during admin operation, shutdown-order hazard on daemon executors, hot-path scan that's O(n) but only fires when at cap, missing config knob operators will need.
- **P3** — One-off allocation on off-thread code (not defeating a wave's cut, just inconsistent), fair→unfair semaphore, one extra JDBC round-trip per page boundary, `LOG.warn` that should be gated, static executor never shut down (daemon so no JVM impact).

Be conservative on P0/P1. It is easy to over-grade something as P1 because it looks scary in the source; check whether it fires on the tick thread, whether at cap, whether at prod scale.

## What to inspect (order of priority)

Load these in ONE parallel batch on session start, not sequentially:

1. **Anything the wave touched.** From merged commit message, extract file paths; those are highest priority.
2. **`core/…/Guardian.java`** — hook wiring, boot sequence, shutdown sequence, `submit(...)` fan-out, reload atomicity.
3. **`core/…/queue/BatchedAsyncWriteQueue.java`** — the producer→consumer boundary, per-type histograms, sliding-window rate meter.
4. **`core/…/queue/EntityBlockChangeCoalescer.java`** — producer-side dedup at cap.
5. **`core/…/attribution/DamageHistory.java`** — server-thread scan at cap.
6. **`core/…/storage/StorageFactory.java` + `jdbc/{MysqlDao,PostgresDao,SqliteDao,AbstractJdbcDao}.java`** — HikariCP config, semaphore fairness, prep-stmt cache flags, `resolveUserOn`/`resolveWorldOn` write amplification.
7. **`core/…/rollback/RollbackEngine.java`** — paged scan bounds, `hasMoreRows` round-trips, supplemental-scan spatial predicates.
8. **`core/…/config/PerWorldConfigStore.java`** — reload cost, mtime cache misses.
9. **`core/…/logfile/JsonLinesLogFile.java`** — fsync cadence, single-writer lock discipline.
10. **The lead loader cell for the target MC version** (e.g. `mc-1.21.1/neoforge/.../NeoForgeEvents.java`, `NeoForgeMixinBridge.java`) — static `ExecutorService` leaks, container-snapshot amortization.

Then grep for specific structural risks in parallel:

- `computeIfAbsent` in production hot paths (should be pre-populated).
- `Executors.newSingleThreadExecutor|newCachedThreadPool|newFixedThreadPool|newScheduledThreadPool` (each needs a paired shutdown+await).
- `setPrepStmt|cachePrepStmts|prepStmtCacheSize|useServerPrepStmts` on the JDBC pool (missing = P1 on MySQL).
- `new Semaphore(...,true)` fair semaphores on read paths.
- **`new GuardianConfig(` arities across `core/`** — if `Guardian.reloadConfig`'s `merged` builder calls a backward-compat overload with fewer args than the current record has components, the widened section silently reverts to `.defaults()` on every `/vg reload`. Grade **P0** (correctness regression, silent) — every widened config knob is behaviourally reset on reload. Confirmed regression class in v1.3.1 (X1 `storage.persistNbt` reverts, X8 `rollback.explosionSupplementalReach` reverts). See `references/vg-config-widening-reload-and-boot-plumbing.md`.
- **`new <Engine>(dao, mutator, exec)` arities in `Guardian.boot`** — if a wave added a k+1-arg engine constructor that reads a new config knob but boot still calls the k-arg form, the field is dead wire even at fresh boot. Grade **P1** (config knob has no effect). X8's `explosionSupplementalReach` hit this. Same reference above.
- **Engines that snapshot `GuardianConfig` at boot** (e.g. `AutoPurgeScheduler`) — even if `reloadConfig` correctly rebuilds `merged.<section>()`, the daemon reads its own immutable snapshot and ignores the reload. Grade P2 unless the section semantics are safety-critical. Fix pattern: setter, or `volatile <Engine>` swap on reload.

## Regression-vs-newshape framing

The user cares about the distinction:

- **Correctness regression** — pre-wave behavior was correct, post-wave is wrong. Rare; if you find one it's P0.
- **Shape regression** — pre-wave was bounded, post-wave adds a code path that removes the bound (e.g. supplemental scan drops the spatial predicate). Correct in intent, unbounded in practice. Report explicitly.
- **Ordering regression** — pre-wave shutdown/reload ordering was moot (no daemon executor to drain); post-wave introduces one but the shutdown sequence hasn't been updated. Report explicitly.

Both shape and ordering regressions are worth naming EVEN IF they're only P2, because they were introduced by the wave you're auditing.

## Wave-layout output shape

The suggested next wave should be parallelizable and every lane must:

- Name a small file group (2–5 files, not 20).
- Say which findings the lane closes (`P1-1`, `P2-4`, etc. cross-referenced).
- Flag any shared-file coupling with a different lane (usually `Guardian.java` or `GuardianConfig.java`) with an explicit merge-order note.
- Recommend which lanes ship in v1.3.(Z+1) vs which can wait for v1.3.(Z+2) if the priority is low.

Example (from the v1.3.0 post-merge audit):

```
- Lane A — DAO tuning (parallel). Files: MysqlDao, PostgresDao, GuardianConfig,
    ConfigLoader, StorageFactory. Delivers P1-1, P2-4, P3-3, P3-8.
- Lane B — Attribution + coalescer eviction. Files: DamageHistory,
    EntityBlockChangeCoalescer. Delivers P1-2, P2-3.
- Lane C — Rollback W5 supplemental bounding. Files: RollbackEngine,
    GuardianConfig (shared with Lane A → merge Lane A first). Delivers P1-3, P3-6.
- Lane D — Shutdown ordering + reload atomicity + polish. Files: Guardian,
    ExplosionJoinWorker, NeoForgeEvents, JsonLinesLogFile, PerWorldConfigStore,
    EventGate. Delivers P2-1, P2-2, P2-5, P3-1, P3-2, P3-4, P3-5, P3-7.

Recommended cut: A + B + D in v1.3.1; hold C for v1.3.2 unless a Berk-scale
operator reports timeouts.
```

Lane D typically absorbs the "polish" items because they're in `Guardian.java` anyway.

## Concrete v1.3.0 findings (as a worked example)

The post-W3-merge audit against 99bb9e9 produced these classes of finding, useful as a checklist for future audits:

- **HikariCP prep-stmt cache flags missing** on `MysqlDao.java:25-32`, `PostgresDao.java:25-32`. `hc.addDataSourceProperty("cachePrepStmts","true")` + `prepStmtCacheSize=250` + `prepStmtCacheSqlLimit=2048` + `useServerPrepStmts=true` for MySQL; `prepareThreshold=3` for Postgres. This gap exists in every VG release to date and should be closed in v1.3.1.
- **`DamageHistory.evictOldest` scans full map on tick** at cap (`DamageHistory.java:113-128`). Amortize like `cleanupContainerSnapshots` (evict once every N inserts at cap).
- **W5 supplemental scan drops spatial predicate** (`RollbackEngine.supplementExplosions` at 321-403, `withExplosionOnlyNoSpatial` at 423-442). Widen instead of drop: `x_center BETWEEN cx - r - MAX_TNT_REACH AND cx + r + MAX_TNT_REACH`, config knob default 16.
- **W3 introduced shutdown-order regression** (`Guardian.shutdown` at 1021-1043). `explosionJoinWorker.close()` must run BEFORE `queue.drainAndFlush(...)` AND must `awaitTermination(5s)` — otherwise late tasks land in a closed queue/DAO.
- **`reloadConfig` on the server thread** (`Guardian.java:421`). Route through the loader's off-thread WORKER and land the final `this.gate = ...` swap via `server.execute(...)`.
- **Hook chain briefly empty during reload** (`Guardian.java:487`). Build the fresh `EventGate` locally, register hooks on the local reference, publish with a single volatile write.
- **`Guardian.submitExplosion` still allocates a fresh `ActionBuilder`** on the off-thread `ExplosionJoinWorker` (`Guardian.java:705`). Not defeating W2 (server thread is still cheap) but inconsistent — use `seed(...)`.

## Pitfalls specific to this class of task

- **Don't re-flag W-wave-owned wins as findings.** W2 pre-populated the per-type `ConcurrentHashMap` and gave the hot path a plain `map.get()`. W3 amortized `cleanupContainerSnapshots`. W4 kill-switched mixin events. If the merged wave already fixes a class of issue, do not re-report it as if it's still open. The user's instruction is "skip anything already fixed in this wave" — trust the code.
- **Don't invent findings from grep hits.** `computeIfAbsent` in `UndoStack.push` is called on `/vg undo`, not on the tick. `computeIfAbsent` fallback in `BatchedAsyncWriteQueue.submit` is a defensive branch for synthetic types, not the hot path. Reading the call site is mandatory before flagging.
- **Config-knob findings are P2, not P1**, unless the missing knob prevents an operator from mitigating a real prod issue. HikariCP prep-stmt cache is P1 because operators cannot patch it themselves via `jdbcUrl` for the properties Hikari controls — but MySQL DSN query params like `useServerPrepStmts` CAN be set via URL, so the P1 grade is specifically for the prop-based knobs.
- **`Semaphore` fairness on lookup path is P3, not P1.** Fair FIFO adds latency only under contention; single-operator `/vg lookup` doesn't contend.
- **Do not recommend `LOG.warn` additions.** WeedMeister prefers `/vg status` as the observability surface. Findings that suggest telemetry go under "expose in `/vg status`", not "log a WARN".

## Session-start recipe

For an audit session, first turn should be one parallel batch:

```
- terminal(git log --oneline -1)
- search_files(target='files', pattern='*.java', path=core/src/main/java)
- read_file(...)  the merged wave's owner files (from commit message)
```

Second turn should be one parallel batch of the priority files above. Third turn covers specific structural greps in parallel. By turn 4 you should be writing the report, not still reading source.

Do not do a session-long depth-first read of every core file. This is a targeted audit, not a codebase tour.

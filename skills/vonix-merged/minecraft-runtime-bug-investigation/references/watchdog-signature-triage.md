# Watchdog signature triage

Use this reference when several Minecraft watchdog reports occur close together or across related servers. The shared `ServerHangWatchdog` label is only a timeout symptom; classify each report from its exact owner stack and runtime state.

## 1. Freeze the incident set

For every server and report, record:

- panel/server identity, Minecraft version, loader/build, Java version, and target world;
- exact report path, byte count, SHA-256, timestamp, and whether the read is complete or truncated;
- exact loaded mod filenames/versions and relevant config values;
- preceding log window, or an explicit evidence gap when archived/compressed logs cannot be decoded through the approved read-only route.

Never use a later restart, a stale inventory, a published artifact, or a panel `running` state as evidence for the crashed process.

## 2. Read the report in causal order

Extract, in this order:

1. watchdog duration and report description;
2. top-level exception/stack;
3. the complete `Server thread` or main-thread stack;
4. all `RUNNABLE`, `BLOCKED`, and `WAITING` threads that share classes, locks, files, registries, chunk systems, or network handlers with the owner stack;
5. lock owners, not only blocked waiters;
6. level statistics: players, entities, loaded chunks, block entities, block ticks, and dimensions;
7. mod/mixin attribution from the exact loaded report.

For a large remote report, preserve its returned hash and completeness flag. If the first transport output is truncated, use the durable spillover/complete result or targeted stack/section reads; never infer omitted frames from a different report or from a copied/stale inventory.

## 3. Signature classification

### Main thread in entity/chunk tracking

A `RUNNABLE` server thread in `ChunkMap$TrackedEntity`, `ChunkMap`, or `ServerChunkCache` is a main-thread starvation/overwork signature until proven otherwise. Correlate entity and loaded-chunk counts, player count, tracking radius, and active chunk/threading mixins. Do not call it a deadlock merely because Netty or worker threads are waiting elsewhere.

If a threaded chunk mod is outside its documented loader floor, treat the version cell as the first remediation candidate, not as proof that one particular mixin caused the stall. The narrow A/B is exact pack with the threaded mod disabled/removed versus the exact pack unchanged; only then test a supported loader upgrade.

### Main thread in statistics persistence

A stack through `File.exists`, `FileUtils.writeStringToFile`, `ServerStatsCounter.save`, and `PlayerList` is a synchronous filesystem stall during player save/disconnect handling. It is not an entity-tracking or world-generation cause. First inspect storage latency/contention and overlap with world-save activity. An asynchronous/debounced stats-save implementation is a separate code candidate requiring race/loss regression tests; do not improvise it as an operational config change.

### Watchdog report with no live server thread

Before classifying a no-owner-stack report, run the **negative-evidence test**: enumerate the full thread inventory and confirm that no thread is `BLOCKED` on a monitor, and that no waiting thread holds a lock or is queued on the code path named in the header. Count broad `RUNNABLE (in native)` pooled threads (`Netty Epoll Server IO #N` parked in `epollWait`), pool workers parked on a fork-join pool, and idle schedulers. A missing server-thread stack plus an otherwise entirely idle JVM is a shutdown artifact. A missing server-thread stack plus a second thread genuinely `BLOCKED` or spinning is a real hang whose owner stack was truncated — keep hunting. Do not classify on the absence of the owner stack alone; the absence is only decisive when everything else is idle. A `Thread Dump` section can be enormous (tens of thousands of lines); grep the thread-name inventory and the `RUNNABLE`/`BLOCKED` states rather than reading it linearly.

If a watchdog report has no `Server thread`/`main` entry but includes `DestroyJavaVM` or an otherwise exited JVM state, first correlate it with the immediately preceding crash report by exact filename timestamp, report timestamp, and causal stack. A companion report one interval *before* the watchdog is the strong signal: the watchdog fires on its own threshold against a thread that has already exited. On Forge/Minecraft implementations where the watchdog loops while a running flag remains true and only replaces its own error stack when the server-thread ID is found in `dumpAllThreads`, the combination of `Server Running: true`, no `Server thread`, `DestroyJavaVM`, and a preceding main-thread exception is a strong follow-on stale-watchdog-after-thread-exit signature. Confirm the implementation with local bytecode/source (watchdog running check, last-tick timestamp, thread-ID match) rather than assuming it from the header. Classify it as an evidence-backed inference unless same-process lifecycle logs prove continuity; it is not an independent deadlock and should not create a second fix target. Keep the original exception as the remediation target, and preserve the missing-owner stack as an attribution gap when the preceding report does not match.

### Watchdog stack is the logger rendering a throwable

A watchdog report whose top frames are `ThrowableProxyRenderer` / `PlainTextRenderer` / `ExtendedThrowablePatternConverter` / `StringBuilder.append` / `QueueLogAppender.append` is not a mod hang. The watchdog threshold was crossed while log4j formatted a throwable, and the cost scales with the throwable's size — a multi-megabyte crash report (an enormous chained exception or a thread dump embedded in a cause) can take long enough to trip the 60s line by itself. Correlate the companion report's byte size: the bigger the report, the stronger this signature. Classify it as a JVM/logging stall and explicitly do not create a fix target for it; the real defect is whatever produced the oversized throwable. Reducing log format verbosity in the structured-log pattern is an operational mitigation at most, not the repair.

### Lock owner is not the server thread

A blocked Netty thread identifies a secondary contention path unless the server thread is waiting on the same monitor. Always report the owning thread and its stack. For example, `NetworkRegistry.findTarget` waiters on a synchronized map owned by a Netty thread in `ForgeRegistry.makeSnapshot` are a network/registry contention signature; they do not by themselves explain a server thread that is `RUNNABLE` in chunk/entity tracking.

### Main thread parked in `getChunkBlocking` behind a fill/worldedit trigger

A `Server thread` that is `TIMED_WAITING`/parked in `BlockableEventLoop.parkNanos` → `ServerChunkCache.getChunkBlocking` while a worldgen worker is `RUNNABLE` is a synchronous chunk-generation stall, not a lock deadlock. When a `FillCommand`/`BlockInput` (or a build/undo command that expands to per-block `getBlockState`) is in the server-thread stack, the fill is the *trigger*: each block in a volume spanning ungenerated terrain forces a blocking chunk load, and the accumulated single tick crosses the 60s watchdog line. Do not call the fill command "the cause" and do not call it "schematic import" unless a Litematica/WorldEdit/schematic jar is actually installed and in the stack. Search the mod list for a schematic mod before attributing the stall.

Attribution for this signature comes from the **active worker**, not the header. Find the single `RUNNABLE` `Worker-Main-N` thread and read its worldgen frames: if it is inside a structure `Beardifier`/density hook owned by a specific mod (for example YUNG's API), that mod is what made the generated chunk slow enough to trip the watchdog. Treat `Suspected Mods` in the crash header as a red herring when it only lists mixins that appear in *parked* frames (Radium, ModernFix, etc.) — those mixins are named because they touch the waiting code path, not because they caused the hang. Memory exhaustion is not this signature: if the heap line shows large free headroom, rule out OOM entirely.

Before proposing a companion/patches mod, validate whether the fix is a code change at all. The honest first candidates for a fill-forced worldgen stall are: bump the outdated structure/worldgen API to a newer build of the same 1.18.x line, disable/limit the heavy structure generation or the offending density hook, or an operational fix (cap the fill, scope fills to already-generated chunks, pregen the area). A companion that patches an old worldgen API is a workaround unless it directly removes or bounds the slow hook; state that boundary rather than presenting it as the root fix.

## 4. Fix and acceptance boundary

- Fix the deepest confirmed mechanism, not the generic watchdog timeout.
- Keep independent signatures independent: entity/chunk starvation, registry/network contention, synchronous stats I/O, and an earlier entity NPE may coexist in one pack.
- Prefer the smallest reversible candidate: disable the unsupported threaded component, repair storage contention, or fix the original exception. Do not increase the watchdog timeout as a fix.
- Build/review only a source-controlled artifact when code is actually required. Config removal, loader changes, restarts, uploads, and production activation remain separate owner-authorized effects.
- Validate in a disposable exact-pack runtime with a fresh world or approved copy, exact candidate hashes, boot readiness, representative workload, bounded soak, clean shutdown, and a scoped fatal/linkage/watchdog scan. A build, startup `Done`, or absence of a second crash report is not acceptance.

## 5. Owner-facing report

Lead with the result, then list each incident separately:

```text
CAUSE=<exact mechanism>
FIX=<smallest candidate or operational correction>
STATUS=CONFIRMED_MECHANISM|CANDIDATE_ONLY|BLOCKED
EVIDENCE=<report path/hash and key stack>
EFFECTS=NOT_PERFORMED|EXACTLY_RECORDED
```

Say explicitly when preceding compressed logs, a disposable A/B, or a post-change soak remains unavailable. Do not claim a published artifact, open PR, or source patch is deployed, merged, or live.

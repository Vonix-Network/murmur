# Narrow companion deadlock hardening

Use this reference when auditing or extending a small Minecraft/Forge/NeoForge companion whose purpose is to prevent a confirmed cross-thread deadlock, server hang, or watchdog-triggering failure.

## Decision boundary

A watchdog timeout is a symptom. First prove the owner mechanism from the exact report and exact loaded artifact:

- usable `Server thread`/main/worker stack;
- blocking or world/chunk/entity operation;
- lock owner and related thread state;
- exact mod/mixin attribution;
- timestamps and preceding exception/log window.

Do not treat an idle core, a `ServerHangWatchdog` header, a panel `running` state, a build result, or a worker self-report as proof of a deadlock.

## Candidate workflow

1. Pin the exact loaded JAR, source commit, Minecraft/loader/Java cell, Mixin config/package, and existing guards.
2. Inspect the exact loaded bytecode when source and runtime artifact may differ. Search all callers of the confirmed unsafe helper and nearby helpers with the same world/chunk/entity access pattern.
3. Preserve the smallest proven guard. For a method that may run during world generation or another worker path, keep unsafe live world access off the worker; do not turn normal entity simulation asynchronous.
4. Prefer exact thread identity over executor-name matching. The robust shape is conceptually:

   ```java
   Thread serverThread = minecraftServer.getRunningThread();
   if (serverThread != null && Thread.currentThread() != serverThread) {
       return safeFallback;
   }
   ```

   Adapt the accessor and safe fallback to the mapped version. Do not use `Thread.currentThread().getName().startsWith("Worker-Main")` as the authority: names are implementation details and may include suffixes, renames, or unrelated executors.
5. If a structurally identical sibling helper is guarded without an independent reproduction, label it preventative hardening. Do not claim a second production deadlock.
6. Keep the patch constant-time, allocation-free, and behavior-preserving on the server thread. Avoid global event interception, new locks, scans, queues, executors, retries, or watchdog-timeout changes.

## Watchdog follow-on classification

A report lacking a usable server-thread stack can be an attribution gap. When it also shows `DestroyJavaVM` or an exited JVM and follows a concrete main-thread exception, verify the exact watchdog implementation: running-flag loop, last-tick check, and server-thread-ID lookup/copy. If those match, classify the watchdog as an evidence-backed stale-watchdog-after-thread-exit inference unless same-process lifecycle logs prove otherwise. Keep the original exception as the remediation target; do not create a second patch for the stale timeout.

Reports that are `RUNNABLE` in chunk/entity tracking, blocked on a non-server lock owner, or stalled in synchronous filesystem persistence remain separate mechanism families. Do not merge them because they share a timeout label or nearby timestamps.

## Required gates

- source and exact-artifact identity recorded;
- clean build and deterministic checks passed;
- packaged JAR inspected for expected classes, mixin resources, metadata, and version;
- dedicated-server packaged runtime exercised for each relevant dependency/loader variant;
- exact target injection/application verified and absent optional targets fail safely;
- main-thread and off-thread guard cases tested, including null/uninitialized identity behavior;
- ordinary AI, rideable, spawn, and player-triggered paths checked for regressions;
- one independent read-only review of the pinned candidate;
- concurrent deadlock reproduction and matched MSPT/GC profiling reported separately as `run` or `not run`.

Do not call the candidate performance-proven from compilation, startup `Done`, lack of a new crash report, or source inspection. Do not call it deployed from JAR presence or a loaded source tree. Publication, upload, installation, restart, and live effect require separate owner authority.

## Owner-facing report

```text
STATUS=CANDIDATE_COMPLETE|BLOCKED|NEEDS_ESCALATION|FAILED
CAUSE=<confirmed mechanism or attribution gap>
FIX=<smallest guard or explicit no-fix recommendation>
PREVENTATIVE=<none or sibling path, clearly labeled>
EVIDENCE=<exact report/artifact/runtime paths and commands>
UNVERIFIED=<concurrent reproduction, profiling, or other missing gate>
EFFECTS=NOT_PERFORMED|EXACTLY_RECORDED
```

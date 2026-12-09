# v1.3.3 Z4 — Reload swap order + AutoPurgeScheduler finally guard

Base commit: `7e2d4b1`. Branch: `feature/v1.3.3-z4-reload-race`. Commit: `df9d512`.

Two P2 close-outs from the round-3 audit (G-Y3-1, G-Y3-2) that share a
common shape: "two field writes must be ordered from a concurrent reader's
perspective, and the ordering is testable without brittle source-shape
assertions."

## G-Y3-1 — Guardian.reloadConfig swap order

**Bug shape.** `Guardian.reloadConfig` had `this.config = merged` at line 587
and `this.gate = localGate` at line 703. Between them, a submitter racing
reload could observe (newConfig, oldGate) — the new `persistNbt` / language /
rollback flags were live while the old hook chain (blacklist / per-world /
PreLogEvent) was still in effect. Both fields are `volatile`, so each write
is individually correctly published; the ordering-across-two-writes was the
problem.

**Fix.** Move `this.config = merged` to AFTER `this.gate = localGate` (put
it next to `this.blacklistHook = newBlacklistHook`). Rationale — the hot
path (`submit`) reads `gate`; auxiliary fields (`persistNbt`, `language`,
`rollback.explosionSupplementalReach`) are cool. Publishing gate first
means observers see (newGate, oldConfig) mid-swap, which is benign because
hooks are terminal (do not read `config()`). The forbidden pair is
(oldGate, newConfig).

**Detection test — reusable pattern.** The naive approach (assert source
line order) is brittle. The naive stress test (assert "no violations under
contention") needs a way to identify "old" vs "new" without an external
epoch stamp (racing with the reload itself). The pattern that works:

```
1. Observer thread samples pairs (gate, config) as fast as it can and
   appends to two ArrayLists. Sample CONFIG FIRST so that any inverted
   publication regression produces clearly-inverted pairs.
2. Reloader thread runs `reloadConfig` in a tight loop, cycling
   theme + language + rollback.reach so every reload produces distinct
   config objects (record identity is enough — no need to hash).
3. AFTER the run, walk observations and assign observer-local monotonic
   epochs to each first-seen gate reference (gEpoch++) and each first-seen
   config reference (cEpoch++), in the order they appear in the log.
4. Invariant: for every observed pair, gateSeenEpoch >= configSeenEpoch.
   A new config reference appearing before the matching new gate reference
   fails this. Pre-Z4 (config-first) fails; post-Z4 (gate-first) passes.
```

Key design decisions:

- **Observer-local epochs beat external epoch-stamping.** Stamping "after
  the reload returned" races with the observer's own sampling loop; you'd
  have to skip mid-swap samples (contaminating the test). Assigning epochs
  after the run, in observation order, sidesteps that entirely.
- **Cycle a scalar config field** (`rollback.reach` incrementing) to force
  every `new GuardianConfig(...)` to be a fresh identity even when
  theme/language repeat.
- **Language string must be from `Messages.SUPPORTED_LANGUAGES`** —
  `en`/`fr` etc, NOT `fr_fr`. Validation runs on `reloadConfig`; a bad
  language string produces a reload error but the test still nominally
  "passes" because the observer thread doesn't crash. Always check
  `Guardian.ReloadResult.errors()` on a paired single-threaded coherence
  test to catch this.

Live example — `core/src/test/java/network/vonix/guardian/core/ReloadSwapOrderTest.java`.

Applies BEYOND this fix. Every future concurrent field-swap in the reload
path (X6's atomic gate publication, Y3's per-world store swap, an X8-style
supplemental engine field) is testable with the same shape: pick two
volatile fields, assert the publish order is observable-consistent.

## G-Y3-2 — AutoPurgeScheduler.runScheduled finally race

**Bug shape.** `runScheduled` did:

```java
try { runNow(); }
finally {
    if (exec != null && !exec.isShutdown()) {
        ZonedDateTime next = nextRunOf(runTime, zone, now);
        scheduleAt(next);        // OUTSIDE any monitor
    }
}
```

`applyConfig(...)` is `synchronized(this)`; `start()` and `shutdown()` are
too; `scheduleAt` isn't. The race window: `applyConfig` fires between
runNow-return and the finally's scheduleAt. `applyConfig` cancels
`nextTask` (no-op on the completed self-reference), calls its own
`scheduleAt` and installs TASK-A. The finally then computes `next` and
calls `scheduleAt` again, installing TASK-B — but the field reference is
now overwritten to TASK-B. **TASK-A is orphaned from the field but still
enqueued on the ScheduledExecutorService** and will fire, producing a
double-schedule. On CoreProtect-parity retention semantics both purge
cycles then compete for the `PurgeEngine.mutex()`; one wins, one logs a
spurious "mutex held" skip.

**Fix.** Two changes:

1. Wrap the finally reschedule in `synchronized(this)` — same monitor as
   `applyConfig` / `start` / `shutdown`. Synchronization alone isn't
   sufficient (see below).
2. Add a `private long scheduleGen` counter, incremented under the monitor
   at the end of every `scheduleAt` call. `runScheduled` captures
   `myGen = scheduleGen` at run entry (under sync); the finally, inside
   the synchronized block, checks `if (scheduleGen != myGen) return;`. If
   a concurrent `applyConfig` ran between runNow-return and finally-sync,
   it bumped `scheduleGen` and the finally skips its own reschedule.

**Why the synchronized block alone is not enough.** The intuitively-correct
"applyConfig cancels+replaces the finally-installed nextTask, so only one
survives" argument fails when `applyConfig` acquires the monitor FIRST (it
arrives during runNow, before finally's monitor-acquire). At that point
there's nothing for it to cancel — the running task is the "nextTask" and
cancel(running-task) is a no-op. It scheduleAt's TASK-A. When the finally
finally acquires the monitor, it overwrites nextTask with TASK-B —
TASK-A is orphaned from the field but still enqueued. The generation
stamp is what closes this: TASK-B never gets scheduled because
`scheduleGen != myGen` is detected first.

**Do NOT try to use `nextTask.isDone()` as the signal.** `FutureTask.isDone`
returns `false` while the runnable is executing (only true after `run()`
returns). Inside `runScheduled`'s finally, our own scheduled future is
still `!isDone()` — a check `if (nextTask != null && !nextTask.isDone())
return;` unconditionally short-circuits every finally reschedule. This
was the first attempt on Z4 and broke the "no work, just reschedule"
path. Generation counter is the correct signal.

**Regression test — the reflection landmine.** Testing this end-to-end
wants to inspect the ScheduledThreadPoolExecutor's queue size. But
`Executors.newSingleThreadScheduledExecutor(ThreadFactory)` returns a
`java.util.concurrent.Executors$DelegatedScheduledExecutorService`
wrapping a real `ScheduledThreadPoolExecutor`. On JDK 21 the delegated
wrapper's private `e` field is module-protected — attempting
`field.setAccessible(true)` throws `InaccessibleObjectException: module
java.base does not "opens java.util.concurrent" to unnamed module`.

Options ordered least-to-most invasive:

1. **Direct-invoke `runScheduled` via `Method.setAccessible(true)`** on
   the AutoPurgeScheduler class itself. Same package as the test won't
   help (AutoPurgeScheduler is `public final` but its methods are
   `private`); reflection into your own module is fine. This is what Z4
   ended up doing. Assert on `nextTask` (accessible via `Field.setAccessible`
   on `AutoPurgeScheduler.class`, not on a java.base class) after each
   operation — verify `.isCancelled()` on the previous ref and identity
   change on the new ref.

2. **Add `--add-opens=java.base/java.util.concurrent=ALL-UNNAMED`** to
   `test { jvmArgs '...' }` in `core/build.gradle`. This gives you the
   queue-inspection route. Rejected for Z4 because a build.gradle change
   for one test's convenience is a big diff for a small win, and the
   direct-invoke route pins the same invariant.

3. **`Assumptions.assumeTrue(reflectionWorked, "...")` skip pattern.**
   Rejected. A test that always skips is worse than no test.

Live example — `core/src/test/java/network/vonix/guardian/core/purge/
AutoPurgeSchedulerNoDoubleScheduleTest.java`. Three tests:

- `applyConfigCancelsPreviousFinallyScheduledTask` — sequential invocation
  chain: `start()` → capture initial nextTask via reflection → direct
  `runScheduled()` invoke (finally installs new nextTask) → `applyConfig(...)`
  → assert (a) three distinct ScheduledFuture identities, (b) the
  finally-installed one is now `.isCancelled()`.
- `parallelRunScheduledAndApplyConfigStress` — 500 iterations of
  `runScheduled` on thread A + 500 iterations of `applyConfig(...)` on
  thread B; asserts no exceptions and no deadlock. The generation counter
  is the property under test — if the sync block were absent, thread B's
  writes to `scheduleGen` could race with A's read and produce a stale
  gen match, letting a double-schedule slip.
- `finallyInstallsOneLiveTaskAfterActiveRun` — seeds real stale rows so
  runNow does non-trivial chunked work, invokes `runScheduled` once,
  asserts `nextTask` is non-null and `!isCancelled() && !isDone()`.

Applies BEYOND this fix. Any future daemon scheduler in VG — a
compaction task, a rolling-window rate reporter, a scheduled export —
that shares the applyConfig-style "cancel + reschedule" API will hit
this exact race unless the generation-stamp pattern is baked in from
day one.

## Reusable pattern name — "publish-order asymmetry"

Both G-Y3-1 and G-Y3-2 are instances of the same shape: two writes that
must be ordered from a concurrent reader's perspective, and the ordering
is not enforced by JMM volatile semantics alone. The round-3 audit
skill (`vg-1.3.2-round3-perf-audit-2026-07.md`) calls this out as a
"finding class". Reusable rule:

> When you have two fields (or a field + a scheduled task, or a field +
> a hook chain) that a reader observes together, publishing them
> individually as volatile IS NOT ENOUGH. Pick which one is "the hot
> path" — that one publishes LAST. The other publishes first so its
> observers see either the coherent old pair or a benign transient
> where the hot-path value is stale-but-safe.

For Z4: gate is hot (submit reads it every action), config is cool
(read by /vg reload, /vg status, some hook logic). Gate publishes
second? NO — the OPPOSITE, because the FORBIDDEN pair is
(oldHot, newCool). Publish the cool field last so any transient shows
(newHot, oldCool) — benign because the hot path doesn't need the new
cool. That's what Z4 does: gate (hot) first, config (cool) last.

The general test recipe (observer-local monotonic epochs, assigned
after the run, in observation order) applies unchanged to any future
two-field publish-order fix.

# VG core test suite — known flaky tests

Tests that occasionally fail in the full `:core:test` run but pass on
retry or in isolation. If you see one of these fail during a wave and
retry/isolation clears it, it is NOT a regression from your change.
Confirm by:
1. `./gradlew :core:test --tests "<fqcn>.<method>"` — should pass.
2. `./gradlew :core:test` full-run once more — likely passes.

## Known flaky

- `network.vonix.guardian.core.api.GuardianAPIExtendedTest.queueLookup_filters_pending_queue_snapshot`
  — timing-sensitive: reads from the pending-queue snapshot before
  the async writer has drained. Observed flaking under load on
  parallel Gradle worker suites. Passes in isolation and on retry.
- `BoundedGenerationExecutorWatcherTest.repeatedInterruptsDoNotStrandTheGeneration`
  and `.interruptedWatcherStillRunsDeferredCallbacksWhenThePoolTerminates`
  — thread-pool termination timing. Both pass in isolation and in a full run
  once load drops; they failed together in one run and green in the next with
  no source change between.

## Never read a test count off stale XML

`--tests` filtering and a failed compile **both leave the previous run's XML in
`core/build/test-results/test/`**. A summary script globbing that directory will
happily report `tests=1498 failures=0` after a build that never compiled, and after
a filtered single-test run it reports that one test as if it were the whole suite.

Anchor any parse on the build outcome, not the directory contents:

```bash
# capture the task result, not just the exit of the pipeline
./gradlew :core:test --no-daemon > /tmp/t.log 2>&1; echo "EXIT=$?" >> /tmp/t.log
grep -E 'BUILD (SUCCESSFUL|FAILED)|error:' /tmp/t.log | head -5
```

A wall-clock signal corroborates it: a **compile failure returns in well under a
minute** where a real suite takes over two. A build that finishes in ~15s and
reports thousands of passing tests is stale XML, every time.

Before quoting a count, confirm it came from an unfiltered run by checking that
no `--tests` appeared on the command line and that the task actually executed:

```bash
grep -cE 'Task :core:test' /tmp/t.log          # 0 means it never ran
find core/build/test-results/test -name '*.xml' -newer /tmp/t.log | wc -l
```

## Confirmation protocol before blaming a wave change

If a test in this list fails in the full suite:
1. Rerun the failing test in isolation.
2. If isolation passes: file it in a NIGHTSHIFT note but do NOT
   revert the wave change.
3. If isolation ALSO fails: your change genuinely broke it — debug.

## What NOT to do

- Do NOT add `@Disabled` — that hides the real regression when it
  actually matters.
- Do NOT `git bisect` a flaky failure — you'll blame an innocent
  commit.
- Do NOT report a wave as "failing tests" if the failure is on this
  list and reruns green.

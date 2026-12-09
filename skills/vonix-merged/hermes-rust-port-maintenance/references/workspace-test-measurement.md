# Measuring a Rust workspace test run honestly

A workspace total is a claim about every target. These are the defects that make a
total wrong while looking completely plausible, and the recipes that avoid them.

## The counting parser

Keying suites by bare filename collapses same-named targets: `src/lib.rs` appears
once per crate (15 times in a 17-crate workspace), so a filename-keyed tally keeps
one entry and silently discards the other 14 — including any failures inside them.
The error is always in the LOW direction, so a reassuring "0 failed" is not
trustworthy either.

Pair each `Running <target>` line with the *next* `test result:` line and count every
target separately:

```python
import re

def parse(path):
    lines = open(path, errors='replace').read().splitlines()
    pending, results = None, []
    for line in lines:
        m = re.search(r'Running (?:unittests )?(\S+)', line)
        if m:
            pending = m.group(1)
        d = re.search(r'Doc-tests (\S+)', line)
        if d:
            pending = 'doc:' + d.group(1)
        r = re.search(r'test result: (\w+)\. (\d+) passed; (\d+) failed', line)
        if r and pending:
            results.append((pending, int(r.group(2)), int(r.group(3))))
            pending = None
    passed = sum(x[1] for x in results)
    failed = sum(x[2] for x in results)
    return len(results), passed, failed
```

Report three numbers, not one: **targets**, **passed**, **failed**. The target count
is the denominator a reader needs to tell a complete run from a truncated one.

**Three denominators get confused in conversation.** State which one a number is:
result lines (targets actually run) is the comparable one; distinct target *names*
undercounts because of the `lib.rs` collapse; a mid-flight progress reading is not a
scope at all and must never be quoted as one.

## Count result lines, never the substring

`grep -c 'test result'` over-counts by one whenever a test *name* begins with
"results" — `test results_are_deterministic_and_ordered_by_score ... ok` matches.
Match the shape `test result: (ok|FAILED).` instead.

Same trap in the other direction: `grep -c 'Running'` counts targets but a
mid-flight reading is not a scope. A number taken while the run is still executing is
a progress reading; quote it as such or not at all.

## `--no-fail-fast` and a matched environment

Without `--no-fail-fast`, the run stops at the first failing target and the total is
partial by construction. Any comparison between two commits needs:

- `--no-fail-fast` on both sides;
- the **identical** set of environment variables on both sides;
- the same exclusions named explicitly on both sides;
- stale fixture directories cleared before each, or one side inherits the other's.

If a var is unset on the baseline side, leave it unset on the candidate side rather
than "fixing" it in one run — otherwise the two totals differ by a number that has
nothing to do with the change.

## Write the log where it will survive

Put run logs under the profile scratch directory, never `/tmp`. A host or session
cleanup of `/tmp` deletes the only evidence a later review needs to re-derive a
total — at which point the number must be withdrawn rather than re-parsed.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | pass |
| `101` | a test failed — a real verdict |
| `143` | SIGTERM reached the harness or its process group — **not a verdict** |

143 with the test name printed and **no result line** means the harness was
signalled, not that the test failed. Suspect a test that signals a process group it
does not control before suspecting a flaky suite. Reproduce with the single target
(`cargo test -p <crate> --test <name>`) to prove the killer is inside the test rather
than the runner.

## Instrumenting a process-group kill

A teardown that runs `kill -TERM -<pid>` (negative pid = process **group**) is only
safe when the child was spawned with `process_group(0)` **and** the pid passed is
that child's. On a 143, one of those premises is false — and finding
`process_group(0)` in the source is **not** proof it took effect on the spawn path
actually used. A test with two teardown paths (a timeout branch and a cleanup branch)
usually funnels both through one helper: count the definitions before assuming there
are two, then instrument **the helper** rather than each call site, so no branch can
be missed.

Print, with an immediate `stderr` flush (the terminating signal otherwise swallows
the marker): the signal, the target pid, the test binary's own pid, its pgrp, the
target's pgrp, and whether they match. If they match, the kill reaches the harness and
the mechanism is proven; if they differ, the kill is provably safe and the harness is
dying some other way.

Parse `/proc/<pid>/stat` **past the closing paren**. Field 1 is `(comm)` and a process
name may contain spaces, so splitting on whitespace shifts every later field; pgrp is
the 3rd field after `)`:

```rust
let rest: Vec<&str> = stat[stat.rfind(')').unwrap() + 1..].split_whitespace().collect();
let pgrp = rest[2];
```

## Env-gated fixtures

Use the matched isolation procedure in `references/workspace-test-runs.md`. Read each fixture's own precondition before treating an unset variable as a product failure. A rejected scratch path, unresolved browser binary, and a driver killed by teardown require different checks.

## A test that kills its own harness is a parallelism defect, not a teardown bug

A suite that spawns a subprocess and tears it down with a process-group kill can take
the test harness down with it when it runs **concurrently with another test in the
same file**. Diagnostic signature: the run dies with `143` and prints the test name
with no result line, and `--test-threads=1` makes it pass — including in a
single-target run, because cargo parallelises tests *within* a file by default.

Distinguish the two hypotheses with instrumentation at the kill site (see below): if
the printed pgid pair shows `same_group=false`, the kill provably cannot reach the
harness and the group-kill theory is dead. The remaining cause is the parallel
sibling, and serialising the test is the cheap correct fix. Record the underlying
signal source as *open* rather than letting a passing serial run imply it was named.

Excluding such a test to get a comparable total is legitimate as a measurement
exclusion — name it on both sides — but record the defect as "unsafe under parallel
test execution", never as "kills its own harness", so the next reader is not sent
after a teardown bug that the instrumentation already exonerated.

## Comparing two trees: identical START state

- Record the external-state count at run start (leftover journal or scratch
  directories) **in the run record**. Verify clean; do not assume clean.
- Clean **both** sides or leave **both** dirty. Cleaning only the side under test
  manufactures a delta that has nothing to do with the code under test.
- **Never reconstruct a dirty state to reproduce a failure.** That is manufacturing
  the failure rather than measuring it. Re-run the baseline clean and annotate the
  earlier failure as a stale-state artefact.
- **The run side is not the whole environment.** Before comparing, also take the
  commit at the same *branch* on both sides and check the working tree is clean — a
  measurement taken with uncommitted work in the tree is measuring a tree that does
  not exist in the repository. Commit (unpushed) or use a detached worktree first.
- Before believing a failure is pre-existing, run the same failing target at the base
  commit — preferably in its own worktree. Touching a different crate than the one
  under change is *not* proof.

## A temp dir built from a process-local counter fails on re-runs

`format!("…-{}", COUNTER.fetch_add(1))` is unique only within one process. A second
run in the same worktree reuses `<name>-0`, opens the file the first run left behind,
and asserts against accumulated state (`applied == 2` when the store actually holds
10). Such directories are typically removed only on the success path, so a run killed
by a signal leaves exactly the state that breaks the next run. It fails on **re-runs,
not on a clean first run** — establish which before choosing the fix.

New durable-store tests should build scratch from the scratch root plus process id
plus a nanosecond timestamp, and remove it on **every** path including panic.

## Detached long runs

A workspace test run outlives a tool-call timeout. Launch it detached, write to a log
file, and poll only by reading that file — never with a sleep loop inside a tool call,
which gets killed by the harness and can take a child job with it.

```bash
# detached, own session, survives the launching shell
setsid nohup cargo test --workspace --no-fail-fast > /path/run.log 2>&1 &
```

Confirm detachment by **session id**, not by "it started": the job's SID should be
its own, differing from the checking shell's. Then poll by reading the log's exit
marker.

Related: `pgrep -f <pattern>` matches the checking shell's own command line, so an
exited job reads as still running and a live one reads as two. Use `ps -eo pid,comm`
by command name, or the log's exit marker.

## Sequencing a measurement that gates a commit

When the commit message must carry totals the commit itself is needed to measure:
commit locally and **unpushed** first (a clean tree is also the precondition for
checking out a baseline worktree), take both measurements, then **amend** the message
with the real numbers before pushing. Nothing enters the remote carrying an unmeasured
figure, and amending is clean because the commit was never pushed.

## Withdrawing a total

When the counting turns out wrong, withdraw the number loudly and in place: mark it
superseded, say why, and keep the record so the correction is auditable. A superseded
total left standing is worse than no total, because it remains quotable. If the log is
gone and the number cannot be re-derived, say that instead of reconstructing it.

# Running, counting and comparing a Rust workspace test suite

A `cargo test --workspace` total is easy to measure wrongly, and a wrong total is
worse than no total: it becomes the number a reviewer quotes back at you. This file
is the single source for measuring a workspace — run, count, compare, and the
defects that make a total wrong while looking completely plausible.

## Run it so every target is reached

```bash
cargo test --workspace --no-fail-fast
```

Without `--no-fail-fast` the run **stops at the first failing target**, so every
total it prints is partial by construction. Two logs from such runs are not
comparable — the difference between them is mostly *how far they got*, not what
changed. Any before/after comparison (pre-existing vs. new failure, baseline vs.
candidate) requires `--no-fail-fast` on both sides.

## Count targets, never filenames

A per-target count must pair each `Running <target>` line with **its own**
following `test result:` line. Do not key results by bare filename:

- `src/lib.rs` appears **once per crate** — in a 17-crate workspace that is 17
  entries with the same name. Keying by filename collapses them into one and
  silently discards every other crate's pass/fail counts.
- The error is always in the **low** direction, and it hides failures, not just
  passes. A "0 failed" from a collapsing parser is meaningless.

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

Report `targets`, `passed`, `failed` together so the denominator is visible.

**Three denominators get confused in conversation.** State which one a number is:
result lines (targets actually run) is the comparable one; distinct target *names*
undercounts because of the `lib.rs` collapse; a mid-flight progress reading is not a
scope at all and must never be quoted as one.

## Two counting traps

- `grep -c 'test result'` over-counts by one when a **test name** begins with
  `results` — a test called `results_are_deterministic_and_ordered_by_score`
  matches the substring. Count result *lines* with a full pattern
  (`test result: ok\.` / `test result: FAILED\.`), not the bare phrase.
- A `test result:` line with no preceding `Running` is a parse bug, not a target.
  Assert zero orphans rather than assuming the walk is sound.

## Withdrawing a total

When the counting turns out wrong, withdraw the number **loudly and in place**:
mark it superseded, say why, and keep the record so the correction is auditable. A
superseded total left standing is worse than no total, because it remains quotable.
If the log is gone and the number cannot be re-derived, say that instead of
reconstructing it.

Put run logs under the profile scratch directory, never `/tmp`. A host or session
cleanup of `/tmp` deletes the only evidence a later review needs — at which point the
number must be withdrawn rather than re-parsed.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | pass |
| `101` | a test failed — a real verdict |
| `143` | SIGTERM reached the harness or its process group — **not a verdict** |

143 with the test name printed and **no result line** means the harness was
signalled, not that the test failed. See the teardown section below.

## Fixture preconditions: enumerate them before declaring a run red

Several suites depend on isolated scratch paths. Read the pinned `docs/BUILDING.md` and fixture readers first; use the complete documented launch for both trees. For the Astron workspace gate, create private directories for `TMPDIR`, `ASTRON_TEST_SCRATCH`, `SKILL_SYNTH_SCRATCH`, `PEER_SHARING_TEST_ROOT`, `TEST_SCRATCH`, and a test-only `CARGO_TARGET_DIR`; set `PEER_SHARING_PRIVATE_TMP=1`. Leave the import/setup browser override unset unless needed: that lane discovers Chrome from `PATH` or optional `ASTRON_TEST_CHROME`. Do not make `ASTRON_BROWSER_BIN` a workspace precondition. Isolate `TMPDIR` itself because journal tests can call the platform temp API directly, outside the feature-specific scratch roots.

Properties worth knowing:

- **Set the first, re-run, read the NEXT panic line.** Do not assume you found the
  whole list on the first failure.
- **Scratch must not be under `/tmp` or `/var/tmp`.** A suite asserts its base is
  absolute and outside those trees. This makes a worktree located in `/tmp`
  unusable for those tests — put baseline/candidate worktrees under the home
  tree, with their scratch inside their own `target/`.
- Browser-fixture tests spawn `python3`, which in turn spawns `xvfb-run`. When
  they fail, read *which* precondition panicked before concluding a tool is
  missing; a rejected scratch path and an absent binary produce very different
  messages.
- **Two distinct failure modes hide behind "the browser did not answer":** a binary
  that was never resolved (an *env* gate — fixed by setting the variable) versus a
  driver that was started and then killed (the teardown defect below). Decide
  between them by setting the binary variable and re-running that one test: if it
  passes, the driver was absent, not killed.
- A suite that demands a variable which is **not** one of the project's own prefixed
  names is a run-setup gap, not a product defect: record it as a papercut item so a
  fresh operator can get a green default run.
- The variable set is part of the measurement. Two runs under different variable
  sets are **not** comparable — say which set produced each total. If a var is
  unset on the baseline side, leave it unset on the candidate side rather than
  "fixing" it in one run, or the totals differ by something unrelated to the change.

## A test that kills its own harness is a parallelism defect, not a teardown bug

Diagnostic signature: the run dies with `143`, prints the test name, and emits **no
result line**; `--test-threads=1` makes it pass — including in a single-target run,
because cargo parallelises tests *within* a file by default. A suite that spawns a
subprocess and tears it down with a process-group kill can take the harness down
when it runs concurrently with its sibling in the same file.

Distinguish hypotheses with instrumentation at the kill site (below). If the printed
pgid pair shows `same_group=false`, the kill provably cannot reach the harness and
the group-kill theory is dead; the remaining cause is the parallel sibling, and
serialising is the cheap correct fix. Record the underlying signal source as *open*
rather than letting a passing serial run imply it was named.

Excluding such a test to obtain a comparable total is legitimate — name the exclusion
on both sides — but record the defect as "unsafe under parallel test execution",
never as "kills its own harness", or the next reader is sent after a teardown bug the
instrumentation already exonerated.

## Instrumenting a process-group kill

A teardown that runs `kill -TERM -<pid>` (negative pid = process **group**) is only
safe when the child was spawned with `process_group(0)` **and** the pid passed is
that child's. On a 143, one of those premises is false — and finding
`process_group(0)` in the source is **not** proof it took effect on the spawn path
actually used.

A test with two teardown paths (a timeout branch and a cleanup branch) usually funnels
both through one helper: **count the definitions** before assuming there are two, then
instrument **the helper**, so no branch can be missed.

Print, with an immediate `stderr` flush (the terminating signal otherwise swallows the
marker): the signal, the target pid, the test binary's own pid, its pgrp, the target's
pgrp, and whether they match.

Parse `/proc/<pid>/stat` **past the closing paren**. Field 1 is `(comm)` and a process
name may contain spaces, so splitting on whitespace shifts every later field; pgrp is
the 3rd field after `)`:

```rust
let rest: Vec<&str> = stat[stat.rfind(')').unwrap() + 1..].split_whitespace().collect();
let pgrp = rest[2];
```

**A `kill` invocation's exit status is the status of the `kill` binary, not proof a
signal was delivered.** `Command::new("kill").status()` returning `Ok(0)` while
`/proc/<pid>` is already gone means the *program* ran; and `kill -TERM -<pgid>`
succeeds when the group id still names a signalable group even with its leader reaped.
A `let _ = …` around it discards even that. Print the status rather than trusting it,
and distinguish "the kill was inert" from "the kill was effective".

## Comparing two trees: identical START state

- Record the external-state count at run start (leftover journal or scratch
  directories) **in the run record**. Verify clean; do not assume clean.
- Clean **both** sides or leave **both** dirty. Cleaning only the side under test
  manufactures a delta that has nothing to do with the code under test.
- **Never reconstruct a dirty state to reproduce a failure.** That is manufacturing
  the failure rather than measuring it. Re-run the baseline clean and annotate the
  earlier failure as a stale-state artefact.
- **The run side is not the whole environment.** Before comparing, also confirm both
  sides are at the intended commit with a clean tree — a measurement taken with
  uncommitted work in the tree is measuring a tree that does not exist in the
  repository. Commit (unpushed) or use a detached worktree first.

## Proving a failure pre-existing

1. Use a clean detached worktree at the base commit, outside `/tmp`. Record `pwd`, `git rev-parse HEAD`, the isolation settings, and the exact command beside the raw log; a log from the main checkout is not baseline evidence.
2. Rerun the failing target with matched isolation. Compare named failing tests and the failure signature (assertion, expected/actual values), not only target names or totals. A matched failure is pre-existing for that target. If both targeted runs pass after a workspace-only failure, report that discrepancy as a load/concurrency flake hypothesis or adjudication with its limits, not a reproduced baseline failure or a green workspace.
3. For a test-count delta, run `cargo test --workspace --no-fail-fast -- --list` on both pinned trees with the same isolation; diff full test names qualified by crate/target. Name both sides of any replacement. Reconcile each completed run's passed + failed + ignored with its listed test count where runner scope matches. A pass-count change alone cannot tell additions from recovered failures.
4. Cite both raw logs and the compared names in the record. A differing result needs further adjudication; neither a matching target label nor being outside the diff proves causality.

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

A workspace run outlives a tool-call timeout. Launch it detached, write to a log file,
and poll only by reading that file — never with a sleep loop inside a tool call, which
gets killed by the harness and can take a child job with it.

```bash
setsid nohup cargo test --workspace --no-fail-fast > /path/run.log 2>&1 &
```

Confirm detachment by **session id**, not by "it started": the job's SID should be its
own, differing from the checking shell's. Then poll by reading the log's exit marker.
A background job started from a shell that later gets terminated does not reliably
survive.

Related: `pgrep -f <pattern>` matches the checking shell's own command line, so an
exited job reads as still running and a live one reads as two. Use `ps -eo pid,comm`
by command name, or the log's exit marker.

## Sequencing a measurement that gates a commit

When the commit message must carry totals the commit itself is needed to measure:
commit locally and **unpushed** first (a clean tree is also the precondition for
checking out a baseline worktree), take both measurements, then **amend** the message
with the real numbers before pushing. Nothing enters the remote carrying an unmeasured
figure, and amending is clean because the commit was never pushed.

## Reporting

Quote a total only with (a) the command including `--no-fail-fast`, (b) the
variable set, and (c) the tree/commit it came from. If any of the three is
missing, the number is provisional and should be labelled that way.

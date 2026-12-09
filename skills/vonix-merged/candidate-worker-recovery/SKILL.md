---
name: candidate-worker-recovery
description: Recover blocked coding workers and successor candidates.
license: MIT
author: Oro / Hermes
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/candidate-worker-recovery sha256:89835dcd2bcccbcc; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Candidate worker recovery

Use for any delegated implementation that returns a report-only disposition, a blocked candidate, a clean process exit without a real source delta, or a build failure whose cause may be environmental rather than source-level. This is a class-level recovery workflow: it applies to multi-version Java/Gradle projects, Minecraft mod matrices, CLI coding workers, and other candidate-producing builds.

Workers produce candidates. Hermes owns candidate identity, deterministic gates, independent verification, acceptance, and effects.

## Hung worker: alive, silent, and producing nothing

A worker can also fail the opposite way from an interrupt — the process stays alive and the
lane produces nothing. **Process existence is not progress.** A worker blocked on a socket
that will never answer shows `STAT Sl` in `epoll_wait`, 0.0–0.2% CPU, a log whose mtime has
not moved, and no changed files. Reporting that as "running" is a false status that can
consume an entire working session.

Discriminate before trusting any "still working" claim:

```bash
ps -o pid,stat,pcpu,etime,args -p <pid>          # 0.0 cpu + Sl, minutes old = suspect
stat -c '%y' <worker.log>; date '+%Y-%m-%d %H:%M:%S'   # log mtime vs now
cat /proc/<pid>/wchan                            # do_epoll_wait on a dead peer
ss -tnp | grep "pid=<pid>"                       # which socket it is actually blocked on
diff -rq <baseline> <worker-workspace> -x target -x .git | grep -c ^Files
```

Kill it once CPU is flat, the log is stale, and the workspace diff is zero. A hung lane has
produced nothing to lose, and leaving it alive only makes the next status report wrong. Use a
hard `timeout` on every CLI dispatch so a silent hang ends itself instead of waiting for a
human to notice.

**Do not report "active" from a process table alone.** The honest status line names the
last observable artifact: bytes written, files changed, or log mtime. A worker that has
none of those is not working, whatever its PID says.

### `delegate_task` children: count writes in the live transcript

Native delegation children have no PID and no worktree you can diff — `list` reports
`status: running` for a child that has only been reading. Read the transcript instead and
count write operations against elapsed time:

```bash
f=<live_transcript_path>
stat -c '%s bytes' "$f"
grep -cE '-> (write_file|patch)' "$f"   # 0 after many minutes = researching, not building
stat -c '%y' "$f"                        # mtime still moving only proves it is reading
```

A child whose transcript is large and growing while writes stay at zero is in the survey
loop described above. Fifteen-plus minutes with zero writes means the brief asked it to
derive too much; stop it and take the work yourself, or re-dispatch narrowly. Do not read
`status: running` as progress, and do not wait out a child whose only activity is reading.

## Oneshot is not a worker: the silent single-turn truncation

Before diagnosing a worker at all, check **how it was dispatched**. `hermes -z` is
oneshot — it runs exactly ONE model turn and exits. A lane dispatched that way can
produce a memo, a plan, or a single sentence and stop, with **exit code 0 and no
error of any kind**. Every symptom looks like a lazy or hung worker; the cause is
that the worker was only ever given one turn.

The tell is arithmetic, not prose: compare what one turn can hold against what the
brief asked for. A lane whose log is a single sentence, whose worktree has zero
files, and whose `--usage-file` reports a plausible `input_tokens`/`output_tokens`
consumed the turn and ended normally. Nothing is broken except the budget.

```bash
# one turn or many? the usage file records what ONE turn consumed
python3 -c "import json;d=json.load(open(USAGE));print(d['input_tokens'],d['output_tokens'])"
git -C $WORKTREE status --porcelain --untracked-files=all | wc -l   # 0 = nothing written
```

**Dispatch multi-step work with a real session, not oneshot:**

```bash
hermes chat --query-file "$BRIEF" --provider <p> -m <m> \
  --yolo -t terminal --max-turns 60 --format text
```

Why `--query-file` and not `-z "$(cat brief)"`: the flag is documented to preserve
`$(...)`, quotes and backticks verbatim. A brief full of backticks passed through
`-z` reaches the shell's parser first.

Two related traps in the same call:

- **`--usage-file` is oneshot-only.** It writes nothing under `chat`. Do not read
  its absence as "no spend"; pass `--pass-session-id` and read spend from the
  session record instead.
- **`--max-turns N` is the tool-call budget per turn** (default 500), not a turn
  count. A worker that spends its whole budget on discovery reports
  `Iteration budget reached (n/n)` in its own log — read that line before assuming
  a stall.

## A brief whose first step is "find out where things are" invites the survey

A worker given complete, verified findings still burns its budget re-deriving them
if step one reads as reconnaissance. `voice-text` failed four dispatches this way;
the fifth succeeded unchanged in substance once the brief supplied the literal stub
and made the first action a **write**.

Structure every implementation brief so that:

1. step 1 is *create this file, containing exactly this* — the interface, doc
   comment and function signature given literally;
2. the table of tests to write is given, one row per test name and expectation;
3. a commit follows immediately after that single module is green;
4. only then does the brief permit reading anything else.

Add "no survey: no `ls`, no grep, no reading unrelated files" and, critically,
**supply the one grep the task genuinely needs** ("search this literal once") so
the prohibition does not collide with a real requirement. A worker forbidden to
look and required to know will look anyway.

A committed, tested single module plus a named blocker is a **success** for the
round. Say so in the brief, or the worker spends its budget trying to finish
everything and commits nothing.

## Looping worker: busy, productive-looking, and learning nothing

The third failure mode is the opposite of hung and is much harder to see: the worker is
calling the API, writing files, and exiting gates cleanly — but it is **re-running gates
that already passed** instead of doing the outstanding work. Token counts climb, every
status check looks healthy, and the requirement never advances.

Detect it by content, not by activity. A looping worker produces *new log files with
identical content*:

```bash
cd <gate-log-dir>
md5sum $(ls -t *.log | head -6) | sort        # duplicate digests = loop
ls -t *.log | head -6 | xargs -I{} stat -c '%n %s %y' {}
```

Identical digest, or an unchanged byte size across successive runs of the same gate, is
the signal. The same test for the build log: a rebuild that emits the same size every
cycle while `HEAD` and the dirty-path count do not move is a loop, not progress.

Distinguish the three modes before deciding:

| Signal | Mode | Action |
|---|---|---|
| flat CPU, stale log, zero diff | hung | kill; nothing to lose |
| climbing calls, new artifacts, **changed** diffs | working | leave it |
| climbing calls, new artifacts, **identical** content, no diff | looping | stop and take over |

**Stop a looping worker, then close the round yourself.** A worker that will not write the
required closeout will not start now. Preserve the tree, cancel its queued admissions, and
write the report from your own verified evidence:

1. Quiesce (see the admission-queue rule in the orchestration skill) and confirm
   `RUNNING False`.
2. **Re-run the gates yourself** — do not transcribe its logs. A looping worker's logs are
   green because they are old.
3. Commit the tree so the candidate has an identity, then write the closeout naming what is
   DONE and what is OPEN.
4. Authoring a closeout is **not** acceptance. The parent may write a truthful report that
   lists open requirements; it may not mark them met, and may not deploy on the strength of
   its own report. Say plainly in the report that the implementer was stopped mid-loop and
   why.

The failure to name in the report is requirement-completeness, not gate-greenness. A
candidate can pass every gate it owns while the owner's actual request is still unmet;
that is a `PARTIAL / NOT ACCEPTED` closeout, never a completion.

## Resume does not cure drift — and a wrapper exit is not a worker exit

- **Resuming a drifted session can re-drift.** `--resume` plus an explicit "stop reconnaissance,
  execute now" directive restores the session's context — and that context includes the drift
  tendency that produced it, so a worker that spent its first round running an unrelated repo script
  will often go straight back to it. Watch the *deliverable* (dirty-path count, newest source-file
  mtime), not the API/tool counters, which climb either way. Two rounds with zero source delta and
  off-task tool calls is the kill signal: take the bounded work yourself rather than spending a third
  dispatch on the same worker.
- **A background completion notice for a `nohup … &` dispatch reports the wrapper, not the worker.**
  `echo "pid=$!"` records the launcher shell; when that shell exits the notification reads
  "completed normally (exit code 0)" while the `nohup`ed worker keeps running. Never read that notice
  as "the worker finished": confirm both directions (alive *and* finished) from the worker process and
  its session row — message/tool/api counters and last-activity age — before reporting either state.

## Integrating several lanes: prove the tree by count, not by absence of errors

Merging N disjoint worker lanes into one candidate produces its own class of silent damage.
An integration that copies every lane's files in will still build while holding duplicate
stray paths if a destination is wrong — a copy target that lands one directory too high
(`crates/x/f.rs` instead of `crates/x/src/f.rs`) adds a *new tracked file* rather than
overwriting the intended one, and nothing errors.

After integrating, before running any gate:

1. `diff -rq <base> <integrated> -x target -x .git` and read the **file count**, not just the
list. A count that changed when only modifications were expected means stray additions.
2. Compare the changed-path manifest against the union of the lane briefs' declared owned
paths. Any path outside that union is integration damage, not lane work.
3. Only then run the gates. Gates passing on a tree with stray duplicates proves the
compiler ignores them, not that the candidate is clean.

## Zero-delta successor recovery

When a live implementation lane has spent its discovery budget reading but has no owned source delta, preserve the old stdout/transcript under a unique evidence name before reusing any log path. Terminate only the exact worker PID, verify it is gone in a separate read, and re-check the worktree; a clean tree is an empty candidate, not a reason to carry stale context forward. Re-pin a successor to the current parent-approved base when no candidate files exist; if the tree is dirty, freeze that exact state and issue the successor from the original pin with only explicitly dispositioned work. Narrow the new brief with verified file/symbol contracts, literal defaults or fixtures, exact gates, and a first-action write requirement—retrying the same broad survey reproduces the zero-delta failure.

## Interrupted worker: the writes survive, the RESULT file does not

A worker can be terminated (SIGTERM, `exit 143`, OOM kill) mid-gate rather than returning a disposition.
Its file writes usually persist — code changes, docs, and gate scripts are on disk even though the
process died. Do not discard the round:

1. Confirm quiescence, then **freeze the interrupted tree as its own candidate pin** and mark it as such
   in the record. A half-finished round is still a pinnable artifact and a valid successor base.
2. **Treat the worker's `RESULT.json` / summary as stale until proven otherwise.** A file left by the
   PREVIOUS round still sits in the tree carrying a previous status and a previous artifact hash, and it
   reads exactly like a completed result for the round that just died. Check its mtime against the run,
   and prefer the gate-run artifact over the headline status.
3. **Read the gate runner's own evidence JSON before believing any gate line.** A runner killed partway
   records things like `boot_ok: False` with empty result arrays — that is **not run**, which is neither
   a pass nor a failure. Report it as unattributed, not as a candidate defect.
4. **Re-run every claimed gate yourself** against the frozen pin. A partial self-audit (for example one
   structure of five) is a real data point but never a full-gate result; say which subset it covers.
5. Re-dispatch as a successor with an explicit "already verified, do NOT re-derive" list, so the retry
   spends its budget on the outstanding defect rather than redoing settled work.

## A rebuild that "reuses" a subsystem must pin it, not describe it

Briefing a worker to reuse an existing component is not the same as requiring it. "Reuse the
voice orb and voice mode" was read as "render the orb canvas" and produced a rebuild that
dropped 13 of 19 DOM ids the existing engine binds — the canvas painted and nothing responded,
and the engine files were byte-identical the whole time.

Before dispatching a rebuild that must preserve a subsystem:

1. **Record the actual content.** `sha256sum` the files that must not change into a pin file in
   the workspace (`ASSETS-PIN.txt`) and tell the worker to verify it before reporting.
2. **Enumerate the contract, not the concept.** List every id/selector/export the existing
   code binds, as a checklist. "Reuse the voice mode" is a concept; a list of 19 ids is a
   contract a gate can check.
3. **Make omission loud.** Require any control the worker believes unnecessary to be named in
   the report with a reason, and forbid silent omission.
4. **Gate on the checklist.** A rebuild gate that only checks the entry document exists passes
   a shell whose engine has nothing to bind to. Gate on every id being present.

Diff the preserved subsystem afterwards: byte-identical means the engine survived, and a
changed hash on a file you pinned means the rebuild reached into something it was told not to
touch — regardless of what the report claims.

## Core contract

- A worker report, exit code, token count, confidence statement, generated report, or process completion is not implementation completion.
- A candidate with no substantive source/build delta is rejected or blocked, not sent to independent review.
- Do not repair a rejected candidate in place. Preserve it as audit evidence and create a successor from the exact original pin.
- Preserve unrelated dirty work and distinguish original source, pinned baseline, candidate successor, artifact, runtime, and deployed state.
- Environment failures must be classified separately from source or architecture failures. Fixing setup does not prove the implementation.
- Every successor invalidates downstream evidence. Recompute identity, manifests, builds, artifacts, runtime evidence, and review.
- No publication, deployment, restart, credential action, live mutation, or production effect is implied by recovery or acceptance.

## Required sequence

1. **Normalize the result.** Convert the worker output to `CANDIDATE_COMPLETE`, `BLOCKED`, `NEEDS_ESCALATION`, or `FAILED`. Treat report-only output as blocked unless a real implementation delta is proven.
2. **Freeze the rejected state.** Read back `git status --short --branch`, `HEAD`, `HEAD^{tree}`, changed paths, and the durable report. Record whether the delta is source/build code or evidence-only.
3. **Reconcile the original pin.** Compare the candidate to the immutable base commit/tree and dirty-path policy. If the live source has advanced, exclude the drift or issue a successor pin explicitly; never silently absorb newer commits.
4. **Investigate the blocker.** Read the complete error and reproduce once in a disposable copy. Separate wrapper/distribution problems, JDK/Gradle incompatibility, profile over-configuration, cache permissions, storage exhaustion, network resolution, and actual source failures.
5. **Create the successor.** Start from the exact pinned baseline, carry forward only explicitly dispositioned dirty work, write a new pin/digest, and strengthen the worker brief with the missing executable requirement. For a report-only worker, explicitly require a real source/build delta or a precise blocker and forbid survey-only completion.
6. **Preflight the corrected environment.** Run a representative baseline task in a disposable copy using the exact target JDK, Gradle/plugin, profile, cache root, and cwd. Require substantive output such as `BUILD SUCCESSFUL` or a source-specific failure. A launcher exit alone is insufficient.
7. **Dispatch one successor lineage.** Keep project/version ownership disjoint, preserve shared integration surfaces on the parent lane, and forbid external effects. Do not start a duplicate while the bounded successor is running.
8. **Run parent gates after quiescence.** Read the diff and exact candidate identity, then run builds, tests, artifact/runtime gates, and forbidden-effect checks yourself. Only freeze a complete candidate after every required gate is either passed or explicitly blocked.
9. **Verify independently.** Dispatch one fresh, read-only, exact-candidate-pinned verifier only after the candidate is materially complete. A known-incomplete candidate is not a review target.

## Toolchain preflight for versioned builds

Bind the toolchain per compatibility cell rather than inheriting the host default. For Minecraft projects, a common baseline is Java 17 for older 1.18–1.20 lanes, Java 21 for 1.21.1, and Java 25 for 26.1.x; verify each repository’s manifests before using those values.

Before a long build, verify:

- the checked-in wrapper JAR exists and runs, or an explicitly approved installed Gradle distribution is available;
- the Gradle distribution is compatible with the selected JDK;
- `JAVA_HOME` and `PATH` are bound in the command;
- `GRADLE_USER_HOME`, project `.gradle`, and output directories are writable;
- the cache/build root is on persistent storage rather than a small tmpfs;
- the build profile configures only the intended cells;
- one representative baseline task succeeds or fails for a source-specific reason.

For multi-project builds with known cross-loader configuration hazards, use the project’s narrow profile (for example a core-only or exact-version profile) instead of a broad default. Narrow profile success is scoped evidence; it does not prove the full matrix.

Never mutate an original checkout merely to restore a missing wrapper or alter local caches. Keep toolchain recovery in a candidate or disposable workspace and record the repository hygiene issue separately.

## Storage preflight

When a build reports `No space left on device`, inspect both the filesystem and the build path:

```bash
df -hT / /tmp
df -ih / /tmp
du -xhd1 /tmp | sort -h
```

Classify task-owned disposable probe trees separately from source, candidates, durable reports, runtime evidence, active work, and unrelated scratch. Remove only explicitly identified task-owned disposable paths, then verify actual before/after availability. A full tmpfs does not prove the root filesystem is full.

## Evidence contract

Persist, without secrets:

- original pin and successor pin/digest;
- candidate path, commit, tree, status, and changed-path manifest;
- exact worker route and role;
- exact toolchain, JDK, Gradle path, profile, task, cwd, cache root, log path, and exit status;
- substantive baseline and successor build results;
- artifacts, hashes, runtime evidence, blockers, and effects;
- original checkout and external-effect checks.

## Stop conditions

Stop and report a blocker on identity drift, unexplained dirty state, missing source or contract, shared-write collision, unavailable required toolchain, storage/resource exhaustion that cannot be safely recovered, missing mandatory gate, protected-data route failure, or any request for external effects without separate authority.

## References

- `the `blocked-run-recovery.md` reference (unavailable in this tree; do not attempt to load it)` — reusable recovery packet, gate schema, and toolchain/storage evidence template.
- Pair with `candidate-verification-integrity` for exact candidate identity and verifier lineage.
- Pair with `evidence-gated-agent-orchestration` for R3/R4 pins, independent review, and effect separation.
- Pair with `vonix-mod-build-workflow` or the project-specific build skill for artifact and runtime gates.

## Verification

A recovered workflow is ready for successor dispatch only when the rejected candidate is frozen, the successor pin exists, the corrected environment has a substantive disposable proof, the worker brief requires actual implementation, and the forbidden-effect boundary is explicit.

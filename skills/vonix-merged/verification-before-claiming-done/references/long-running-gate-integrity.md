# Long-running gates: how a real result turns into a fake one

A verification run can fail in a way that leaves *plausible evidence behind*.
That is worse than an obvious failure, because the leftover log gets quoted as a
result by whoever reads it next — including you, an hour later.

## The failure shape

1. A whole-workspace test or build exceeds the foreground tool timeout.
2. The tool kills the process mid-suite and returns.
3. The log contains dozens of `test result: ok.` lines and **no final tally**.
4. You sum the pass-counts, see a large number and `0 failed`, and report it.

Step 4 is the bug. The suites that never ran are not passes, and the suites that
were running when the signal arrived are not passes either.

## Rules

- **Run long gates as a tracked background job**, then read the tally from the
  completed log. Do not let a foreground call own a multi-minute test run.
- **Count from a completion marker, not from grepping green lines.** A real tally
  is the runner's own summary line. If the log has no summary, say the run was
  incomplete.
- **Say "incomplete" explicitly when it was.** "31 suites, 1170 passed, 0 failed,
  killed at the timeout" is honest and useful. "1170 passed, 0 failed" is a
  different, false claim with the same numbers.
- **A re-run is cheap; a wrong green is expensive.** An up-to-date `cargo build`
  returns 0 in under a second. When in doubt about whether something finished,
  re-run it and take the exit code rather than inferring state from a process list.

## Process liveness checks that lie

`pgrep -f '<cmd>'` matches **its own bash command line**. A poll loop containing
`pgrep -f 'cargo build --workspace'` finds the shell running the loop and reports
the build alive forever — it will do this even after the binary has linked.

Use instead, in order of preference:

```bash
ps -eo pid,comm | awk '$2=="cargo"'      # real process name, no self-match
ls -l target/release/<binary>            # artifact mtime is positive evidence
cargo build --workspace; echo $?         # re-run; exit code is the answer
```

The same mechanism makes `pkill -f <pattern>` kill its own shell, so a following
`rm` or restart silently never executes.

## Stale reads before a whole-file write

A tool that refuses to overwrite a file it has not seen fully is protecting you:
your in-context copy can be older than the disk. The recovery is always the same
and it is not a workaround — re-read the file, then merge the change:

- For a small edit, `patch` with a unique anchor; it preserves everything else.
- For a full rewrite, read the whole file first (every page), then write.
- When a structural edit (moving a section) goes wrong, a scripted reorder that
  splices on section headers is safer than hand-editing a large document, and
  re-verify the section order afterwards — a splice can silently drop a separator
  or a heading.

## Preserve the previous revision as an artifact

When superseding a design or report, copy the old version to a version-suffixed
name (`DESIGN-v0.1.md`) and record its digest in the new file's revision table
before writing the successor. The old revision stays recoverable and the supersede
is auditable rather than a silent overwrite. Its digest must not change.

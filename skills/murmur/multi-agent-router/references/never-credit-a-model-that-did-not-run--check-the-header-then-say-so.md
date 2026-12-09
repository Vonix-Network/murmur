<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Never credit a model that did not run — check the header, then say so

When the owner asks "did you use <model>?", the answer comes from the completion header, not from
the dispatch arguments. On the bundled backend a `model=`/`provider=` argument is accepted and
discarded (see below), so a lane the parent described as "the Luna pass" may have run on an
entirely different provider — and one session's lanes were reported as Luna while every child ran
the inherited default.

- Read the `Role: leaf   Model: <id>` header and compare it to what you claimed.
- If they disagree, **say which model actually ran, why, and correct the earlier claim.**
- Re-dispatch pinned at the launcher if the model matters; do not re-assert the pin.

Attributing work to a model that never executed it is a false evidence claim even when the output
is fine, and it corrupts every downstream cost and routing conclusion.

### Two CLI-invocation traps that fail before any model runs

Both cost a full dispatch and look like "the model produced nothing".

- **Mutually exclusive flags exit 2 instantly.** `codex exec -s workspace-write --approve-for-me`
is rejected (`--sandbox cannot be used with --approve-for-me`), exit code **2**, empty output file.
  Poll the session and read `output_preview` before concluding a model failure — a 2 is a usage
  error. Check `--help` for the flag combination rather than adding flags until it works.
- **A worker with a read-only sandbox cannot commit.** In a linked git worktree the shared metadata
  (`../.git/worktrees/<name>/index.lock`) is outside the writable root, so `git add/commit` fails
  with `Read-only file system` and the lane ends with complete tree + no commit. Either run the
  lane with a writable worktree root, or expect to bank the commit as the parent — and state which
  in the report rather than calling the lane incomplete.

# Pitfall: subagent `status=completed` does NOT mean work was produced

**Observed:** 2026-07-02, VonixGuardian v1.2.0 fan-out of 15 subagents. 8 of 15 came back with `status=completed`, api_calls in the double digits, wall time in the minutes — and produced **zero commits, empty summaries, zero uncommitted files** in their assigned worktree. They no-op'd. The batch delivery text still cheerfully said "completed".

## Rule

Never trust the batch delivery text as proof of work. **Verify against the durable side-effect** the subagent was asked to produce.

Contract-verification checklist per task shape:

| Subagent contract | Verification |
|---|---|
| "Push branch `feat/X`, no PR" | `git ls-remote origin refs/heads/feat/X` returns a SHA |
| "Commit changes on that branch" | `git log --oneline <remote-branch> ^<base-sha> \| wc -l` ≥ 1 |
| "Modify these files" | in worktree: `git diff --stat <base-sha>..HEAD` shows non-zero |
| "Write file at path P" | `test -f P && test -s P` |
| "Add changelog fragment" | `ls changelog-fragments/<TASK-ID>.md` exists |

## Smell: empty summary

If the delegate_task result body is empty or one line, treat it as a strong smell — cross-check that task's branch/artefact immediately, don't wait until integration.

## One-liner audit after any wave

Assumes worktrees at `/tmp/<prefix>-<task-id>-wt` and a common base SHA:

```bash
BASE_SHA=<base-sha>
for w in /tmp/<prefix>-*-wt; do
  cd "$w" || continue
  branch=$(git branch --show-current)
  commits=$(git log --oneline "$BASE_SHA..HEAD" | wc -l)
  files=$(git diff --name-only "$BASE_SHA..HEAD" | wc -l)
  echo "$branch: $commits commits, $files files"
done
```

Zero-commit / zero-file rows are no-op subagents that need re-dispatch. Do NOT proceed to integration assuming they will straggle in — they won't.

## Re-dispatch guidance

When re-dispatching a no-op task, tighten the contract:

- Enumerate the exact file paths to create/modify
- Require an explicit `git commit -m "<TASK-ID>: <summary>"` + `git push origin <branch>`
- Require the final response to include the pushed commit SHA and the branch name
- Ask the subagent to include `git log -1 --format='%H %s'` output in its summary

That way the next batch report either shows the commit hash (real work) or fails the contract visibly.

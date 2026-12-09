<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## 5. PR Review Workflow (End-to-End)

When the user asks you to "review PR #N", "look at this PR", or gives you a PR URL, follow this recipe:

### Step 1: Set up environment

```bash
# Use the helper as a direct metadata probe; do not source it.
bash "${HERMES_HOME:-$HOME/.hermes}/skills/github/github-auth/scripts/gh-env.sh"
```

### Step 2: Gather PR context

Get the PR metadata, description, and list of changed files to understand scope before diving into code.

**With gh:**
```bash
# Read-only review commands are safe to run without the helper.
gh pr view 123
gh pr diff 123 --name-only
gh pr checks 123
```

If the approved `gh` route is not available, **STOP** and report metadata only; do not inspect or modify credential stores.

**`gh pr view` can fail wholesale on a Projects-classic deprecation error.** The command
returns `GraphQL: Projects (classic) is being deprecated …(repository.pullRequest.projectCards)`
and prints no PR at all, which reads as "the PR does not exist". The PR is fine; one optional
field in the default query is gone. Ask for the fields you need instead of the default set and
the error disappears:

```bash
gh pr view 123 --json number,title,state,headRefName,headRefOid,baseRefName,mergeable,additions,deletions,changedFiles,body
```

**A new PR can be opened against the WRONG base.** `gh pr create` picks the base from the
branch's tracking config, not from what you have in your head — measured, a PR opened with
`No commits between master and <branch>` because it targeted a branch that was already an
ancestor. Always pass `--base <default-branch>` explicitly and confirm the default first with
`gh repo view --json defaultBranchRef -q '.defaultBranchRef.branch'`. Then re-check that the
head branch actually CONTAINS commits the base lacks (`git rev-list --count base..head`).

### Step 3: Freeze and check out the exact PR candidate

Record the base ref, head ref, and immutable head SHA from `gh pr view --json`; fetch that exact SHA, then review it in an isolated detached worktree. Do not run formatters, mutation probes, or builds that can rewrite tracked files in the worktree another reviewer is reading. Preserve any dirty canonical checkout unchanged.

```bash
git fetch origin master refs/pull/$PR_NUMBER/head:refs/remotes/origin/pr-$PR_NUMBER
git worktree add --detach "$SCRATCH/pr-$PR_NUMBER" <HEAD_SHA>
git -C "$SCRATCH/pr-$PR_NUMBER" status --short --branch
git -C "$SCRATCH/pr-$PR_NUMBER" diff --check
```

Re-read the exact SHA and clean status immediately before every acceptance decision. A worker's claim, PR-body test summary, or current branch name is not candidate identity proof.

### Step 4: Read the diff and reconcile claims

Compare the complete diff and changed-file count against the PR body, workflow, changelog, and status claims. Treat mismatched counts, omitted changed paths, or claimed behavior absent from source as review findings rather than cosmetic documentation differences.

### Step 5: Read the diff in the frozen worktree

```bash
# Full diff against the base branch
git diff main...HEAD

# Or file-by-file for large PRs
git diff main...HEAD --name-only
# Then for each file:
git diff main...HEAD -- path/to/file.py
```

For each changed file, use `read_file` to see full context around the changes — diffs alone can miss issues visible only with surrounding code.

### Step 6: Run deterministic, readiness, and security gates locally (if applicable)

Run the repository's exact gate commands, not a paraphrase of the PR body. For readiness/configuration work, run both (a) the shipped valid configuration and (b) a deliberately broken configuration. A broken-config failure proves only that the guard can fail; it does not turn a failing valid-config readiness run into a pass. If local host state is incomplete, a temporary synthetic fixture may validate the checker mechanics, but it must be reported separately and never substitute for the shipped-config or production-host gate. Classify missing runtime files, environment variables, unavailable providers, and host-state checks as unverified/blocking evidence unless the task explicitly scopes them out.

Use the same gate counts and exit codes in the final report. Inspect `gh pr checks` after local gates and stop acceptance on any required failed check, including dependency-audit failures or external review failures. Do not merge, install, restart, or deploy from a candidate whose required gates are pending, failed, or contradicted by live read-back.

```bash
# Run the repository's documented commands exactly; examples:
python3 scripts/check_text_hygiene.py .
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --no-deps -- -D warnings
cargo test --workspace --no-fail-fast
cargo build --release
```

### Step 7: Apply the review checklist (Section 3)

Go through each category: Correctness, Security, Code Quality, Testing, Performance, Documentation.

### Step 8: Draft the review for GitHub

Collect your findings and draft them as a formal review with inline comments.

The following commands are **owner-authorized external effects only** and must not be run by Hermes without a separate named owner authorization for the exact repository and action:

```bash
# Owner-only examples; do not execute as part of review acceptance.
gh pr review $PR_NUMBER --approve --body "<owner-approved review>"
gh pr review $PR_NUMBER --request-changes --body "<owner-approved review>"
```

Hermes MUST draft review text and report it as a candidate only. Do not submit it without separate named owner authorization for the exact repository, PR, and action.

### Step 9: Draft a summary comment

In addition to inline comments, draft a top-level summary so the PR author would get the full picture at a glance. Use the review output format from `references/review-output-template.md`. Posting it is an external effect and requires separate named owner authorization.

**With gh:**

The following is an **OWNER-AUTHORIZED EXAMPLE ONLY**; Hermes MUST NOT execute it by default.
```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh pr comment $PR_NUMBER --body "$(cat <<'EOF'

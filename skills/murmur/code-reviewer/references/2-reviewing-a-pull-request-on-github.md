<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## 2. Reviewing a Pull Request on GitHub

Use only the approved `gh` route:

```bash
gh pr view 123
gh pr diff 123
gh pr diff 123 --name-only
```

### Check Out PR Locally for Full Review

This works with plain `git` — no `gh` needed:

```bash
# Fetch the PR branch and check it out
git fetch origin pull/123/head:pr-123
git checkout pr-123

# Now you can use read_file, search_files, run tests, etc.

# View diff against the base branch
git diff main...pr-123
```

**With gh (shortcut):**

```bash
gh pr checkout 123
```

### Leave Comments on a PR (draft by default)

**General PR comment — with gh:**

Hermes MUST draft the comment text only by default. Posting a comment is an external effect. The following is an **OWNER-AUTHORIZED EXAMPLE ONLY**; it requires separate named owner authorization for the exact repository, PR, and comment.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh pr comment 123 --body "Overall looks good, a few suggestions below."
```

### Leave Inline Review Comments (draft by default)

**Single inline comment — use `gh api`:

Hermes MAY prepare the body, path, line, and commit metadata as a draft. Posting the inline comment is an external effect. The following is an **OWNER-AUTHORIZED EXAMPLE ONLY**; it requires separate named owner authorization for the exact repository, PR, and comment.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
HEAD_SHA=$(gh pr view 123 --json headRefOid --jq '.headRefOid')

gh api repos/$OWNER/$REPO/pulls/123/comments \
  --method POST \
  -f body="This could be simplified with a list comprehension." \
  -f path="src/auth/login.py" \
  -f commit_id="$HEAD_SHA" \
  -f line=45 \
  -f side="RIGHT"
```

### Submit a Formal Review (Approve / Request Changes; draft by default)

**Submit via `gh pr review`:**

Hermes MUST draft the review decision and body only by default. Submitting a review is an external effect. The following commands are **OWNER-AUTHORIZED EXAMPLES ONLY** and require separate named owner authorization for the exact repository, PR, and review action.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh pr review 123 --approve --body "LGTM!"
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh pr review 123 --request-changes --body "See inline comments."
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh pr review 123 --comment --body "Some suggestions, nothing blocking."
```

Event values: `"APPROVE"`, `"REQUEST_CHANGES"`, `"COMMENT"`

The `line` field refers to the line number in the *new* version of the file. For deleted lines, use `"side": "LEFT"`.

---

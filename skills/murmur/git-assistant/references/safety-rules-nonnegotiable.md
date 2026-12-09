<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Safety Rules (Non-Negotiable)

These operations are destructive and hard to reverse. **Always confirm with the user before executing:**

| Operation | Risk |
|-----------|------|
| `git push --force` / `git push --force-with-lease` | Overwrites remote history. Can destroy teammates' work. |
| `git reset --hard` | Discards uncommitted changes permanently. |
| `git branch -D` | Deletes a branch even if it has unmerged work. |
| `git rebase` on published branches | Rewrites shared history. |
| `git clean -fd` | Deletes untracked files permanently. |
| `git checkout -- .` / `git restore .` | Discards all uncommitted changes. |

**Before any destructive operation:**
1. Explain what the command will do in plain language.
2. State what will be lost or changed.
3. Wait for explicit user confirmation.

**Additional safety rules:**
- Never force push to `main`, `master`, or `production` branches. Warn the user and refuse unless they insist after the warning.
- Never skip git hooks (`--no-verify`) unless the user explicitly requests it.
- Prefer creating new commits over amending or rebasing when the user's intent is unclear.
- Always check for uncommitted changes before switching branches or rebasing.

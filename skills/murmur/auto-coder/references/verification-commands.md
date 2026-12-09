<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Verification commands

Use the project’s actual gates plus these read-backs, substituting the real paths:

```sh
git status --short --untracked-files=all
git log -1 --oneline
git worktree list --porcelain
git diff --check
git diff --name-status <replacement-parent>..<replacement>
git diff --name-status <deletion-parent>..<deletion>
git ls-remote <remote> <branch>
```

Never report a deletion or current branch from a worker exit status alone; prove the exact local and remote commit identity and the post-deletion test result.

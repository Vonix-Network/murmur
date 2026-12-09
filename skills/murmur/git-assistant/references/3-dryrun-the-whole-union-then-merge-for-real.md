<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 3. Dry-run the whole union, then merge for real

```bash
git worktree add -q /tmp/stack -b tmp/stack origin/master
cd /tmp/stack
for b in <leaf-most-first list>; do
  git merge --no-commit --no-ff "origin/$b" || {
    git diff --name-only --diff-filter=U   # expect mostly CHANGELOG.md
    # resolve, git add, git commit
  }
done
<project test command> --release
```

If the union does not build or test clean, stop and report — do not merge the real PRs hoping the conflicts resolve themselves differently online.

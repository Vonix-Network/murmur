<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 4. Merge, re-reading mergeability each time

```bash
gh pr merge <n> -R "$OWNER/$REPO" --merge --delete-branch=false
```

After each merge the default branch advances, so a sibling that was `MERGEABLE` can flip. Re-read before the next one:

```bash
gh pr view <next> -R "$OWNER/$REPO" --json mergeable,mergeStateStatus
```

When it reports conflicts:

```bash
cd "$WORKTREE_FOR_THAT_PR"
git merge origin/master --no-commit
# resolve changelog add/add by keeping BOTH sides, newest first
<project test command>            # the branch's own gate, again
git commit -m 'Merge master into <branch>' 
git push
sleep 5                            # GitHub caches mergeability briefly
gh pr merge <n> -R "$OWNER/$REPO" --merge --delete-branch=false
```

Do not push `--force` over a PR head someone else may have updated; `--force-with-lease`
only if you deliberately rebased, and say so.

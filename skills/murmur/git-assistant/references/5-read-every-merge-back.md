<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 5. Read every merge back

For each PR:

```bash
gh pr view <n> -R "$OWNER/$REPO" --json state,mergedAt,mergeCommit \
  --jq '"\(.state) \(.mergedAt) \((.mergeCommit.oid // "none")"'
```

`state: MERGED` plus a non-empty `mergeCommit.oid`. Then once at the end:

```bash
git fetch -q && git log -1 --format='%H %s' origin/master
```

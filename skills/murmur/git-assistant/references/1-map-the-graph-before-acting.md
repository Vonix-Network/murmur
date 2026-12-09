<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 1. Map the graph before acting

```bash
git -C "$REPO" fetch -q origin
gh pr list -R "$OWNER/$REPO" --state open \
  --json number,title,baseRefName,headRefName,mergeable,mergeStateStatus
```

Write down, per PR: base branch, head branch, and whether the base equals the default branch. Anything whose base is not the default is a **dependent** and will not ship on its own.

```text
#2  base=feat/discord-mcp   <- dependent (lineage not merged)
#3  base=master             <- independent
#1  base=master             <- independent
```

If a dependent has already merged into its lineage, the lineage itself is now an unmerged body of work. Count what is actually waiting:

```bash
git rev-list --count origin/master..origin/feat/discord-mcp   # 13 commits
```

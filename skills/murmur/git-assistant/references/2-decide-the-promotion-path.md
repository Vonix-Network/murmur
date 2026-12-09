<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 2. Decide the promotion path

| Condition | Action |
|---|---|
| `git merge-base --is-ancestor origin/default origin/lineage` succeeds AND `rev-list --count origin/lineage..origin/default` is 0 | Fast-forward the lineage into default (merge API or PR). No conflict possible. |
| Lineage and default have diverged | Real merge: check out the lineage, merge default into it, resolve, gate, then promote. |
| Default is ahead of lineage and no protection | Prefer merging default → lineage first, so the final promotion is a clean fast-forward. |

```bash
# fast-forward promotion with no PR
eval "$(gh api -X POST "repos/$OWNER/$REPO/merges" \
  -f base=master -f head=feat/discord-mcp \
  -f commit_message='Merge feat/discord-mcp: <one line>' \
  --jq 'to_entries|map("\(.key)=\(.value|@sh)")|join("\n")')"
echo "promoted: $sha"   # empty sha means 'already up to date'
```

Read the returned `sha`; an `already up to date` answer is not a promotion.

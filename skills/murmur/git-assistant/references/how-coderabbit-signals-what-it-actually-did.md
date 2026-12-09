<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## How CodeRabbit signals what it actually did

CodeRabbit posts results through three GitHub surfaces:

| Surface | What lives here | Endpoint |
|---|---|---|
| Issue comments (the PR comment thread) | Bot's status messages: "Review skipped", "Review limit reached", "Review finished" replies. **This is where the truth is.** | `gh api /repos/$O/R/issues/$N/comments` |
| Reviews (formal review submissions) | The bot's actual review verdict + summary. **Empty when no real review ran.** | `gh api /repos/$O/R/pulls/$N/reviews` |
| Review comments (inline diff comments) | Per-line findings. **Empty when no real review ran.** | `gh api /repos/$O/R/pulls/$N/comments` |

**Verification command (run after any "review" trigger):**

```bash
PR=1; OWNER_REPO=$(git remote get-url origin | sed -E 's|.*github\.com[:/]||; s|\.git$||')
echo "reviews=$(gh api /repos/$OWNER_REPO/pulls/$PR/reviews | jq length)"
echo "inline =$(gh api /repos/$OWNER_REPO/pulls/$PR/comments | jq length)"
echo "issues =$(gh api /repos/$OWNER_REPO/issues/$PR/comments | jq length)"
```

If `reviews=0` AND `inline=0` after CodeRabbit said "Review finished", the review was a no-op. Check the FIRST issue comment from `coderabbitai[bot]` for the real reason.

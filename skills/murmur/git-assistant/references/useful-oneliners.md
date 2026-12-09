<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Useful one-liners

```bash
# Did CodeRabbit actually review this PR?
gh api /repos/$OWNER_REPO/pulls/$PR/reviews | jq 'length'

# What did it find at the line level?
gh api /repos/$OWNER_REPO/pulls/$PR/comments | jq '.[] | {path, line, body: (.body | tostring | .[0:200])}'

# Show first bot comment in full (truth lives here)
gh api /repos/$OWNER_REPO/issues/$PR/comments | jq '.[0] | select(.user.login == "coderabbitai[bot]") | .body'

# Trigger a fresh full review
gh pr comment $PR --body "@coderabbitai full review"
```

# Conventional Commits Quick Reference

Format: `type(scope): description`

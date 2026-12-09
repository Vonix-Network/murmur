<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 5. Repository Settings

**With gh:**

Changing repository settings is an external effect. Draft these commands only; execution requires separate named owner authorization for the exact repository and setting in the strict posture.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh repo edit --description "Updated description" --visibility public
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh repo edit --enable-wiki=false --enable-issues=true
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh repo edit --default-branch main
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh repo edit --add-topic "machine-learning,python"
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh repo edit --enable-auto-merge
```

**REST fallback (default posture):**

```bash
curl -s -X PATCH \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO \
  -d '{
    "description": "Updated description",
    "has_wiki": false,
    "has_issues": true,
    "allow_auto_merge": true
  }'

# Update topics
curl -s -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.mercy-preview+json" \
  https://api.github.com/repos/$OWNER/$REPO/topics \
  -d '{"names": ["machine-learning", "python", "automation"]}'
```

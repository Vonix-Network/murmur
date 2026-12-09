<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 10. Gists

**With gh:**

Creating a gist is an external effect. Draft the command; the example below is **OWNER-AUTHORIZED ONLY** in the strict posture for the exact content and visibility.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh gist create script.py --public --desc "Useful script"
# Read-only inventory.
gh gist list
```

**REST fallback (default posture):**

```bash
# Create a gist
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/gists \
  -d '{
    "description": "Useful script",
    "public": true,
    "files": {
      "script.py": {"content": "print(\"hello\")"}
    }
  }'

# List your gists
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/gists \
  | python -c "
import sys, json
for g in json.load(sys.stdin):
    files = ', '.join(g['files'].keys())
    print(f\"  {g['id']}  {g['description'] or '(no desc)':40}  {files}\")"
```

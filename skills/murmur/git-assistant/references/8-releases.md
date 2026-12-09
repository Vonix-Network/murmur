<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 8. Releases

**With gh:**

Creating or changing a release is an external effect. The create commands below are **OWNER-AUTHORIZED EXAMPLES ONLY** in the strict posture and require separate named owner authorization for the exact repository and release. Listing and downloading remain read-only.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh release create v1.0.0 --title "v1.0.0" --generate-notes
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh release create v2.0.0-rc1 --draft --prerelease --generate-notes
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh release create v1.0.0 ./dist/binary --title "v1.0.0" --notes "Release notes"
# Read-only inventory/download.
gh release list
gh release download v1.0.0 --dir ./downloads
```

**REST fallback (default posture):**

```bash
# Create a release
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/releases \
  -d '{
    "tag_name": "v1.0.0",
    "name": "v1.0.0",
    "body": "## Changelog\n- Feature A\n- Bug fix B",
    "draft": false,
    "prerelease": false,
    "generate_release_notes": true
  }'

# List releases
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/releases \
  | python -c "
import sys, json
for r in json.load(sys.stdin):
    tag = r.get('tag_name', 'no tag')
    print(f\"  {tag:15}  {r['name']:30}  {'draft' if r['draft'] else 'published'}\")"

# Upload a release asset (binary file)
RELEASE_ID=<id_from_create_response>
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Content-Type: application/octet-stream" \
  "https://uploads.github.com/repos/$OWNER/$REPO/releases/$RELEASE_ID/assets?name=binary-amd64" \
  --data-binary @./dist/binary-amd64
```

<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Quick Reference Table

| Action | gh | default route (git + curl) |
|--------|-----|----------------------------|
| Clone | `gh repo clone o/r` | `git clone https://github.com/o/r.git` |
| Create repo | `gh repo create name --public` | `curl POST /user/repos` (owner-authorized) |
| Fork | `gh repo fork o/r --clone` | `curl POST /repos/o/r/forks` + `git clone` (owner-authorized) |
| Repo info | `gh repo view o/r` | `curl GET /repos/o/r` |
| Edit settings | `gh repo edit --...` | `curl PATCH /repos/o/r` (owner-authorized) |
| Create release | `gh release create v1.0` | `curl POST /repos/o/r/releases` (owner-authorized) |
| List workflows | `gh workflow list` | `curl GET /repos/o/r/actions/workflows` |
| Rerun CI | `gh run rerun ID` | `curl POST /repos/o/r/actions/runs/ID/rerun` (owner-authorized) |
| Set secret | `gh secret set KEY` | `curl PUT /repos/o/r/actions/secrets/KEY` (+ encryption; owner-only) |

<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 2. Creating Repositories

**With gh:**

The commands in this section are **OWNER-AUTHORIZED EXAMPLES ONLY** in the strict posture. Repository creation and `--push` require separate named owner authorization for the exact repository and target. Draft the command and metadata by default; do not execute without that authority.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
# Create a public repo and clone it
gh repo create my-new-project --public --clone

# OWNER-AUTHORIZED ONLY; do not execute as a default action.
# Private, with description and license
gh repo create my-new-project --private --description "A useful tool" --license MIT --clone

# OWNER-AUTHORIZED ONLY; do not execute as a default action.
# Under an organization
gh repo create my-org/my-new-project --public --clone

# OWNER-AUTHORIZED ONLY; do not execute as a default action.
# From existing local directory
cd /path/to/existing/project
gh repo create my-project --source . --public --push
```

**REST fallback (only under the default posture):**

```bash
# Create the remote repo via API
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/user/repos \
  -d '{
    "name": "my-new-project",
    "description": "A useful tool",
    "private": false,
    "auto_init": true,
    "license_template": "mit"
  }'

# Clone it
git clone https://github.com/$GH_USER/my-new-project.git
cd my-new-project

# -- OR -- push an existing local directory to the new repo
cd /path/to/existing/project
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/$GH_USER/my-new-project.git
git push -u origin main
```

To create under an organization (default posture):

```bash
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/orgs/my-org/repos \
  -d '{"name": "my-new-project", "private": false}'
```

### From a Template

**With gh:**

This is an **OWNER-AUTHORIZED EXAMPLE ONLY** in the strict posture. Draft it and do not execute without separate named owner authorization for the exact repository and target.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh repo create my-new-app --template owner/template-repo --public --clone
```

**REST fallback (default posture):**

```bash
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/owner/template-repo/generate \
  -d '{"owner": "'"$GH_USER"'", "name": "my-new-app", "private": false}'
```

### Publishing an existing local tree as a public repo

`gh repo create <owner>/<name> --source . --public --push` creates and pushes as one effect.
Complete this order before running it on a previously-private work tree — each step guards a
different failure:

1. **Read every shipped doc end to end** (README, CHANGELOG, docs destined for public eyes).
   Local authoring prose leaks operator context that a credential grep cannot catch: absolute
   paths under the workstation home, internal hostnames, server addresses, live-world
   coordinates.
2. **Secret/IP-scan every TRACKED file**, not the working directory — ignored files do not
   ship, and untracked build output must not be added to make them ship:
   `git grep -n -i -E "(password|token|secret|api[_-]?key|bearer|gho_|ghp_|sk-[a-zA-Z0-9]{8}|private-ip-or-host-patterns)" -- .`
3. **Complete the repo skeleton before first push:** a LICENSE file matching the code's
   declared license (GitHub detects the license from the file, not from repo metadata), a
   CHANGELOG when release history exists, and one README line per build property that points
   at a local sibling path (a pinned dependency jar, a vendored tool) telling outside builders
   where to place their own copy.
4. **Probe every candidate repo name** with `gh repo view <owner>/<name>` before choosing;
   creation against an occupied name fails mid-effect after the local setup already ran.
5. **Set repo-local git identity** to match the tree's existing commit authors (`git config
   user.name/user.email` inside the repo). A publish commit under a different identity on top
   of an accepted candidate misattributes the change.
6. **Keep publish commits additive.** If HEAD is an accepted or pinned candidate, add
   LICENSE/docs changes as a new commit; never amend, rebase, or squash — the accepted commit
   must stay reachable and byte-identical so the artifact trace survives publication.
7. **Read back as the public would.** `git ls-remote origin` HEAD must byte-match local;
   `gh repo view --json visibility` is authoritative, and unauthenticated fetches of the repo
   URL and raw files prove what an anonymous visitor actually sees. Grep those raw fetches for
   the scrubbed strings — confirmation comes from the public copy, not from local memory.

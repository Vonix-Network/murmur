<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 3. Forking Repositories

**With gh:**

Forking is an external effect. Draft the command; the example below is **OWNER-AUTHORIZED ONLY** for the exact source and destination in the strict posture.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default action.
gh repo fork owner/repo-name --clone
```

**REST fallback (default posture):**

```bash
# Create the fork via API
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/owner/repo-name/forks

# Wait a moment for GitHub to create it, then clone
sleep 3
git clone https://github.com/$GH_USER/repo-name.git
cd repo-name

# Add the original repo as "upstream" remote
git remote add upstream https://github.com/owner/repo-name.git
```

### Fork destination and attribution

Resolve whether the authenticated GitHub login is a user or an organization before selecting `--org`. `gh repo fork ... --org <login>` only accepts an organization; a user-owned fork must omit `--org` and can use `--fork-name <name>`. After a fork or push, verify both the parent relationship and the exact remote ref with authenticated `gh repo view` and `git ls-remote`. Preserve upstream license and attribution notices when renaming or porting a project.

```bash
# User-owned fork; OWNER-AUTHORIZED ONLY for the exact source and destination.
gh repo fork upstream-owner/upstream-repo --fork-name derived-name --clone --default-branch-only

# Organization-owned fork; OWNER-AUTHORIZED ONLY.
gh repo fork upstream-owner/upstream-repo --org organization-login --fork-name derived-name --clone
```

### Verify the intended target before reporting work

Use this before answering whether a fork, port, rebuild, or prior attempt was started.

1. Record the target tuple: requested repository/path, source upstream, target
   remote, implementation purpose, branch, and expected owner. Treat a
   reference checkout and an implementation target as separate rows.
2. Inspect the local identity without exposing credentials:

```bash
git remote -v
git branch --show-current
git rev-parse HEAD
git show -s --format='%H %s' HEAD
git worktree list --porcelain
```

Redact credential-bearing URL components before copying remote output into a
report.

3. Verify the GitHub object and its parent/source rather than inferring from
   its name:

```bash
TARGET='owner/repo'
gh api "repos/$TARGET" --jq '[.full_name, ("fork=" + (.fork|tostring)), ("parent=" + (.parent.full_name // "-")), ("source=" + (.source.full_name // "-")), ("default=" + .default_branch)] | @tsv'
```

4. Classify the artifact explicitly:
   - a clone of upstream = reference or working checkout;
   - `git worktree add` = another local branch workspace;
   - a branch on an existing repo = branch work, not a new fork;
   - a GitHub repository whose API object identifies the intended parent/source
     = the fork target.
5. Only report work as started for the requested target when its identity and
   a real commit, file, or branch on that target are verified. If the target
   is ambiguous, report `unverified` and name the closest artifacts without
   substituting them.

### Keeping a Fork in Sync

```bash
# Pure git — works everywhere
git fetch upstream
git checkout main
git merge upstream/main
# OWNER-AUTHORIZED ONLY in the strict posture; do not execute as a default action.
git push origin main
```

**With gh (shortcut):**

```bash
# OWNER-AUTHORIZED ONLY in the strict posture; do not execute as a default action.
gh repo sync $GH_USER/repo-name
```

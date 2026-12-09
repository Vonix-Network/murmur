---
name: vonix-dev-repo-backup
description: Bulk GitHub backup sweep for /root/DEV — scanning, creating private repos, handling worktrees, embedded repos, safe.directory, and what to skip.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-dev-repo-backup sha256:d4f12592a8dc59c3; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# Vonix DEV Repo Backup

Use this skill when asked to ensure all `/root/DEV` codebases have private GitHub repos, or when doing a pre-migration backup sweep.

## Framing: git as backup, not deployment

WeedMeister's stated framing: repos created in backup sweeps are **backup copies**, not deployment targets. Don't overthink naming, branch structure, or content. The goal is "everything meaningful is off this machine and on GitHub" before a migration.

- Commit everything including configs, planning docs, snapshot data
- Use `--private` on all repos unless the codebase is already public
- All repos go under the `Vonix-Network` org: `gh repo create Vonix-Network/<name> --private`

## Effects and owner authority

This is a candidate/draft backup runbook. Repository creation, initialization, commit, push, remote wiring, `safe.directory` mutation, and GitHub API actions are external effects. Hermes MUST NOT execute them unless a separate named owner authorization covers the exact tree, repository, and action. Without that authority, inspect metadata only and draft the required commands.

## Step 1 — Audit current state

```bash
cd /root/DEV
# Check real dirs (skip symlinks)
for dir in */; do
  dir="${dir%/}"
  [ -L "$dir" ] && continue
  if [ -d "$dir/.git" ]; then
    remote=$(git -C "$dir" remote get-url origin 2>/dev/null || echo "NO_REMOTE")
    echo "GIT $dir | $remote"
  else
    echo "NO_GIT: $dir"
  fi
done

# Check symlink targets separately
for link in AdminDashboard DiscordDashboard LandingSite TradingAgent VeltSupport Venary VonixInference; do
  target=$(readlink -f /root/DEV/$link 2>/dev/null)
  [ ! -e "$target" ] && echo "DEAD_LINK: $link -> $target" && continue
  remote=$(git -C "$target" remote get-url origin 2>/dev/null || echo "NO_GIT")
  echo "SYMLINK $link ($target) | $remote"
done
```

## Step 2 — Classify each dir

Before acting, classify:

| Class | Action |
|---|---|
| Has git + has remote | ✅ Already backed up — skip |
| Has git + NO_REMOTE | Create private repo + push |
| No git, has real source | `git init` + create private repo + push |
| Worktree (not standalone repo) | Push branch to parent's remote — don't create new repo |
| Not a codebase | Skip (see skip list below) |
| Dead symlink | Skip |

### Confirm GitHub existence before creating

```bash
gh api repos/Vonix-Network/<name> --jq '.full_name' 2>&1
# 404 = safe to create; result = wire remote and push instead
```

## Step 3 — Worktrees: push branch, not new repo

Worktree directories share history with a parent repo. Creating a new repo for them duplicates history and is wrong.

```bash
# Detect worktree
ls -la <dir>/.git  # if it's a FILE (not dir), it's a worktree
git -C <dir> rev-parse --git-common-dir  # shows parent .git path

# Push the branch to parent's remote instead
git -C <parent-repo> worktree list       # confirm relationship
git -C <parent-repo> push origin <branch>
```

Known worktrees in /root/DEV (as of 2026-07-21):
- `GeckoLib-Refined-1.19` → worktree of `GeckoLib-Refined`, push branch `1.19`
- `vonix-ai-ops-web-e` → worktree of `vonix-ai-ops-web`, branch `sprint/mcpanel-industrial-web-e`
- Various sprint worktrees under `vonix-ai-ops-control`, `vonix-ai-ops-infra`

## Step 4 — safe.directory for service-user-owned paths

Service-user-owned dirs (e.g. `/opt/veltsupport` owned by `veltsupport`) trigger git's dubious-ownership check:

```bash
git config --global --add safe.directory /opt/veltsupport
# Then proceed with git add / commit / push
```

## Step 5 — Embedded git repos (gitlinks)

Some dirs contain nested git repos (`workbench/`, `luckperms-work/`, `geckolib-refined-work/`). `git add -A` adds them as gitlinks (SHA pointers), NOT full content. This is acceptable for backup sweeps but means clones won't contain the nested content.

Document which dirs have gitlinks so future agents know. Don't attempt submodule conversion during a backup sweep — that changes scope.

## Step 6 — Create and push

Fastest pattern (does init + remote + push in one command):
```bash
cd <dir>
git init && git add -A && git commit -m 'backup: <description>' --author='Tecton Build <build@tecton.local>'
gh repo create Vonix-Network/<name> --private --source . --push
```

`--source . --push` wires the remote AND pushes in one shot — no separate `git remote add` + `git push` needed. This was the proven fast path in the 2026-07-21 sweep (16 repos in ~5 minutes).

For a dir that already has git but no remote:
```bash
gh repo create Vonix-Network/<name> --private --source <dir> --push
```

## Skip list

Only skip these — everything else gets backed up:

- Dead symlinks: `AdminDashboard` → `/var/www/VonixAdmin` (doesn't exist), `DiscordDashboard` → same
- Third-party clones inside workspace dirs: `review/LuckPerms`, `geckolib-refined-work/geckolib-1.18-upstream`

**Do NOT skip** dist dirs, staging servers, decomps, single-file tools, or old backups. Owner explicitly wants everything on GitHub as backup regardless of whether it's regenerable. Push them all as private repos — the goal is "nothing is lost if the server dies", not "only push real codebases". (Confirmed 2026-07-21.)

## Also back up non-DEV dirs

Backup sweeps should also cover:
- `/root/vonix-wiki/` — engineering KB (init git if needed, push as `vonix-wiki`)
- `/root/.hermes/` — skills, plugins, memories (copy to a temp dir excluding sessions/cache, push as `hermes-profile-backup`)
- `/root/*.md` — loose root docs (include in hermes-profile-backup under `root-docs/`)
- `/root/InitialPrompt.md` — migration handoff doc for new server agent

## Release-driven repos and jar delivery (backup/disaster recovery)

Release artifacts live in GitHub Releases alongside `SHA256SUMS`; pulling a jar from a release (`gh release download <tag>` then `sha256sum -c SHA256SUMS`) is the recovery path — no local build required. When a repo has no release for its accepted candidate, create one (a private repo's release stays private) with `gh release create <tag> <jars...> SHA256SUMS --notes-file ...` as part of the backup sweep; a GitHub release is part of backup, not publication.

When a user asks to deliver or audit 'the latest built version' of an accepted release, run a resource-map audit BEFORE packaging anything:

1. List every component and version the request implies (mods, web repos, dashboards), then `gh repo list <org>` and `git ls-remote https://github.com/<org>/<repo>` for each — cheap, pre-clone, and shows the default-branch head, all branches, and all tags without any local clone state interfering.
2. A GitHub release can exist while the default branch is behind it — release tooling pushes the tag from a candidate worktree and the master promotion never happened. Never treat 'has a release' as 'source is backed up': reconcile the tag against the default branch (fetch the tag and compare its peeled commit with the branch head, or `git merge-base --is-ancestor <branch> <tag>`).
3. When a release tag is absent from a local clone, fetch that tag from the remote and re-resolve it — the local clone can predate the release and know nothing of it.
4. Reconcile with default-branch fast-forwards where history allows; then `git ls-remote` to confirm. Branch protection may be enabled with zero required checks, so a rejected fast-forward means inspect protections — do not force-push to 'fix' it.
   The exact promotion push: `git push origin refs/heads/<release-branch>:refs/heads/master`. Do NOT write `git push origin <release-branch>` for this — when the local checkout sits on a differently named branch (or the branch is already pushed), git can answer 'Everything up-to-date' while master stays behind; the silent no-op looks like success because the push touched the release branch, not master. Always confirm with `git ls-remote origin refs/heads/master` showing the release commit before calling the repo current.
5. Never fast-forward from whichever local checkout happens to be open: a default-branch worktree can hold its own candidate branch with real divergent work. Trace the release commitment (candidate pin / acceptance record) to the exact commit, work from the worktree that carries it, and treat the tag containing that commit as the source of truth.
6. Uncommitted changes in a checked-out worktree belong to a different candidate: commit them to a new WIP branch, push it, then return to the pinned worktree. Never stash or rebase across candidate ownership inside a shared worktree tree.
7. A source-local-only repo (no GitHub remote) exists nowhere but the live disk: `gh repo create <org>/<name> --private`, push BOTH the release/candidate branch and master, and publish the accepted candidate's JARs + SHA256SUMS as a release so artifacts survive beyond this machine.
8. Add a `PACKAGES.md` to the primary repo (and mirror it into sibling repos with a one-line provenance note): package → repo → latest release → loader cells → which servers take which jar. Release notes must state which cells are 'retained release' vs 'non-release/experimental/WIP' — never stage WIP cells into a release, and never claim matrix parity with a mod family that ships fewer cells.

## Bring the tree up to date, then document it

Beyond "does a repo exist", the real question is whether the repo matches the live tree. A repo can exist, be wired as `origin`, and still be far behind the running code.

- Compare the live checkout's `HEAD` against every candidate remote branch before declaring anything backed up. On this fleet a live service checkout often carries its own branch (e.g. `canonical-live-<date>`) that is authored locally and never pushed, while the GitHub `main` is a stale pre-migration snapshot. "Has a remote" ≠ "is backed up".
- **A live tree can be dozens of files ahead of BOTH its remotes.** Diff `published-branch..HEAD` to size the gap before deciding. Do not assume the remote's default branch is current.
- Check the org for a *second* repo for the same project under a variant name before creating anything new; two repos for one project is a fork-the-lineage decision, not a backup sweep decision. Ask.
- Pushing to a **public** repo when the other remote for the same tree is **private** is a real exposure decision — surface it explicitly rather than following whichever remote is named `origin`.

## Documentation files the owner asks to include

When asked to add `AGENTS.md`, README, or install instructions "so we can reuse this", check the file's tracked status first — a doc present on disk may be gitignored (see the broad `**/AGENTS.md` / `**/CLAUDE.md` rules this fleet uses). Before committing any agent-policy doc:

- Run a credential scan over its bytes; these files are the most likely carrier of a copied-in example URI or a past incident log. Report structural shape only, never values.
- If a live-looking credential is found, stop and escalate — do not push, do not "quietly redact and continue" without telling the owner what was in there.
- Installation/reuse docs belong with the source, so a redacted `AGENTS.md` plus an operator/install doc is usually the right deliverable; leave a note for the owner that the docs were included and what was removed.

## Pushing from a shallow or grafted checkout (push rejected, object missing)

A push can be rejected with `remote: fatal: did not receive expected object <sha>` / `remote unpack failed: index-pack failed` even though the local tree is clean and `git fsck` passes. This is almost always a **shallow or otherwise incomplete local history**, not a broken repo.

- Diagnose with `git rev-parse --is-shallow-repository` and `git cat-file -t <missing-sha>`. The reported object is typically a *parent* commit the local checkout inherited as a graft and never received, so `--no-thin` and pack-size tweaks do not help — the object genuinely is not there.
- Evidence that a checkout is shallow in a way that will bite: a single-commit `git log`, and a recorded "base" commit SHA in the pin/evidence that `cat-file` cannot resolve. Do not assume a base you cannot resolve is present.
- Fix by re-creating the commit against a **complete** history rather than trying to deepen a broken one:
  1. Fresh clone of the true upstream into a scratch dir (`/tmp` on tmpfs — see the disk note below) at the base commit.
  2. Re-apply the reviewed change as a patch (`git -C <src> diff HEAD > f.patch`, then `git apply --check` → `git apply`).
  3. Commit, then confirm **`HEAD^{tree}` matches the reviewed candidate tree byte-for-byte**.
- If the pushed commit SHA differs from the reviewed SHA, say so explicitly and show that the *tree* is identical. Record it as a provenance note in the effect record — a silent SHA mismatch is indistinguishable from tampering later.

## Disk pressure while pushing

Root `/` on this fleet has been at 99% (sub-2GB free) for extended periods, and git's object writes fail on it with `unable to write loose object file: No space left on device` mid-push.

- Do clones, patches, and scratch work in `/tmp` (tmpfs, has its own headroom) rather than under `/root` or `/var`. Scratch work there does not consume root disk.
- A push failure caused by ENOSPC is an **environment** failure, not a candidate failure. Do not re-pin or re-review the candidate because of it — fix the space or move the operation, then retry the same pin.

## Pitfalls

- **Large files (>50MB):** GitHub warns but still accepts. VeltSupport had a 64MB zip — pushed fine. No LFS needed for backup-only repos.
- **Branch name mismatch:** `git init` defaults to `master`. Normalize with `git branch -m master main` before pushing if you want consistency.
- **`error: src refspec main does not match any`** — the initial commit wasn't made yet (empty repo). Run `git commit -m "Initial commit"` first.
- **`remote origin already exists`** on a worktree — the worktree already has the parent's origin wired. Don't re-add. Just push the branch directly.
- **`error: remote origin already exists`** on a fresh init — a previous failed attempt left a stale remote. Remove with `git remote remove origin` then re-add.
- **Operator homes vs `/root/DEV`:** This skill is for the **agent** tree under `/root/DEV`. Operator workspaces live on VonixStorage (`/mnt/vonix-storage/homes/<user>/DEV`, often symlinked as `/home/<user>/DEV`). Use skill **`vonix-operator-dev-homes`** for placement, chown of tree+`.git`, NFS-safe smoke, and dubious-ownership repair. Do not treat `/root/DEV` as an operator home.

## Known DEV inventory (2026-07-21)

See `references/dev-repo-inventory.md` for the full table of all dirs, their remotes, and classification.

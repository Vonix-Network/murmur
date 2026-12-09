---
name: publish-private-repo-with-secret-audit
description: Safely publish a local project to a private GitHub repo with a thorough pre-push secret audit. Prevents committing API keys, env files, DB files, runtime state.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: github
---

<!-- provenance: hermes-oro:github/publish-private-repo-with-secret-audit sha256:cdf0c22e395c556a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# Publish a private GitHub repo safely

Per operator policy (Vonix host `servercheap`, `/var/www/VenaryService/AGENTS.md`), **no secret may appear in transcripts, ever**. That extends to git history — once pushed, it's persisted publicly to anyone with repo access and effectively unrecoverable. Always audit before pushing, especially the very first commit.

## Effects and owner authority

This is a candidate/draft audit runbook. Initializing repositories, committing, pushing, creating private repositories, and publishing or deleting repositories are external effects. Hermes MUST NOT execute them unless a separate named owner authorization covers the exact source tree, repository, and action. Without that authority, perform metadata-only inspection and draft the commands.

## Steps

**Run every `gh` and `git` command with the operator's real `HOME`.** A tool
sandbox may scope `HOME` to a scratch directory, in which case `gh` cannot see
`<real-home>/.config/gh/hosts.yml` and reports *"not logged in to any GitHub
hosts"* while `gh auth status` in the operator's own shell shows a valid session.
That is a scoped-`HOME` artefact, not an auth failure — do not send the operator
to re-authenticate. Check `echo $HOME` against `getent passwd <user> | cut -d: -f6`
and prefix `HOME=/home/<user>` when they differ.

### 1. Inventory candidates
- `gh repo list <ORG> --limit 200 --json name,visibility,url` — see what already exists.
- For each local path, check `git rev-parse --is-inside-work-tree` + `git remote get-url origin`. Skip if already published.
- Identify *sync targets* (e.g. directories populated by a sibling project's deploy script) — these do NOT get their own repo; their source-of-truth is the parent.

**Confirm the local repo is the lineage the remote should continue.** A repo with no remote may
not be unpublished work — it may be a *different generation* of a project that already has an
older public/private repo (a rewrite in another language, a fork, a superseded tree). Check
`pushed_at` and the language on the candidate remote before pushing: inheriting the old repo
means the new tree sits on unrelated history, and creating a sibling means two lineages. Report
which generation the remote holds and let the owner name the repo.

### 1b. Weigh the existing history before agreeing to publish it

`.git` size is not source size. A repo whose working tree is a few megabytes can carry
**tens of gigabytes** of committed build output, which no host will accept and no reviewer
wants to clone.

```bash
git count-objects -vH | grep size-pack
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' \
  | awk '$1=="blob" && $3>2000000' | sort -k3 -nr | head
```

The second command names the offenders. Compiled binaries under `target/`, `dist/`, or
`node_modules/` are the usual answer, and they were committed *before* any ignore rule existed,
so `.gitignore` cannot help — the blobs are already in history.

**Tracked runtime databases are worse than the size problem.** A local service routinely keeps
its SQLite files beside its source (`data/*.db`), and those can hold **password hashes, live
session tokens, and private messages**. Check the tracked set, then inspect *schema and counts
only* — never row values — to establish whether it is real user data:

```bash
git ls-files | grep -E '\.(db|sqlite3?)$'
python3 -c "import sqlite3;c=sqlite3.connect('<file>');\
print([r[0] for r in c.execute(\"select name from sqlite_master where type='table'\")])"
```

Table and column NAMES are enough to classify (`accounts`, `sessions`, `messages` = live user
state). Do not print rows, and treat the presence of the file as a finding regardless of size.

**Recovery that works, in order of preference:**

1. **Re-seed from the working tree** when history has nothing worth preserving (a short local
   lineage, or commits that never left the machine). `rsync -a --exclude=.git --exclude=target/
   --exclude='data/*.db*'` into a clean directory, `git init`, one import commit, then push. This
   discards the bad history entirely — the fastest correct outcome, and it cannot ship the blobs.
2. **Purge history** when the lineage matters (see `git-history-blob-purge`). Slower, and a
   force-push on a shared repo has its own blast radius.

Whichever route, verify **from the remote** afterwards, not from the local index:

```bash
gh api "repos/<ORG>/<repo>/git/trees/<branch>?recursive=1" --jq '[.tree[].path|select(test("\\.db"))]|length'  # must be 0
```

**Run `git gc` and re-measure after re-seeding.** The old objects stay until collected; a local
`.git` that is still gigabytes after the rewrite has not reclaimed anything and will confuse the
next session into thinking the repo is still dirty.

**No configured git identity means commits fail silently in the middle of a workflow.**
`git config user.name` / `user.email` are often absent on a fresh machine, and a `git commit`
failing on identity in a script that continues on to a push produces an empty remote branch —
which then reads as "the repo has no commits" rather than "the commit errored". Set the identity
before the first commit and confirm with `git log -1 --format='%an <%ae>'`.

### 2. Write a thorough `.gitignore` BEFORE `git init`
A bad `.gitignore` after init won't retroactively un-stage; secret-shaped files must be ignored from the very first `git add`. Always include:
- `.env`, `.env.*` (allow `.env.example` if it's a redacted template)
- Language-specific: `node_modules/`, `target/`, `.venv/`, `__pycache__/`, `.pytest_cache/`
- Build output: `dist/`, `build/`, `.astro/`
- Runtime state: `state/`, `logs/`, `*.db`, `*.sqlite*`
- Credentials: `*.pem`, `*.key`, `*.kdbx`, `*.pfx`, `*.p12`, `.pgpass`, `secret`, `**/secret`, `credentials`, `id_rsa*`
- Local AI-agent state: `.claude/`, `.playwright-mcp/`, `.vscode/`

**Anchor build and artifact directories with `**/`, not a leading slash.** A rule
written `/target/` or `/dist/` matches only the repository root. Cargo, npm and
Gradle are routinely run inside a package subdirectory during development, so
`crates/*/target/` and `apps/*/dist/` exist and are invisible to a root-anchored
pattern — a first `git add` then stages thousands of build files and hundreds of
megabytes. Write `**/target/`, `**/dist/`, `**/build/`.

### 3. Run the pre-push audit (script in this skill: `scripts/pre-push-audit.sh`)
Reports filenames and counts only — never matching content. Checks:
- Suspicious filenames in the staged set
- Known cloud/SaaS key prefixes (`sk-`, `ghp_`, `gho_`, `AKIA`, `AIza`, `hf_`, `xox*-`, `glpat-`, JWT `eyJ…`)
- Explicit assignments: `password=`, `api_key=`, `auth_token=`, etc.
- DB connection URIs (`postgres://`, `mongodb://`, etc.)
- Local `.env*` files present on disk — confirms each is NOT staged.

## Credential-safe audit boundary

The audit MUST emit filenames and counts only. Do not reveal matching lines or values, read `.env*`, credential stores, key files, or protected config, or print raw remotes. Classify hits from sanitized metadata and request owner review outside Hermes when content inspection is required.

### 4. Investigate any hits with metadata only

**OWNER-ONLY / OUTSIDE HERMES.** Hermes must not inspect matching content or execute line-dumping commands. Use filenames and counts only; the owner may inspect values through an approved local route.

Common false positives:
- `package-lock.json`, `Cargo.lock` — npm/cargo integrity hashes, not credentials. Exclude from scan.
- Minified JS/CSS, base64 inline fonts/images — high entropy but harmless. Exclude `dist/`, `**/*.svg`, font files.
- Comment dividers (`# ──────── market data`) — long unicode lines hit base64 regex. Visually verify.
- Variable assignments in code (`x = api_key`) — not a hard-coded secret, just a parameter capture.

### 5. Push

The commands below are an **OWNER-AUTHORIZED EXAMPLE ONLY** for a separately authorized exact source tree, repository, and push. Hermes MUST draft them and MUST NOT initialize, commit, create, or push by default.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
cd <path>
git init -q -b main
git add -A
# Final guards — BOTH are required. The count guard catches an ignore rule that
# failed silently; a path grep alone passes while 3000 build files are staged.
git diff --cached --name-only | wc -l
git diff --cached --name-only | grep -cE '/target/|/node_modules/|/dist/'
git diff --cached --name-only | grep -E '(^|/)(\.env$|\.env\.[^e]|state/|logs/|\.venv/|secret$|\.claude/|\.pytest_cache/|.*\.pem$|.*\.key$)' && echo '!! ABORT' || echo 'clean'
git -c user.name='<Org>' -c user.email='<email>' commit -q -m 'Initial import: <description>'
gh repo create <ORG>/<repo> --private --source . --remote origin --push
gh repo view <ORG>/<repo> --json name,visibility,url
```

### 6. Post-push audit
After an owner-authorized push, run the audit script again against the committed tree to verify. If anything sensitive slipped through, the owner must handle credential rotation and any history rewrite or repository recreation through a separately authorized external route.

## Pitfalls

- **Auto-redaction in the operator's terminal**: outputs may show `***` where the host strips API keys. This is the host doing its job, not a sign your audit caught it. Treat the redaction as a flag to look harder.
- **`.gitignore` doesn't retroactively un-track files already in the index**. If a project has an existing `.git` and the secret is already committed, you need history rewriting, not just ignoring.
- **Fixing a bad `.gitignore` after `git add`:** edit the pattern, then `git reset -q` and re-`git add -A`. `git rm -r --cached .` also works but leaves the old index entries in the staging diff, so the count you read afterwards is wrong. Always re-read the staged count after the fix rather than assuming the pattern took effect.
- **Verify the ignored set, not just the staged set.** `git check-ignore -v <path>` on a directory you expected to be excluded proves the pattern actually matches; an anchored `/foo/` silently not matching `a/b/foo/` is the commonest form of this mistake.
- **`.gitignore` written with CRLF** still works, but a file edited by two tools can end up with mixed line endings that make a later patch miss. Re-read the file before patching rather than assuming its exact bytes.
- **Sync targets** (e.g. `VonixAdmin`, `VonixDisAdmin` populated by `sync-from-venary.sh`): do NOT publish — creates two sources of truth.
- **Active branches not on `main`**: don't assume `main` is the default. Read `git rev-parse --abbrev-ref HEAD` first.
- **Existing private repos with the same name**: `gh repo create` fails. Check `gh repo view <org>/<name>` first.
- Per Vonix AGENTS.md: NEVER `cat` / read `.env*`, `data/config.json`, `*.pem`, `*.key`, etc. into the transcript even when auditing. Report filenames and counts only; do not use line-dump commands or value-redaction pipelines.

## Verification commands

These checks apply after an owner-authorized publication effect; they are not permission to publish.

- `gh repo view <ORG>/<repo> --json visibility` — confirm it's actually PRIVATE.
- `cd <path> && git log --oneline` — verify commit landed.
- Browse `https://github.com/<ORG>/<repo>` and spot-check the file tree.

<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Reference: Keeping a repo current — publish, then keep in sync

Repo drift is the default state. Measured case: a repo was current when pushed,
and 8 files were uncommitted minutes later while the deployed box ran the newer
code. "Keep repos up to date" is a standing expectation, so it must become a
STEP, not a habit.

### Currency is a different claim from publication

- **Published** — a repo exists and holds the code.
- **Current** — what the repo holds equals what actually runs.

A push satisfies the first. Only a content comparison satisfies the second. When
asked whether a repo is "up to date", do the comparison and report it; a
successful `git push` says nothing about currency.

Compare the files that constitute the service, by hash:

```bash
sha256sum path/to/module.py
ssh host 'sha256sum /deploy/path/to/module.py'
```

Also assert `git status --porcelain` is EMPTY before claiming currency — with
uncommitted changes the pushed commit is behind by definition.

### Automate it: a sync step, not a habit

A script that runs gates, audits, commits, pushes, and then verifies FROM THE
REMOTE:

1. Refuse to run on a merge or unresolved conflicts.
2. Support a `--check` mode that reports drift and exits non-zero, changing nothing.
3. Run the gate set — **a failing gate must BLOCK the push.**
4. Audit the exact staged set for secrets (filenames and counts only).
5. Commit and push only if something actually changed.
6. Verify: remote HEAD == local HEAD, visibility is correct, tree clean after.

```bash
LOCAL=$(git rev-parse HEAD | cut -c1-12)
# gh api is EVENTUALLY CONSISTENT: read immediately after a push it can return
# the PREVIOUS commit. Poll before failing, or the check reports "push did not
# land" for a push that landed.
for _ in 1 2 3 4 5 6; do
  REMOTE=$(gh api "repos/$ORG/$REPO/commits/main" --jq '.sha' | cut -c1-12)
  [ "$LOCAL" = "$REMOTE" ] && break
  sleep 3
done
[ "$LOCAL" = "$REMOTE" ] || fail "push did not land"
```

#### A "push did not land" failure is not proof the push failed

This check has already produced a FALSE FAILURE on a push that had landed. The
API read was stale, not the remote. Two rules follow:

- **Poll, do not single-read.** `gh api .../commits/<branch>` is eventually
  consistent; one read is not a verdict.
- **Never re-push blind on that verdict.** Verify independently before repeating a
  write — `git ls-remote origin HEAD` hits the ref directly and does not go through
  the same cache, and a second `gh api` after a few seconds should agree.

A sync script that cries wolf gets ignored or, worse, triggers a redundant
force-push on a repo that was already correct. When a tool reports a failure on an
operation you just watched succeed, suspect the CHECK before repeating the write,
and fix the check so the next session is not misled either.

### The trap: exit code 0 does not mean the test ran

Appending an assertion **after** `raise SystemExit(...)` makes it DEAD CODE. The
file still exits 0 and still prints its pass line, so a gate checking either one
reports a healthy test. A sync script written this way pushed a
deliberately-broken test file to a private repo.

Two guards are needed, and BOTH:

- **Integrity** — refuse to commit any test file with content after its final
  exit statement. Grep cannot detect dead code, but "nothing follows the exit" can:
  ```bash
  LAST=$(grep -nE '^[[:space:]]*(raise SystemExit|sys\.exit)' "$f" | tail -1 | cut -d: -f1)
  AFTER=$(tail -n "+$((LAST+1))" "$f" | grep -vE '^[[:space:]]*(#|$)' | head -1)
  [ -z "$AFTER" ] || fail "$f has dead code after its exit statement"
  ```
- **Output assertion** — require the gate's printed pass line AND the absence of
  FAIL rows, not just exit code 0.

#### Verifying an integrity guard is itself a trap

Python test files commonly end **without a trailing newline**. `printf '\n<code>' >> file`
then puts the appended code on the SAME line as the preceding text, so it does NOT
land after the exit statement and the file passes the guard — making the guard look
broken when the injection was. Always confirm the injection landed on its own line
(`tail -2 file`) before concluding a guard failed.

### `git reset --hard` silently destroys uncommitted work

A `--hard` rewind used to resolve a divergence wiped edits that had only been
written to disk. Commit or stash BEFORE any history operation, and re-verify the
files still exist afterwards — do not assume an earlier patch is still present.

### Rewriting a bad commit you just pushed

Safe when the commits are your own, minutes old, and unpulled:

```bash
git config user.name / user.email            # tag fails without an identity
git tag -f backup/pre-squash-$(date -u +%Y%m%dT%H%M%SZ)   # backup FIRST
git reset --soft <last-good-commit>
git add -A
git diff --cached --name-only                # confirm exactly what will land
git show :path/to/suspect                   # assert the defect is gone from the STAGED copy
git commit
git push --force-with-lease origin main
```

Use `--force-with-lease`, never bare `--force`. Then verify from the remote that
the defect is absent and the placeholder commits are gone from history.

Never rewrite history that others may have pulled, tags, or releases.

### Surveying many repos: report, do not push

A blanket "keep repos up to date" does NOT authorize pushing in-progress work. A
repo with dozens of dirty files and unpushed commits is ACTIVE WORK, not stale
drift; pushing publishes incomplete work. A DIVERGED repo needs care.

Survey read-only and report the lists separately:

```bash
git fetch -q origin
git rev-list --left-right --count origin/$(git rev-parse --abbrev-ref HEAD)...HEAD
# "<behind>\t<ahead>" — ahead>0 means unpushed
git status --porcelain | wc -l      # dirty file count
```

Classify as `in sync` / `AHEAD (unpushed)` / `BEHIND` / `DIVERGED` / `NO REMOTE`,
then act only on the repos you own the workstream for.

### Pre-push secret audit

Report **filenames, line numbers, and match length only** — never the matching
content. Never read an env file, key file, or credential store into a transcript,
even when auditing.

Patterns worth scanning: `sk-`, `ghp_`, `gho_`, `github_pat_`, `AKIA`, `AIza`,
`hf_`, `tvly-`, `xox*-`, `glpat-`, JWT (`eyJ….….…`), Discord-token shape
(`[A-Za-z0-9_-]{24,}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,}`), and
`(api_key|secret|token|password)\s*[:=]\s*["'][A-Za-z0-9_-]{25,}["']`.

**Expected false positive:** a security filter contains these patterns as
DETECTION regexes (`r"ghp_[A-Za-z0-9]{20,}"`). A hit there is the filter working.
Confirm by line number and short match length — a 4-char match on the literal
`ghp_` is the regex, not a credential.

Write `.gitignore` BEFORE `git init`; ignoring after init does not un-stage
anything. Exclude `node_modules/`, `__pycache__/`, `*.pyc`, runtime state, and
**historical test-run logs** — captured stdout from build rounds is not source and
hides the real files. Ship a `.env.example` documenting variable NAMES only.

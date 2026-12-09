<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## Code Review Summary

**Verdict: Changes Requested** (2 issues, 1 suggestion)

### 🔴 Critical
- **src/auth.py:45** — SQL injection vulnerability

### ⚠️ Warnings
- **src/models.py:23** — Plaintext password storage

### 💡 Suggestions
- **src/utils.py:8** — Duplicated logic, consider consolidating

### ✅ Looks Good
- Clean API design
- Good error handling in the middleware layer

---
*Reviewed by Hermes Agent*
EOF
)"
```

### Step 10: Clean up

```bash
git checkout main
git branch -D pr-$PR_NUMBER
```

### A failing third-party check is not automatically a code finding

Distinguish a real red check from a permanently-red app before blocking on it. Two cheap tests
settle it: **how long did it take to fail**, and **does it fail on commits that already merged**.

```bash
gh pr checks $PR_NUMBER                      # note the elapsed time column
gh pr checks <an-already-merged-PR>          # does the same check fail there too?
gh api repos/$OWNER/$REPO/branches/<default>/protection   # is it REQUIRED?
```

Measured: a review app failed in 1–3 s on **every** PR including three already merged, with no
config file in the repo and a login wall at its detail URL. A 3-second "fail" cannot have read
the diff. That is an unauthenticated app, not a defect — report it as an owner action
(reauthorize or remove the app) and proceed on the required checks.

**Read the check run's own output before calling a failure unexplained.** The reason is
usually recorded in the check run itself, so you can distinguish "billing/infra" from "found a
problem" without opening the app's UI:

```bash
gh api repos/$OWNER/$REPO/commits/<SHA>/check-runs \
  --jq '.check_runs[] | {name, conclusion, title: .output.title, summary: (.output.summary // "")}'
```

Measured: the failing check's summary read *"Review could not start because the account has
insufficient credits"* with title *"Insufficient credits to run review"* — a billing state, not
a finding, and a `MERGEABLE` PR was sitting behind it. Retry the same probe on the base branch's
head to confirm the check is globally red rather than red because of this diff.

**A `pass` from a free-tier review bot may mean it reviewed nothing.** Read what the bot
actually said in its PR comment before counting it as coverage: a plan-limited bot posts a
high-level summary and states that line-by-line review requires an upgrade, with zero
actionable comments. "CodeRabbit: pass, 0 comments" is not a review, and reporting it as one
overstates the gate. When every automated reviewer is either broken or summarising, say so
plainly and treat the diff as **human-reviewed only** — read it yourself rather than implying
coverage you did not have.

Conversely a real review finding takes minutes and names a file and line. If the detail URL
requires a login, say plainly that the content is unreadable rather than inferring a verdict
from the status.

Note also that branch-protection APIs return `403 Upgrade to GitHub Pro` on a private
free-tier repo — an absent protection answer is not "no checks are required". Fall back to
naming the checks that DID pass with their job URLs, and state which ones you treated as
required and why.

### A PR whose subject is a deployment record is a claim about LIVE state — verify it against the host

A docs-only PR ("record the current deployment state") is not exempt from review because it
changes no code. Its entire value and its entire risk are factual: every hash, PID, unit state
and version in it is a verifiable assertion about a machine you can read. Review it by
re-measuring, not by reading prose.

```bash
# every claim, checked on the host the PR describes
sha256sum /opt/<product>/bin/<binary>          # vs the hash the PR records
systemctl is-active <unit>; systemctl is-enabled <unit>
ps -o etime= -p $(systemctl show <unit> -p MainPID --value)
ss -tlnp | grep <port>                          # who actually owns the socket
```

- **Treat "an external writer replaced the binary" as a lead, not an explanation.** Someone
  did replace it; find out whether that writer was you, in an earlier turn, building from the
  wrong base. Measured: a record blamed an unknown external writer for a byte change that was
  our own stale-base deploy from an hour earlier, and the record was therefore hiding a real
  defect (a binary missing 64 merged commits) behind a story that closed the question.
- **A hash in a docs PR goes stale the moment anything is deployed.** Before merging, check
  whether the recorded hash still matches live; if a newer deploy happened, update the record
  in the same PR rather than merging a document that is already wrong.
- **Two units both reading `active` on one port is the defect pattern to hunt for.** When a
  record mentions a unit that was "started separately" or "stopped to restore the topology",
  confirm the topology is actually restored now — the wording often describes a fix that did
  not persist.
- **Correct the record in place, and say in the commit why.** Strip judgements like "external"
  and replace them with the mechanism plus the evidence (hashes, PIDs, timestamps), because a
  future session reads the record as ground truth and will not re-derive it.

When the review produces fixes to code (not just prose), the merge is only half the job for a
deployed product: rebuild from the MERGE COMMIT and prove the artifact reproduces byte-for-byte
before calling the deploy verified. A branch SHA that built is not the same ref as the squash
merge — rebuild `origin/<default>` after merging and compare against what is installed.

- **Approve** — no critical or warning-level issues, only minor suggestions or all clear
- **Request Changes** — any critical or warning-level issue that should be fixed before merge
- **Comment** — observations and suggestions, but nothing blocking (use when you're unsure or the PR is a draft)

### Rebasing a branch you are about to merge: resolve doc conflicts toward the FACTS, not the side

When your branch and the just-merged PR both edited the same record (a CHANGELOG line, a STATUS
section), the rebase conflicts on prose. Resolve by keeping whichever wording is **true**, then
merging in any fact the other side uniquely carried — never by picking `--ours`/`--theirs` for a
whole hunk:

```bash
grep -n '<<<<<<<\|=======\|>>>>>>>' STATUS.md CHANGELOG.md   # find every marker
git add STATUS.md CHANGELOG.md && GIT_EDITOR=true git rebase --continue
```

After resolving, **re-run the full gate suite at the new HEAD** — a rebase invalidates the
test binary you validated. Record the post-rebase SHA with the results; a green run against a
pre-rebase tree does not describe what will merge.

### Merging a reviewed series: the next PR goes conflicting, and the merged PR's own docs go false

Reviewing sibling PRs is not landing them. The moment one merges, every other open PR that
touched the same files becomes `CONFLICTING`, and the docs inside the PR you just merged start
describing a state that no longer exists.

- **Decide first whether merging IS an effect.** "Get those merged" is not automatically a
  deploy. Read the CI workflow for a deploy/rsync/ssh/systemd step before agreeing that a merge
  puts code on a host:

  ```bash
  grep -nE '^\s+- name:|run:|push:|branches:' .github/workflows/*.yml
  ```

  A workflow that runs fmt/clippy/tests/build/audit and nothing else means the default branch
  is not wired to production: merging is source integration with live behaviour unchanged,
  which is how you satisfy "get it going" without touching a running service. State that
  explicitly in the report — merge is not deploy, and deploy keeps its own authority.

- **Re-poll mergeability after each sibling merge; never trust the cached answer.** The API
  returns `UNKNOWN` while it recomputes, and can return the pre-merge `MERGEABLE` against a
  stale head. Probe locally instead of guessing:

  ```bash
  git fetch origin
  git merge-tree "$(git merge-base origin/master HEAD)" origin/master HEAD | grep -c '<<<<<<<'
  ```

  A non-zero count is a real conflict whatever the API says. Confirm the head SHA you probed is
  the head SHA the API reports.

- **Reconcile inside the author's branch by merging the base in, not by rewriting history.**
  `git merge origin/master --no-edit` preserves authorship and makes the resolution reviewable
  as a merge commit; a force-push rebase silently replaces their work. Push with
  `--force-with-lease` only once the merge commit exists and the tree is clean.

- **Additive doc conflicts: keep both sides, then order them.** Two "newest first" sections
  (CHANGELOG, STATUS) conflict as raw text while both are true. Keep both entries and put the
  more recently merged one on top — never resolve with `--ours`/`--theirs` for a whole hunk.

- **Update the statements the merge just falsified, in the same commit.** A PR that documents
  itself as "pending review, NOT merged, NOT deployed" becomes a false record the instant it
  merges. Rewrite those headings to the true state (`Merged as <sha>, NOT deployed`) and keep
  the not-deployed half honest. A later session reads these files as ground truth and will not
  re-derive them.

- **Record the findings you chose not to block on, in the repo, with their go-live status.**
  A review that lives only in chat is lost at the next context boundary, and "merged" quietly
  becomes "done". Write each deferred finding into the status document with (a) the mechanism,
  (b) that it was NOT fixed, and (c) whether it must be fixed **before** the product goes live.
  Where a knowingly-deferred defect survives merge, the source-merged versus production-live
  distinction is the whole point of the record — say which side of it each finding sits on.

- **Verify the merged result, not the branches that went into it.** A source file both PRs
  edited auto-merges silently, so neither branch's green run describes it. Fetch the merge
  commit and re-run the gates there, confirming each side's feature is still actually present
  by name rather than by subtraction:

  ```bash
  git clone -q --depth 1 <remote> /tmp/merged && cd /tmp/merged
  grep -c '<feature-a marker>' <file>; grep -c '<feature-b marker>' <file>
  ```

---

# Part B appendix — Review output template

Source: hermes-oro:github/github-code-review/references/review-output-template.md. The source's `# Review Output Template` title becomes the appendix title above and is kept verbatim as the first heading below; other headings are the source's own.

# Review Output Template

Use this as the structure for PR review summary comments. Copy and fill in the sections.

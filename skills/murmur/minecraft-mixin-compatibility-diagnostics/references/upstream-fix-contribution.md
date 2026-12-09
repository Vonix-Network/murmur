# Contributing a companion fix upstream

For when the owner elects the upstream route over shipping a companion jar. The order is fixed:
**PR first, issue second**, and the issue links the PR and says the PR already fixes it. Filing the
issue first invites duplicate reports and reads as a request for someone else to do the work.

## 1. Survey every cell before choosing a base

A Minecraft mod is rarely one branch. Expect a branch per game version and a separate repo per
loader family, with the same file present in all of them and only mapping/API drift between.

```bash
# every branch, and every sibling repo by the same org
git ls-remote --heads https://github.com/<org>/<Mod>.git
gh api 'users/<org>/repos?per_page=100&sort=updated' \
  --jq '.[] | "\(.name) | default=\(.default_branch) | pushed=\(.pushed_at)"'

# fetch the offending file from each candidate cell and hash it
for BR in 1.20.1 1.21.1 26.1.2 main; do
  gh api "repos/<org>/<Mod>/contents/<path>?ref=$BR" --jq .content | base64 -d > "cell-$BR.java"
done
sha256sum cell-*.java
```

Identical hashes mean the patch ports unchanged. Differing bodies mean you must read each one —
typically a mapping rename (`getState(random, pos)` vs `getState(level, random, pos)`, `Direction.Plane`
vs `Direction.Type`) with the defective expression unchanged. Report which cells carry the defect and
which you fixed; do not let the maintainer guess.

Path differs by cell too: a single-project branch uses `src/main/java/...`, a multiloader branch nests
the shared code under `common/src/main/java/...`.

## 2. Choose the base on activity and evidence

```bash
for BR in <candidates>; do
  gh api "repos/<org>/<Mod>/commits?sha=$BR&per_page=1" \
    --jq ".[0] | \"$BR  \(.sha[0:8])  \(.commit.author.date)  \(.commit.message|split(\"\n\")[0])\""
done
gh api "repos/<org>/<Mod>" --jq '{default_branch, pushed_at}'
```

The **default branch is not automatically the right base**. Prefer the newest active branch and the
line you actually verified the fix against. If the newest line has a divergent API, base on the cell
you tested, and say in the PR body why, plus that the fix ports to the other cells unchanged. Porting
a one-line guard to a newer multiloader structure is a larger change than a bugfix PR should carry.

Check for duplicates before writing anything:

```bash
gh api 'search/issues?q=repo:<org>/<Mod>+<distinctive-symbol>' --jq '.total_count, (.items[]? | "\(.number) [\(.state)] \(.title)")'
gh pr list --repo <org>/<Mod> --state open --limit 30
```

## 3. Build it in a clean clone, and keep the diff single-file

```bash
gh repo fork <org>/<Mod> --clone=false
```

**Sparse-checkout is a trade, not a default.** Repos carrying binary art under a `* text eol=lf`
`.gitattributes` rule dirty themselves on checkout (a `.aseprite`/`.psd` rewritten as text), which
blocks branch switching with "local changes would be overwritten". Sparse checkout avoids those files.

But a **multiloader Gradle build needs its project directories present**, and settings.gradle
evaluates every `include` before any task runs. A sparse set of only the source tree fails before
compiling anything:

```
Configuring project ':fabric' without an existing directory is not allowed.
```

and worse, `gradle/wrapper/gradle-wrapper.jar` is outside the source tree, so `sh ./gradlew` fails
with `Unable to access jarfile .../gradle-wrapper.jar`. If the project is multiloader, the first
compile attempt should be a **full checkout** (`git sparse-checkout disable`) — the checkout size is
cheap next to a 14-minute NeoForm decompile you cannot start.

Also note `gradlew` commonly loses its exec bit via sparse checkout, so invoke `sh ./gradlew`.

```bash
git clone --filter=blob:none --no-checkout https://github.com/<you>/<Mod>.git pr-work
cd pr-work
git config user.name "…"; git config user.email "…"
git sparse-checkout init --cone && git sparse-checkout set common/src gradle
# multiloader? prefer: git sparse-checkout disable
git checkout -B fix/<slug> origin/<base-branch>
git rev-parse HEAD          # must equal the pinned base commit
```

Edit with the project's own indentation (2-space is common in these mods; a 4-space hunk in a
2-space file is the first thing a reviewer rejects). Comment the *mechanism*, not the incident.

Build with the project's own wrapper before pushing — a maintainer should not be the first to
compile your branch. Two traps:

- **`gradle/gradle-daemon-jvm.properties` may pin a vendor you do not have** (`toolchainVendor=microsoft`).
  Gradle reads this before any `-P`/`-D` override, so CLI flags will not help. Remove the file
  **locally** to compile, then `git checkout --` it before committing. It must not appear in the diff.
- **Do not download a 200 MB vendor JDK for a compile check** if a local JDK of the right *version*
  exists; removing the criteria file lets Gradle auto-provision or use `JAVA_HOME`.

Then prove the diff is exactly what you intend:

```bash
git checkout -- gradle/gradle-daemon-jvm.properties   # if you touched it
git diff --name-only      # exactly one file
git diff                  # show the hunk in the PR description
git add <the one file> && git commit -F - <<'EOF'
…subject + why + evidence…
EOF
git push -u origin fix/<slug>
git ls-remote --heads origin fix/<slug>   # read back the remote sha
```

## 4. PR body shape that gets merged

- **What this fixes** — quote the offending expression and the vanilla guard that permits the bad
  state. Cite the vanilla method by name and show its condition; that is what convinces a maintainer
  the input is reachable rather than contrived.
- **Root cause** — state the mechanism as a numbered flow through the failing method, and say where
  the invalid value is *born*. If a guard already exists, say precisely what it protects and what it
  does not.
- **The change** — the minimal hunk, and a sentence on why this injection/guard point rather than
  another (e.g. why HEAD rather than a guard on the indexed call).
- **Behaviour** — explicit list of what is *not* changed.
- **Safety of the early exit** — when the fix returns early or abandons a pass, prove there is no
  partial state to unwind: name what has not been mutated yet, and show that consumers null-guard the
  fields the path leaves unset. This is the objection a maintainer will raise first.
- **Verification** — the two-run probe table with real output lines, plus the build result.
- **Scope** — name the sibling code you reviewed and deliberately excluded, and why it is not
  reachable. Offer it as a follow-up. A reviewer merges a one-file guard fast and a five-file sweep
  slowly.
- Any local-build workaround you had to apply, so CI surprises are pre-empted.

### Distinguish related issues from fixed ones

A bugfix PR usually references several open issues that merely *look* alike. Read the bodies and file
under two headings: ones this change addresses, and ones it does **not** — for each of the latter,
state the different origin and name what would actually fix it. Listing an unrelated issue as fixed by
a four-line guard invites the maintainer to check, find it doesn't, and distrust the whole PR.
"Related to #N" claims only shared symptom or mechanism; "fixes #N" asserts attribution you must be
able to defend line by line.

## 5. Issue body shape (opened second)

Open with one line stating it is already fixed by the PR, and that it is filed as a searchable
issue-and-fix record. Then: the crash signature (stack excerpt), root cause with the mechanism, the
reachability argument, the reproduction, the probe evidence, a link to the PR, the affected cells,
and the sibling-code observation. Leave it **open** — the PR closes it on merge, and a closed-without-
merge issue loses the record.

## 6. Verify both effects by reading them back

```bash
gh api repos/<org>/<Mod>/pulls/<n> \
  --jq '{number,state,base:.base.ref,head_sha:.head.sha,mergeable,mergeable_state,changed_files,additions,deletions}'
gh api repos/<org>/<Mod>/pulls/<n>/files --jq '.[] | "\(.filename) +\(.additions) -\(.deletions)"'
gh api repos/<org>/<Mod>/issues/<m> --jq '{number,state,body_has_pr_link:(.body|test("#<n>"))}'
```

Check the **file list**, not just the count. `changed_files` may legitimately be 2 when the fix needs
a named constant beside the call site — the real gate is that every changed path is one you intended
and can justify. A count check alone would have rejected a correct two-file hunk.

Do **not** read a non-`clean` `mergeable_state` as a build failure. Read `mergeable` (a boolean: can
the branch merge at all) plus the actual status contexts before calling it a blocker:

```bash
gh api repos/<org>/<Mod>/commits/<head_sha>/statuses --jq '.[] | {context,state,description}'
```

A lone `license/cla: pending` leaves the PR `mergeable: true, mergeable_state: unstable` — the diff
is fine and a human must sign something. Report that as an **owner action** with the exact link
(the check's `target_url`, typically a CLA-assistant URL), and say plainly that a legal agreement is
not something an agent can sign on the owner's behalf. Distinguish it from a real conflict
(`mergeable: false`) or a failing build.

**Signing is not sufficient — CLA tooling attributes a commit to an account by its AUTHOR EMAIL.**
If the commit's author email is not attached to the contributor's GitHub account, the check has
nobody to match, so the owner can sign repeatedly and `license/cla` stays `pending` forever. That
reads exactly like "the owner hasn't clicked yet" and will burn both parties' time. Always verify the
identity before reporting the CLA as an owner action:

```bash
git log -1 --format='author: %an <%ae>'          # what the PR actually claims
gh api user --jq '{login,id}'                     # the account it must resolve to
gh api "search/commits?q=author-email:<email>" --jq '{total:.total_count, logins:([.items[].author.login]|unique)}'
```

A `total_count` of 0 (or `logins` that do not include the contributor) means that email is
unattributable — re-author the commit with one that resolves to the account, then force-push with
`--force-with-lease` (the PR picks up the new head and keeps any signature already given; nothing
needs reopening). Two attributable choices: the owner's canonical committed email, or GitHub's
`<account-id>+<login>@users.noreply.github.com`, which is derivable from the numeric id and is
attributable without touching account settings. Ask the owner which they want rather than guessing —
an agent's own house identity email is almost never linked to their GitHub account.

Note the difference in how a check resolves: `search/commits` is a *public index* and can return
0 for a private-repo email that actually is linked, so treat a 0 as "verify with the owner", not as
proof. A positive hit (`logins` containing the account) is proof.

Record the PR number, head SHA, and base branch in the candidate's effects record, and state
explicitly that no deployment or publication of the companion jar occurred — the upstream route
supersedes that artifact, it does not accompany it.

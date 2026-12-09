---
name: parallel-multiwrite-server-edits
description: Use for parallel writers in one repo, or surveying a tree another agent edits.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/parallel-multiwrite-server-edits sha256:007048ae517c612e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Parallel multiwrite router

Use when 3+ write-capable workers will edit one backend/project tree and shared files or migration/registry touch-points could collide.

Also use when **another agent or session is already working in the tree you were asked to survey**
(or hand off). The read-only half of that case is `references/concurrent-agent-survey.md` —
load it before declaring anything absent from a shared tree.

## Non-negotiable contract

- Assign absolute file-path ownership, not vague module ownership. Each worker gets an explicit DO-NOT-TOUCH list and disjoint insertion anchor.
- Shared files are parent-owned or patch-only with unique surrounding context. Workers do not rewrite shared routers, middleware, registries, or migrations broadly.
- Workers create migration files but do not apply SQL/live schema changes. Parent integrates, validates, and runs the migration once under the correct app role.
- Preserve authorization/RLS/scope gates and post-write permissions. No credentials, protected data, service restarts, deployment, messaging, or publication by workers.
- Completion means artifact exists and is read back; worker “done” is a candidate claim.

## Wave contract

```text
FREEZE BASE/HEAD → ASSIGN PATHS/ANCHORS → DISPATCH CANDIDATES
→ CHECK EACH DIFF + SYNTAX/LINT/SQL → PARENT MERGE/REPAIR
→ FULL TEST MATRIX → ONE OWNER-AUTHORIZED EFFECT, IF ANY
```

Every brief must include exact files, forbidden files, auth scope, migration number, tests, and “do not restart service.” Parent owns shared-file integration and the final gate.

## Fan-in integration: what actually breaks

Workers each gate honestly at their own pin and the *merged* tree is still wrong. Expect these five, in this order of likelihood:

1. **Cross-card doc drift.** Every published count (crates, routes, lines, tests, panels) is true at its author's pin and false after merging. Independent cards that each measured “51 routes” and “13 crates” are individually honest and collectively wrong. After merging, re-derive every number from the merged tree, and grep the docs and static site for the old figures rather than trusting the last card that touched them.
2. **Stale "not merged" sections.** A docs card that ships before the feature cards land will describe real merged code as an unmerged candidate. Search the merged tree for `not merged`, `candidate`, and branch names, and check each against `git merge-base --is-ancestor`.
3. **Cross-probe artifact collision.** Probes that write into one shared output dir fail on each other's files — a probe that writes a redeem body (which legitimately holds a token) makes a sibling probe's token scan report a leak. Run one output dir per probe; a failure that disappears under isolation is a harness collision, not a regression, and saying so beats "fixing" it.
4. **Stale browser/CDP sessions.** A headless Chromium left listening on the CDP port from an earlier card serves its cached stylesheet, so a correct CSS fix measures as unchanged. Use a fresh profile on an unused port. This silently produced a false "the fix did nothing" reading.
5. **Baseline measured on a dirty worktree.** A foundation doc's "baseline" metric may include the owner's uncommitted work, so it will not equal the base *commit*. State which artifact each number describes and derive the delta from the commit, or the delta looks wrong by exactly the size of the dirty delta.

Two more rules that paid for themselves:

- **Resolve a conflict per line-owner, not per side.** When two cards insert at the same anchor the union is right; when one card changed a signature another card's call predates, keep each owner's own lines (the new arm from its author, the new signature from its author). Taking either whole side compiles and silently drops someone's feature or authorization check.
- **Self-check the manifest.** Write a script that re-derives each load-bearing number from the tree and asserts the manifest's claim. It found two wrong claims in my own first draft (a leak-scan baseline quoted from a malformed query, and "no new socket" when two test-only ephemeral binds had been added). A gate you cannot re-derive is a gate you cannot trust.

## Branch and merge-queue mechanics

Fan-in failure is not only semantic — the git plumbing produces its own wrong-shaped results.

- **Cut candidate branches from `origin/<default>` in a fresh worktree, never from the local default branch.** The local default drifts: measured several dozen commits behind origin, so a diff taken against it carried another session's review churn and every count assertion calibrated on it was off by the missing base tools. `git rev-list --count HEAD..origin/<default>` before you start; `git worktree add ../wt -b feat/x origin/<default>` is the cheap fix. Verify the branch is really current with `git merge-base --is-ancestor origin/<default> HEAD`.
- **In a tree that was already dirty, commit only your hunks.** `git add -A` files someone else's uncommitted work under your feature's name. Derive a feature-only file by splicing your blocks onto the pristine `origin/<default>` copy, then diff the result against pristine and assert it contains exactly the hunks you expect — one insertion point plus one block, typically. More hunks than you wrote means you picked up drift.
- **Two features inserting into the same catalog or registry region cannot merge in any order.** The second goes `CONFLICTING` the moment the first lands. Do not hand-resolve interleaved markers into the middle of the other block. Extract each feature's additions from its own commit and re-insert at a stable anchor (the `];` that closes the vec, the `other => Err(unknown tool)` fallback arm), then re-derive the counts.
- **Extract the helpers too.** An arm range that runs "to the next arm" leaves behind the free functions those arms call (a JSON shaper, an error mapper, an input parser). The first compile after splicing then fails on unresolved symbols, not on logic — read that error class as a missing-extraction signal rather than editing the call sites.
- **Restore build-generated files before staging.** A `build.rs` that rewrites asset hashes dirties the tree after every build with files belonging to no one. `git checkout --` them before `git add` or they ride in as unrelated drift, and the candidate is no longer reviewable as a feature.
- **"Merged" is a remote readback.** A local commit, a local reconcile, or a green local build is not a merge. Read `gh pr view <n> --json state,mergeCommit` or `git ls-remote <remote> <ref>` before reporting it, then re-read the default branch. A reconcile done in a throwaway worktree is invisible to everyone — including the person waiting on it — until it is pushed.
- **Serialise the merge queue deliberately when two PRs overlap.** Merge one, immediately fetch, then reconcile the other onto the new head and re-run the full gate on the reconciled tree. A "both merged" report from two independently green branches is still a claim about a tree nobody built.

### Never assume the shell is still in the worktree you meant

A persistent terminal session keeps its working directory between calls, so a `cd` that did
not take — or that a later command reset — silently redirects the *next* command into a
different checkout. The failure is worse than a wrong-path error: `git checkout <ref> --
<files>` and `git worktree`-adjacent verbs operate on whatever repo contains the cwd, so the
command reports success while modifying the wrong branch's files.

Measured shape: a `cd /tmp/oro-design …` command whose `cd` did not carry, followed by
`git checkout <base> -- crates/...` and `git rm -r --ignore-unmatch <dir>`, which ran inside
a **different** feature worktree. Three of that branch's tracked files were overwritten
before the error surfaced, and restoring them from `HEAD` then dropped a module declaration
that had only existed in the working tree.

- **Pass `workdir=` on any command that mutates a tree**, rather than relying on an earlier
  `cd`. Treat the cwd as unknown at the start of every tool call that writes.
- **Echo `pwd` and the branch in the same command** as a destructive verb, or gate it:
  `test "$(git rev-parse --abbrev-ref HEAD)" = "<expected>" || exit 1`.
- **Prefer `git -C <path>`** for worktree-specific git operations; it cannot be defeated by a
  stale shell cwd.
- **After a mistaken multi-file restore, re-run the build, not just `git status`.** Restoring
  tracked files from `HEAD` reverts *all* of a file's differences, including declarations that
  were never committed — the tree is clean and the crate no longer compiles.

### A revert leaves the feature half-alive unless you withdraw every layer

Owner says "undo that" and the instinct is `git revert <merge>`. That restores the
source files it knows about and leaves everything that does not live in the diff
still running:

- **routes and a binary already deployed** — the old process keeps serving the
  withdrawn endpoints until it is replaced, so the surface is still live;
- **schema and rows** — tables created by the feature stay, and a later reader
  concludes the feature is half-installed rather than removed;
- **store/config keys, env vars appended by the deploy, nginx vhosts installed** —
  all outside git;
- **a client-cached bundle** — the UA still runs the withdrawn JS until the asset
  hash changes, so the "removed" UI keeps rendering.

Withdraw in layers, in this order, and prove each one:

```bash
# 1 source: revert, then confirm nothing still references the feature
git revert -n <merge> && grep -rn '<feature symbol>' --include=*.rs . | grep -v '^./target'
# 2 routes: the withdrawn paths must 404 on the PUBLIC edge, not just be unmounted
# 3 binary: build + install, then a marker check proves the symbol is gone
strings <deployed-bin> | grep -c '<feature symbol>'      # must be 0
# 4 edge: installed vhost matches the tracked file
# 5 data: say plainly what remains, and do not drop it without separate authority
```

State the residue in the report rather than implying a clean removal: an empty
table left behind is a fact the next session needs, and dropping it is a
destructive effect that needs its own authority. "Reverted" is a claim about
source; the effect is a claim about the running system.

## Route

- Existing audit rubric: `references/audit-rubric-template.md`.
- Surveying a tree another agent may be editing (worktrees, HEAD moving mid-session, "feature
does not exist" claims): `references/concurrent-agent-survey.md`.
- General multi-agent dispatch/acceptance: `delegating-parallel-builds`.
- High-risk or production work: load `evidence-gated-agent-orchestration` first.

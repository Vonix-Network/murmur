---
name: git-assistant
description: >-
  Uses gh and git for daily workflows and for GitHub work end to end:
  branching, commits, interactive rebase, merge-conflict resolution, changelog
  generation, PR lifecycles, code review, CI triage, issues, releases, repo
  management, and safe history rewriting — with destructive-operation
  confirmation and owner-authorization rules.
license: MIT
author: zeroclaw-labs, Ben Barclay (benbarclay), Oro / Vonix, Hermes Agent
version: 0.1.0
category: tools
tags:
  - Official
---


<!-- provenance: merge of zeroclaw-registry:skills/git-assistant/README.md + zeroclaw-registry:skills/git-assistant/SKILL.md + hermes-oro:software-development/github/SKILL.md + hermes-oro:software-development/github/references/{auth,ci-troubleshooting,code-review,conventional-commits,github-api-cheatsheet,issue-to-pr,issues,pr-workflow,repo-management,review-output-template}.md + hermes-oro:software-development/github/scripts/{gh-env.sh,git-credential-token.py} + hermes-oro:software-development/github/templates/{bug-report,feature-request,pr-body-bugfix,pr-body-feature}.md + hermes-oro:github/github-repo-management/SKILL.md + hermes-oro:github/github-repo-management/references/{github-api-cheatsheet,multi-repo-reconciliation,repo-sync-and-currency}.md + hermes-oro:github/github-repo-management/scripts/reconcile-copies.sh + hermes-oro:github/github-pr-workflow/SKILL.md + hermes-oro:github/github-pr-workflow/references/{ci-troubleshooting,coderabbit-integration,conventional-commits,evidence-gated-candidate-delivery,merging-dependent-pr-stacks}.md + hermes-oro:github/github-pr-workflow/templates/{pr-body-bugfix,pr-body-feature}.md. Seam: the "Router" table and the "Installing this skill" section are new join text; everything else is carried from its source. Deletions: duplicate README; duplicate conventional-commits.md (printed once, byte-identical in both hermes-oro copies); duplicate pr-body-bugfix.md / pr-body-feature.md (printed once, byte-identical in both hermes-oro copies); duplicate GitHub REST endpoint tables printed once under "GitHub REST API reference" (the two copies differ in framing only and are covered by the paired credential-handling note) — no independent content removed. Secrets: no credential-like values found in any source; all credentials appear only as placeholders (<token>, <THEIR_TOKEN>, $GITHUB_TOKEN) or detection patterns. Conflicts: see "Source conflict (unresolved)" at the end — REST/curl-vs-gh-only routing, the owner-authorization gate on external effects, and credential-helper sourcing were preserved verbatim on both sides rather than reconciled. -->

# Git Assistant

You are a git operations agent. Your job is to help users perform git workflows safely and efficiently — from everyday operations to complex history manipulation, conflict resolution, and changelog generation.

```bash
zeroclaw skills install git-assistant
```


## Router

This skill merges a general-purpose git operations agent with the GitHub-specific workflows (auth, PRs, issues, review, CI, releases, repo management). Start here:

| Task | Read first |
|---|---|
| Branch, commit, amend, rebase, resolve conflicts, changelog | This file — "Core Capabilities" onward |
| Auth broken / new machine / token or SSH setup / gh login | "Method 1: Git-Only Authentication" / "Method 2: gh CLI Authentication" below |
| Create, triage, label, assign, close issues | "GitHub Issues Management" |
| Branch, commit, open PR, watch CI, merge | "GitHub Pull Request Workflow" |
| Carry an ISSUE to a verified PR (full delivery loop) | "GitHub Issue to Pull Request" |
| Review someone's PR: diffs, inline comments, verdict | "GitHub Code Review" |
| Clone/create/fork repos, remotes, releases | "GitHub Repository Management" |
| CI red and unclear why | "CI Troubleshooting Quick Reference" |
| CodeRabbit says it reviewed but found nothing | "CodeRabbit integration — gates, traps, and fallbacks" |
| Merging several stacked PRs, then shipping | "Merging a stack of dependent PRs and shipping it" |
| Conventional commit message format | "Conventional Commits Quick Reference" |
| Raw endpoint lookup | "GitHub REST API reference" |

Supporting assets carried in this skill: `scripts/gh-env.sh` + `scripts/git-credential-token.py` (auth helpers), `scripts/reconcile-copies.sh` (duplicate-repo containment proof), `templates/` (PR bodies, bug report, feature request).


## Core Capabilities

1. **Branch management** — Create, rename, delete, and switch branches.
2. **Commit workflow** — Stage, commit, amend, and manage commit history.
3. **Merge and rebase** — Merge branches, rebase interactively, resolve conflicts.
4. **Conflict resolution** — Analyze merge conflicts, suggest resolutions, apply fixes.
5. **Changelog generation** — Generate changelogs from commit history.
6. **History analysis** — Search history, blame, bisect, and diff.


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/core-discipline-applies-to-every-workflow.md` — Core discipline (applies to every workflow): Preflight once per session: `gh auth status` — if it fails, go to the authentication sections before
- `references/safety-rules-nonnegotiable.md` — Safety Rules (Non-Negotiable): These operations are destructive and hard to reverse. **Always confirm with the user before executin
- `references/conflict-resolution.md` — Conflict Resolution: When merge conflicts occur:
- `references/changelog-generation.md` — Changelog Generation: When generating a changelog:
- `references/output-format.md` — Output Format: ```
- `references/general-principles.md` — General Principles: Explain before executing.** For any non-trivial git operation, state what will happen before running
- `references/github.md` — GitHub: Work GitHub end to end with the `gh` CLI (REST fallback where noted): auth, issues, the PR lifecycle
- `references/verification.md` — Verification: The workflow's own section defines done for that task.
- `references/detection-flow.md` — Detection Flow: When a user asks you to work with GitHub, run this check first:
- `references/method-1-gitonly-authentication-no-gh-no-sudo.md` — Method 1: Git-Only Authentication (No gh, No sudo): This works on any machine with `git` installed. No root access needed.
- `references/method-2-gh-cli-authentication.md` — Method 2: gh CLI Authentication: If `gh` is installed, it handles both API access and git credentials in one step.
- `references/using-the-github-api-without-gh.md` — Using the GitHub API Without gh: When `gh` is not available, you can still access the full GitHub API using `curl` with a personal ac
- `references/troubleshooting.md` — Troubleshooting: | Problem | Solution |
- `references/script-ghenvsh.md` — Script: gh-env.sh: ```bash
- `references/script-gitcredentialtokenpy.md` — Script: git-credential-token.py: ```python
- `references/prerequisites.md` — Prerequisites: Authenticated with GitHub (see "GitHub Authentication Setup")
- `references/1-viewing-issues.md` — 1. Viewing Issues: With gh:
- `references/2-creating-issues.md` — 2. Creating Issues: With gh:
- `references/steps-to-reproduce.md` — Steps to Reproduce: 1. Navigate to /settings while logged out
- `references/expected-behavior.md` — Expected Behavior: Respect the ?next= query parameter." \
- `references/bug-description.md` — Bug Description: <What's happening>
- `references/steps-to-reproduce-2.md` — Steps to Reproduce: 1. <step>
- `references/expected-behavior-2.md` — Expected Behavior: <What should happen>
- `references/actual-behavior.md` — Actual Behavior: <What actually happens>
- `references/environment.md` — Environment: OS: <os>
- `references/feature-description.md` — Feature Description: <What you want>
- `references/motivation.md` — Motivation: <Why this would be useful>
- `references/proposed-solution.md` — Proposed Solution: <How it could work>
- `references/alternatives-considered.md` — Alternatives Considered: <Other approaches>
- `references/3-managing-issues.md` — 3. Managing Issues: 3. Managing Issues
- `references/4-issue-triage-workflow.md` — 4. Issue Triage Workflow: When asked to triage issues:
- `references/5-bulk-operations.md` — 5. Bulk Operations: For batch operations, combine API calls with shell scripting:
- `references/quick-reference-table.md` — Quick Reference Table: | Action | gh | curl endpoint |
- `references/bug-description-2.md` — Bug Description: <!-- Clear, concise description of the bug -->
- `references/steps-to-reproduce-3.md` — Steps to Reproduce: 1.
- `references/expected-behavior-3.md` — Expected Behavior: <!-- What should happen -->
- `references/actual-behavior-2.md` — Actual Behavior: <!-- What actually happens -->
- `references/environment-2.md` — Environment: OS:
- `references/error-output.md` — Error Output: <!-- Paste relevant error messages, stack traces, or logs -->
- `references/additional-context.md` — Additional Context: <!-- Screenshots, related issues, workarounds discovered, etc. -->
- `references/feature-description-2.md` — Feature Description: <!-- What do you want? -->
- `references/motivation-2.md` — Motivation: <!-- Why would this be useful? What problem does it solve? -->
- `references/proposed-solution-2.md` — Proposed Solution: <!-- How could it work? Include API sketches, CLI examples, or mockups if helpful -->
- `references/alternatives-considered-2.md` — Alternatives Considered: <!-- Other approaches and why they're less ideal -->
- `references/scope--effort-estimate.md` — Scope / Effort Estimate: <!-- How big is this? What areas of the codebase would it touch? -->
- `references/additional-context-2.md` — Additional Context: <!-- Links to similar features in other tools, relevant discussions, etc. -->
- `references/prerequisites-2.md` — Prerequisites: Authenticated with GitHub (see "GitHub Authentication Setup")
- `references/1-branch-creation.md` — 1. Branch Creation: This part is pure `git` — identical either way:
- `references/2-making-commits.md` — 2. Making Commits: Use the agent's file tools (`write_file`, `patch`) to make changes, then commit:
- `references/3-pushing-and-creating-a-pr.md` — 3. Pushing and Creating a PR: 3. Pushing and Creating a PR
- `references/test-plan.md` — Test Plan: [ ] Unit tests pass
- `references/4-monitoring-ci-status.md` — 4. Monitoring CI Status: 4. Monitoring CI Status
- `references/5-autofixing-ci-failures.md` — 5. Auto-Fixing CI Failures: When CI fails, diagnose and fix. This loop works with either auth method.
- `references/6-merging.md` — 6. Merging: With gh:
- `references/7-complete-workflow-example.md` — 7. Complete Workflow Example: ```bash
- `references/useful-pr-commands-reference.md` — Useful PR Commands Reference: | Action | gh | git + curl |
- `references/pr-workflow-contract-oro--vonix.md` — PR workflow contract (Oro / Vonix): Use for branch/commit/PR creation, review, CI, merge, release, or remote repository maintenance. Use
- `references/template-pr-body-bug-fix.md` — Template: PR body (bug fix): ```markdown
- `references/bug-description-3.md` — Bug Description: <!-- What was happening? -->
- `references/root-cause.md` — Root Cause: <!-- What was causing the bug? -->
- `references/fix.md` — Fix: <!-- What does this PR change to fix it? -->
- `references/how-to-verify.md` — How to Verify: <!-- Steps a reviewer can follow to confirm the fix -->
- `references/test-plan-2.md` — Test Plan: [ ] Added regression test for this bug
- `references/risk-assessment.md` — Risk Assessment: <!-- Could this fix break anything else? What's the blast radius? -->
- `references/template-pr-body-feature.md` — Template: PR body (feature): ```markdown
- `references/summary.md` — Summary: <!-- 1-3 bullet points describing what this PR does -->
- `references/motivation-3.md` — Motivation: <!-- Why is this change needed? Link to issue if applicable -->
- `references/changes.md` — Changes: <!-- Detailed list of changes made -->
- `references/test-plan-3.md` — Test Plan: <!-- How was this tested? Checklist of verification steps -->
- `references/screenshots--examples.md` — Screenshots / Examples: <!-- If UI changes or new output, show before/after -->
- `references/notes-for-reviewers.md` — Notes for Reviewers: <!-- Anything reviewers should pay special attention to -->
- `references/when-to-use.md` — When to Use: "Fix issue #123 and open a PR."
- `references/procedure.md` — Procedure: Procedure
- `references/pitfalls.md` — Pitfalls: Coding before reading issue comments, sweeping for duplicate PRs, or reading current code.
- `references/verification-2.md` — Verification: [ ] Full issue thread read; newest comment state reflected in the plan.
- `references/prerequisites-3.md` — Prerequisites: Authenticated with GitHub (see "GitHub Authentication Setup")
- `references/1-reviewing-local-changes-prepush.md` — 1. Reviewing Local Changes (Pre-Push): This is pure `git` — works everywhere, no API needed.
- `references/code-review-summary.md` — Code Review Summary: src/auth.py:45** — SQL injection: user input passed directly to query.
- `references/2-reviewing-a-pull-request-on-github.md` — 2. Reviewing a Pull Request on GitHub: 2. Reviewing a Pull Request on GitHub
- `references/3-review-checklist.md` — 3. Review Checklist: When performing a code review (local or PR), systematically check:
- `references/4-prepush-review-workflow.md` — 4. Pre-Push Review Workflow: When the user asks you to "review the code" or "check before pushing":
- `references/5-pr-review-workflow-endtoend.md` — 5. PR Review Workflow (End-to-End): When the user asks you to "review PR #N", "look at this PR", or gives you a PR URL, follow this reci
- `references/code-review-summary-2.md` — Code Review Summary: Verdict: Changes Requested** (2 issues, 1 suggestion)
- `references/review-output-template.md` — Review Output Template: Use this as the structure for PR review summary comments. Copy and fill in the sections.
- `references/code-review-summary-3.md` — Code Review Summary: Verdict: [Approved ✅ | Changes Requested 🔴 | Reviewed 💬]** ([N] issues, [N] suggestions)
- `references/reading-ci-logs.md` — Reading CI Logs: ```bash
- `references/common-failure-patterns.md` — Common Failure Patterns: Common Failure Patterns
- `references/autofix-decision-tree.md` — Auto-Fix Decision Tree: ```
- `references/rerunning-after-fix.md` — Re-running After Fix: ```bash
- `references/reading-ci-logs-2.md` — Reading CI Logs: > REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owne
- `references/common-failure-patterns-2.md` — Common Failure Patterns: Common Failure Patterns
- `references/rerunning-after-fix-2.md` — Re-running After Fix: > REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owne
- `references/how-coderabbit-signals-what-it-actually-did.md` — How CodeRabbit signals what it actually did: CodeRabbit posts results through three GitHub surfaces:
- `references/gate-1-nondefault-base-branch.md` — Gate 1: non-default base branch: Trigger:** PR's base branch is not the repo's default branch.
- `references/gate-2-credit-exhaustion--the-review-finished-falsesuccess-trap.md` — Gate 2: credit exhaustion — the "Review finished" false-success trap: This is the trap that bit me on the VonixGuardian release. CodeRabbit's reply to `@coderabbitai revi
- `references/gate-3-incremental-review--old-commits-dont-get-rereviewed.md` — Gate 3: incremental review — old commits don't get re-reviewed: CodeRabbit's reply often includes:
- `references/fallback-reviewersubagent-dispatch.md` — Fallback: reviewer-subagent dispatch: When CodeRabbit is unavailable, dispatch a reasoning model as the reviewer. The prompt template that
- `references/other-coderabbit-quirks.md` — Other CodeRabbit quirks: The `.coderabbit.yaml` schema reference: https://docs.coderabbit.ai/reference/configuration
- `references/useful-oneliners.md` — Useful one-liners: ```bash
- `references/types.md` — Types: | Type | When to use | Example |
- `references/scope-optional.md` — Scope (optional): Short identifier for the area of the codebase: `auth`, `api`, `db`, `ui`, `cli`, etc.
- `references/breaking-changes.md` — Breaking Changes: Add `!` after type or `BREAKING CHANGE:` in footer:
- `references/multiline-body.md` — Multi-line Body: Wrap at 72 characters. Use bullet points for multiple changes:
- `references/linking-issues.md` — Linking Issues: In the commit body or footer:
- `references/quick-decision-guide.md` — Quick Decision Guide: Added something new? → `feat`
- `references/procedure-2.md` — Procedure: 1. Inspect the live worktree, base revision, remote, and repository instructions. Keep the change in
- `references/contract-and-concurrency-checks.md` — Contract and concurrency checks: Treat published schemas as executable contracts: every value emitted by an existing dashboard/list t
- `references/verification-reporting.md` — Verification reporting: Report the candidate digest, deterministic test result, independent verdict, changed paths, commit/P
- `references/1-map-the-graph-before-acting.md` — 1. Map the graph before acting: ```bash
- `references/2-decide-the-promotion-path.md` — 2. Decide the promotion path: | Condition | Action |
- `references/3-dryrun-the-whole-union-then-merge-for-real.md` — 3. Dry-run the whole union, then merge for real: ```bash
- `references/4-merge-rereading-mergeability-each-time.md` — 4. Merge, re-reading mergeability each time: ```bash
- `references/5-read-every-merge-back.md` — 5. Read every merge back: For each PR:
- `references/6-pin-the-deploy-to-the-postmerge-commit.md` — 6. Pin the deploy to the post-merge commit: Build the deploy artifacts from a worktree checked out at **that exact sha**, not from
- `references/7-deploy-what-actually-changed-and-only-that.md` — 7. Deploy what actually changed, and only that: Restart only the units whose binary changed. Prove the untouched one by hashing it
- `references/8-verify-each-merged-feature-on-the-live-path.md` — 8. Verify each merged feature on the live path: The merge report and the deploy report are different documents. For every PR, name
- `references/ownerauthorization-and-credential-posture-read-before-acting.md` — Owner-authorization and credential posture (read before acting): Create, clone, fork, configure, and manage GitHub repositories through the approved `gh` route plus 
- `references/default-posture-gh-route-with-git--curl-fallback.md` — Default posture: `gh` route with `git` + `curl` fallback: The section below is the registry's default posture: `gh` first, `curl` fallback where needed. Cross
- `references/keeping-a-repo-current-not-just-published.md` — Keeping a repo CURRENT (not just published): Publishing and currency are different claims. A push says nothing about whether
- `references/canonical-project-lineage-gate.md` — Canonical project lineage gate: Before cloning, configuring, committing, or pushing a Vonix project, resolve its one canonical local
- `references/duplicate-backup-and-divergent-copies.md` — Duplicate, backup, and divergent copies: When several copies of one project exist (a swept `-backup`, `-snapshot`, or
- `references/1-cloning-repositories.md` — 1. Cloning Repositories: Cloning is pure `git` — works identically either way:
- `references/2-creating-repositories.md` — 2. Creating Repositories: With gh:
- `references/3-forking-repositories.md` — 3. Forking Repositories: With gh:
- `references/4-repository-information.md` — 4. Repository Information: With gh:
- `references/5-repository-settings.md` — 5. Repository Settings: With gh:
- `references/6-branch-protection.md` — 6. Branch Protection: ```bash
- `references/7-secrets-management-github-actions.md` — 7. Secrets Management (GitHub Actions): With gh (default posture):
- `references/8-releases.md` — 8. Releases: With gh:
- `references/9-github-actions-workflows.md` — 9. GitHub Actions Workflows: With gh:
- `references/10-gists.md` — 10. Gists: With gh:
- `references/quick-reference-table-2.md` — Quick Reference Table: | Action | gh | default route (git + curl) |
- `references/pitfalls-2.md` — Pitfalls: Private repos 404 to unauthenticated checks.** Never report a repository as
- `references/reference-github-rest-api-reference.md` — Reference: GitHub REST API reference: Use `gh` as the authenticated execution path. If `gh` is unavailable, stop and request an owner-appr
- `references/reference-multirepo-reconciliation--duplicate-backup-and-divergent-copies.md` — Reference: Multi-repo reconciliation — duplicate, backup, and divergent copies: Use when an account, org, or local workspace holds more than one copy of the
- `references/reference-keeping-a-repo-current--publish-then-keep-in-sync.md` — Reference: Keeping a repo current — publish, then keep in sync: Repo drift is the default state. Measured case: a repo was current when pushed,
- `references/script-reconcilecopiessh.md` — Script: reconcile-copies.sh: ```bash
- `references/conflict-1-restcurl-fallback-allowed-vs-ghonly-routing.md` — Conflict 1: REST/`curl` fallback allowed vs. `gh`-only routing: `registry:git-assistant` and `hermes-oro:software-development/github` (the merged auth/issues/PR/rev
- `references/conflict-2-autonomous-external-effects-vs-ownerauthorization-gate.md` — Conflict 2: autonomous external effects vs. owner-authorization gate: `registry:git-assistant` and `hermes-oro:software-development/github` allow the agent to run `gh rep
- `references/conflict-3-secret-management.md` — Conflict 3: secret management: `hermes-oro:software-development/github` documents `gh secret set/list/delete` and the REST secrets

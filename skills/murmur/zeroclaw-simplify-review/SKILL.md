---
name: zeroclaw-simplify-review
description: >-
  Runs a ZeroClaw-specific simplify preflight plus a parallel four-reviewer cleanup pass for
  recent code changes, covering reuse, quality, efficiency, and altitude before commit, PR
  creation, or maintainer review.
license: MIT
author: zeroclaw-labs, Hermes Agent
version: 0.1.0
category: coding
tags:
  - Official
  - code-review
  - cleanup
  - refactor
  - delegation
  - subagent
  - parallel
  - simplify
---
<!-- provenance: luna-phase3 fix: restored zeroclaw-simplify-review README scope paragraph verbatim; corrected the earlier 'no body prose deleted' claim (README prose had been omitted). merge of zeroclaw-registry:skills/zeroclaw-simplify-review (README.md + SKILL.md) + hermes-default:software-development/simplify-code/SKILL.md; seam: one transition line before the README install/permission material and one before the Simplify Code section, plus the closing "Source conflict (unresolved)" section; deletions: duplicate README title heading "# zeroclaw-simplify-review" dropped (same h1 as the registry SKILL.md) and duplicate frontmatter merged into the block above; no body prose deleted -->


# ZeroClaw Simplify Review

Use this skill as a ZeroClaw-specific simplify preflight. It is not a replacement for a general code review skill. Use it before commit, before PR creation, during maintainer review, or when the user asks whether a ZeroClaw change can be simpler, better aligned with existing architecture, or safer against known project pitfalls.

For broad, repository-agnostic code review, use a general code review skill. This skill answers narrower ZeroClaw questions:

- Is the patch using existing ZeroClaw traits, helpers, factories, and crate boundaries?
- Is it avoiding known ZeroClaw failure modes?
- Is the implementation no more complex than the problem requires?
- Is it ready to enter the normal PR/review flow with less review churn?

The default mode is read-only. Do not edit files, post comments, add labels, submit reviews, or otherwise mutate project state unless the user explicitly asks for that action and confirms the specific scope.


## ZeroClaw preflight scope

ZeroClaw-specific simplify preflight for changes that are about to be committed, opened as a PR, or reviewed by maintainers. This is not a general replacement for `code-reviewer`; it is a narrower workflow for checking ZeroClaw architecture fit, known project pitfalls, and avoidable complexity.


## Example usage

Ask an agent to run `zeroclaw-simplify-review` before opening a ZeroClaw PR, or on a PR diff that needs a focused reuse, project-fit, and simplicity pass before the normal review flow.

The registry skill above is ZeroClaw-scoped; the following pass generalizes the same simplify discipline to any repository and adds parallel delegation.

# Simplify Code — Parallel Review & Cleanup

Review your recent code changes with four focused reviewers running in
parallel, aggregate their findings, and apply the fixes worth applying.

**This is a cleanup pass, not a bug hunt.** You are improving the quality of
code that already works — removing duplication, flattening needless
complexity, cutting waste, and deepening band-aid fixes. Do not go hunting
for correctness bugs here; that's what `requesting-code-review` is for.

**Core principle:** Four narrow reviewers beat one broad reviewer. Each one
deeply searches the codebase for a single class of problem — reuse, quality,
efficiency, altitude — without diluting its attention across all four. They
run concurrently, so you pay the latency of one review, not four.


## Source conflict (unresolved)

The two sources disagree on whether this skill mutates the tree by default. Both passages are kept verbatim:

- zeroclaw-registry:skills/zeroclaw-simplify-review/SKILL.md:
  > The default mode is read-only. Do not edit files, post comments, add labels, submit reviews, or otherwise mutate project state unless the user explicitly asks for that action and confirms the specific scope.

- hermes-default:software-development/simplify-code/SKILL.md:
  > 4. **Apply in risk-tier order:**
  >    - **SAFE first** (auto-apply): unused imports, commented-out code,
  >      pass-through wrappers, redundant type assertions. Run tests after.

Unresolved: whether the merged skill stops at findings (ZeroClaw default) or applies SAFE/CAREFUL fixes (Simplify Code flow). Flagged for the maintainer to decide; the seam text above does not pick a side.

## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/start.md` — Start: Identify the review target from the user's request, supplied diff, PR context, changed-file list, or
- `references/review-passes.md` — Review Passes: Run these three passes. If the runtime supports parallel subagents and the user has approved delegat
- `references/aggregation.md` — Aggregation: Merge and de-duplicate the pass results. Lead with findings, ordered by severity:
- `references/rules.md` — Rules: Read changed files and adjacent code before judging the patch.
- `references/permissions.md` — Permissions: `file_read`: reads repository instructions, changed files, nearby source code, and tests so the revi
- `references/when-to-use.md` — When to Use: Trigger this skill when the user says any of:
- `references/the-process.md` — The Process: The Process
- `references/pitfalls.md` — Pitfalls: Don't fan out wider than 4.** More reviewers means more cost and more
- `references/related.md` — Related: If your install has the `subagent-driven-development` skill (optional), it

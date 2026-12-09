---
name: code-reviewer
description: >-
  Reviews code changes, diffs, local pre-push work, and GitHub pull requests:
  catches bugs and security issues, checks style and test coverage, runs
  pre-commit verification gates with an independent reviewer and an auto-fix
  loop, and drafts prioritized, severity-tagged feedback with verdicts.
license: MIT
author: zeroclaw-labs (merged; see provenance)
version: 0.1.0
category: coding
tags:
  - Official
---


<!-- provenance: merge of zeroclaw-registry:skills/code-reviewer (+ its README) + hermes-oro:github/github-code-review + hermes-oro:github/github-code-review/references/review-output-template.md + hermes-oro:software-development/requesting-code-review (+ hermes-default copy of the same file, byte-identical); seam: the merge title/index lines, the "What each part of this skill is for", "How the parts fit: the review pipeline", "Source heading index", and "Duplicated content" seam sections are new join text, and each source is introduced by its own part heading plus a one-line seam sentence naming the source title that the part heading replaces (the four source `#` titles are kept verbatim as the first heading of their part); deletions: the zeroclaw-registry:skills/code-reviewer/README.md install stub is not reproduced as a heading/block (its command survives as the install line of the seam index); no other line of any source is dropped (inverse coverage check: 0 missing lines across all four sources); the six review-category lists appearing twice inside github-code-review itself (Review Criteria already covering Correctness/Security/Code Quality/Testing/Performance plus the near-identical Section 3 Review Checklist appended inside Step 7) were both kept verbatim — see "Duplicated content"; no two sources contradicted each other on behaviour, so no conflict section is needed; no credential-like values present in any source, so no redaction. -->

# Code Reviewer

Union skill: reviewing code for other authors and reviewing your own work before it lands. Source: zeroclaw-registry:code-reviewer (the review criteria, severity levels, density rules and review output format), hermes-oro:github/github-code-review (local pre-push review, GitHub PR review through `gh`, the review checklist and review-output template), and hermes-oro:software-development/requesting-code-review (the automated pre-commit verification pipeline with an independent reviewer and auto-fix loop).

What each part of this skill is for:

- **Reviewing someone else's change** (a local diff, a branch, or an open PR): use Part A (criteria, severity, output format, rules) and Part B (git/`gh` mechanics, PR workflow, check-run triage, merge follow-through).
- **Reviewing your own change before committing or pushing**: use Part A's criteria for judgement and Part C's automated pipeline (static security scan, baseline-aware gates, independent reviewer subagent, auto-fix loop).
- **Local pre-push review, no GitHub involved**: Part B Section 1 and Section 4.
- **Install via the ZeroClaw registry:** `zeroclaw skills install code-reviewer`.


## Workflow

1. **Read the full context.** Before reviewing a diff, read the surrounding code — the full file, related files, tests, and any linked issue or PR description. Understand the intent of the change, not just the lines that moved.
2. **Evaluate against criteria.** Check each area below in order of priority.
3. **Provide feedback.** Be specific, actionable, and respectful. Every comment should tell the author *what* to change and *why*.


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/source-heading-index.md` — Source heading index: The sources use overlapping headings; this index says which source each heading in the body below co
- `references/how-the-parts-fit-the-review-pipeline.md` — How the parts fit: the review pipeline: 1. Decide whose change it is. Other people's: Part A criteria + Part B mechanics. Your own: Part A c
- `references/duplicated-content.md` — Duplicated content: These repeat within or across sources and are kept verbatim rather than collapsed, so no rule differ
- `references/review-criteria-priority-order.md` — Review Criteria (Priority Order): Does the code do what it claims to do?
- `references/severity-levels.md` — Severity Levels: Tag every finding with a severity:
- `references/rules.md` — Rules: Be specific.** "This might have issues" is useless. "This SQL query interpolates user input on line 
- `references/output-format.md` — Output Format: ```
- `references/prerequisites.md` — Prerequisites: Authenticated with GitHub (see `github-auth` skill)
- `references/1-reviewing-local-changes-prepush.md` — 1. Reviewing Local Changes (Pre-Push): This is pure `git` — works everywhere, no API needed.
- `references/code-review-summary.md` — Code Review Summary: src/auth.py:45** — SQL injection: user input passed directly to query.
- `references/2-reviewing-a-pull-request-on-github.md` — 2. Reviewing a Pull Request on GitHub: Use only the approved `gh` route:
- `references/3-review-checklist.md` — 3. Review Checklist: When performing a code review (local or PR), systematically check:
- `references/4-prepush-review-workflow.md` — 4. Pre-Push Review Workflow: When the user asks you to "review the code" or "check before pushing":
- `references/5-pr-review-workflow-endtoend.md` — 5. PR Review Workflow (End-to-End): When the user asks you to "review PR #N", "look at this PR", or gives you a PR URL, follow this reci
- `references/code-review-summary-2.md` — Code Review Summary: Verdict: Changes Requested** (2 issues, 1 suggestion)
- `references/for-pr-summary-comment.md` — For PR Summary Comment: ```markdown
- `references/code-review-summary-3.md` — Code Review Summary: Verdict: [Approved ✅ | Changes Requested 🔴 | Reviewed 💬]** ([N] issues, [N] suggestions)
- `references/severity-guide.md` — Severity Guide: | Level | Icon | When to use | Blocks merge? |
- `references/verdict-decision.md` — Verdict Decision: Approved ✅** — Zero critical/warning items. Only suggestions or all clear.
- `references/for-inline-comments.md` — For Inline Comments: Prefix inline comments with the severity icon so they're scannable:
- `references/for-local-prepush-review.md` — For Local (Pre-Push) Review: When reviewing locally before push, use the same structure but present it as a message to the user i
- `references/when-to-use.md` — When to Use: After implementing a feature or bug fix, before `git commit` or `git push`
- `references/step-1--get-the-diff.md` — Step 1 — Get the diff: ```bash
- `references/step-2--static-security-scan.md` — Step 2 — Static security scan: Scan added lines only. Any match is a security concern fed into Step 5.
- `references/step-3--baseline-tests-and-linting.md` — Step 3 — Baseline tests and linting: Detect the project language and run the appropriate tools. Capture the failure
- `references/step-4--selfreview-checklist.md` — Step 4 — Self-review checklist: Quick scan before dispatching the reviewer:
- `references/step-5--independent-reviewer-subagent.md` — Step 5 — Independent reviewer subagent: Interactive sessions only.** In a one-shot run (`hermes chat -q`, `--oneshot`, a
- `references/step-6--evaluate-results.md` — Step 6 — Evaluate results: Combine results from Steps 2, 3, and 5.
- `references/step-7--autofix-loop.md` — Step 7 — Auto-fix loop: Maximum 2 fix-and-reverify cycles. Interactive sessions only (see Step 5).
- `references/step-8--commit.md` — Step 8 — Commit: If verification passed:
- `references/reference-common-patterns-to-flag.md` — Reference: Common Patterns to Flag: ```python
- `references/integration-with-other-skills.md` — Integration with Other Skills: subagent-driven-development:** Run this after EACH task as the quality gate.
- `references/pitfalls.md` — Pitfalls: Empty diff** — check `git status`, tell user nothing to verify

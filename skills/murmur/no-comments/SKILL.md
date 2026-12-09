---
name: no-comments
description: Use to review and delete comments that carry no information, on a diff or named files. Spawns an independent adversarial pass against a bundled briefing, then keeps only proven license, vendor-constraint, public-API, and issue-link exceptions.
license: MIT
author: Lauren Tan (pstack), ported by Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/no-comments sha256:24f9c116851ae05f; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# No comments

Review comments in a scoped diff and delete the ones that carry no information, keeping only
proven exceptions. Ported from pstack's `no-comments` (MIT, Copyright (c) 2026 Lauren Tan); the
persona briefing is bundled verbatim at `references/comment-sicko-briefing.md`.

## Scope

Use the caller's files or diff. Otherwise use the current diff against the base branch, default
`main`, including the working tree. Read it uncut: the `deslop` skill's
`references/read-the-diff.md` gives the range table and `scripts/save-diff.py` saves one patch per
changed file. Those files live in the `deslop` skill's directory, not this one.

## Steps

1. Take the adversarial review from an independent pass, not from the same read that wrote the
   comments. Dispatch one child with the goal "review the comments in <scope> against the
   bundled briefing; report only, change nothing" and pass the full contents of
   `references/comment-sicko-briefing.md` in its context, replacing the paths it names with this
   skill's real directory. Preserve the briefing's rules verbatim. Do not summarize the persona,
   and do not hand the child a pointer it cannot read. If delegation is unavailable, apply the
   briefing yourself in a separate pass, and say in the report that it was self-applied.
2. Inspect the report and diff. Reject application-code edits, scope escapes,
   exception-protected deletions, misstated `MUST KILL` reasons, and flags that treat kept
   intentional code as guilty. Do not restore those comments. A keep survives only with proof it
   is about something you cannot change. Audit missed scoped lint and TypeScript suppressions.
   Correctness or safety suppressions stay actionable `MUST KILL`s. Restore deletions only with
   exact exceptions and scoped proof. Before accepting thin `IMPORTANT` or `do not remove` kills
   or keeps, trace their symbol. If a kill is ambiguous, do not restore. If a keep is refuted or
   still ambiguous, delete it. Revert and rerun one rejected report with the failure named.
   Reject a second, report it open, and end this run as failed.
3. Fix trivial accepted flags directly by deleting a dead path, dropping a parameter, or using
   the real API. If any fix needs a shape, stop at a sketch and hand it to
   `deslop` skill's `references/refactoring-handoff.md` (in the `deslop` directory).
   Sketches shape; step 4 implements.
4. Implement the smallest root-cause fix in scope. Remove every named workaround. If the root
   cause is out of scope, land the smallest in-scope fix and report the rest open. Never bolt on
   symptom guards.
5. Constraint comments say `do not remove`, `do not change wording`, or `talk to X before
   changing`. Leave keeps about things you cannot change. Offer the cheapest in-scope type,
   runtime, test, or CI lint that would encode the constraint; get owner approval before
   encoding. Unattended runs need pre-approval. If approved, encode then delete. Otherwise
   delete, report the constraint open, and sketch the out-of-scope work.
6. Report the deletion count, restored comments, reruns, any shape sketch, fixes, encoding
   offers, encodings, unenforced constraints, and other open work.

## Pitfalls

- **The persona is deliberately harsh; the operator decides.** Step 2 is the leash: a plausible
  but unproven keep is deleted, and a real vendor or protocol constraint is never deleted.
- **Never let this skill touch application code.** It edits comments and reports refactor
  targets. A child that starts editing logic has left its contract; reject the report.
- **A suppression is not a comment to delete on sight.** Read the rule it suppresses first.
- **Owner-authored comments are not slop by default.** A correction or a stated preference in a
  comment is a constraint, not narration.

## Verification

- `references/comment-sicko-briefing.md` resolves and contains no paths outside this skill.
- The report names the scope, the deletion count, and each `MUST KILL` with one line of reason.
- Any code change made in step 4 is re-checked with the tests and type check `deslop` step 4
  requires.

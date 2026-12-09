---
name: deslop
description: Use before any commit to strip AI slop from a branch's diff without changing behavior. Covers /deslop, deslop it, clean the diff, strip the slop: narrating comments, impossible-state guards, dead compatibility paths, unrelated edits, one-caller wrappers, speculative abstractions, type-checker silencers, and flattenable nesting. Code only; unslop owns prose and no-comments owns comment review.
license: MIT
author: Lauren Tan (pstack), ported by Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/deslop sha256:7ed10016cb3c6afe; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Deslop

Clean AI slop out of the code a branch changed, and leave behavior unchanged. Use it before
every commit, and on `/deslop`, "deslop it", "clean the diff", or "strip the slop". It cleans
code only. The `unslop` skill owns prose and UI, and the `no-comments` skill owns the comment
review.

Ported from pstack's `deslop` (MIT, Copyright (c) 2026 Lauren Tan). Rule numbers, scope
sentences and carried-over phrases are attributed in `CREDITS.md` beside this file. Keep that
file with the skill.

## Scope

Use the caller's files or diff. Otherwise diff against the branch this one builds on, including
the working tree and untracked files (`git status --short`): the pull request's base when one is
open (`gh pr view <branch> -R <host>/<owner>/<repo> --json baseRefName`, with `<host>/<owner>/<repo>`
from origin's fetch URL), else the branch it was cut from (`git branch -vv` or
`git reflog show <branch>`), else `main`. On a stacked branch, `main` would pull the parent's
commits into the diff. Edit only inside the hunks the branch added or changed. Read whatever the
rules need to judge them: callers, types, existing helpers, and the rest of the file. Slop you
notice elsewhere goes in the report and stays untouched.

## Before each commit

Complete this check before every commit or amend by default, including test-only, failing-test,
fix-round, and WIP commits. A calling workflow can set a wider cadence, such as once before each
push. Then one pass covers every commit in that scope, and nothing in the scope is published
before the pass.

1. Read this whole file once per session before the first pass. A later pass in the same session
   needs no second read while the full text is still in context. A catalog entry, successful read
   command, partial read, or another agent's summary does not establish a complete read.
2. Identify the exact proposed commit, its parent, and its paths. Inspect every hunk, including
   staged content and new files. For an amend, include the existing commit's hunks as well as the
   staged changes. Apply the Process below to that scope. At the per-commit cadence, a branch-end
   pass does not cover earlier commits. At a wider cadence, inspect every hunk of every commit in
   the scope. No added comments does not exempt code from the other rules.
3. Keep evidence before the boundary the cadence sets. At the per-commit cadence the boundary is
   each commit. At a wider cadence it is publication, so earlier local commits in the scope are
   expected and are not a missed check. Record the parent, and a staged tree ID
   (`git write-tree`) or retained patch that identifies the reviewed content. Name cuts by rule ID
   and file. For no changes, explain why the applicable rules require no cuts, with concrete paths
   and relevant callers, types, or boundary constraints. A prose-only scope can return `no code`
   with the inspected paths. Saying "clean" alone is insufficient.
4. Record the verification commands and their observed results after cleanup, including reverted
   unsafe cuts and unresolved gaps. Preserve an intentionally failing test commit's expected
   failure and show that cleanup preserves it. If hooks or later edits change the reviewed
   content, review the changed content and refresh the evidence before the boundary. After
   compaction, reload this skill and re-establish the reviewed scope first.
5. Cross the boundary only after the pass and its evidence are complete: commit at the
   per-commit cadence, push or publish at a wider one. Afterward, compare the committed or
   published tree with the reviewed snapshot, then record its SHA. If they differ, report a
   missed check and hold acceptance. Review the changed content and make any authorized
   correction through a fresh pass. Retain the mismatch as history. A later review cannot prove
   an earlier pass at its own boundary. Return one evidence reference per checked scope to the
   parent. If a required read, review, or verification remains incomplete, hold the commit or the
   push and report the gap.

## Process

1. Read the diff per file, uncut — `references/read-the-diff.md` has the range table and
   `scripts/save-diff.py` saves one patch per changed file — and name the task each hunk serves. A
   hunk that serves none is rule 17.
2. Apply the rules below in order. Make the smallest edit. Delete before you rewrite.
3. Stop at a cut that needs a new shape, such as a type, a helper, or a state model. Flag it for
   the structural handoff in `references/refactoring-handoff.md`. Deslop never adds abstraction to
   remove slop.
4. Prove behavior unchanged on the real artifact. Run the tests the diff touches and the type
   check. A test that must change to pass means behavior changed. Revert that cut.
5. Hand what remains to the neighbors. A comment that rules 1 to 3 do not settle needs the
   `no-comments` review before you report. If its review changes code, run step 4 again. Then
   apply the `unslop` skill's copy rules to names, messages, and kept comments.
6. Report in the format below.

## Rules

Rule numbers are stable ids that other skills cite. A removed rule leaves a gap. Each rule names
the target, its tell, and the fix.

### Comments

1. **Narrating comments.** The comment restates the line below it or names a phase (`// increment
   count`, `// Phase 1: add cards`). Delete it.
2. **Commented-out code and removal markers.** Code behind comment markers, or a `// removed`
   note. Delete it.
3. **Keep list.** License headers. Non-obvious behavior forced by an external dependency,
   platform, vendor, or protocol you cannot reshape. `prettier-ignore`. Doc comments that define a
   public API contract. Issue or RFC links that explain a constraint code cannot express. A kept
   comment is still prose, so step 5 sends it to the copy rules.

### Guards

4. **Guard on an impossible state.** A null check on a value the types or the boundary never
   leave null, `instanceof` on an already narrowed type, a length check on a tuple, a default for
   an argument every caller passes. Delete it. Trust the type.
5. **Defensive wrapping on a trusted path.** A `try/catch` or a fallback around an internal call
   that cannot fail the way the handler expects, or a handler that swallows the error. Remove the
   wrapper, or let it throw. A silent fallback that hides an unclear invariant is rule 4, and the
   report names the invariant.
6. **Repeated validation.** A check that re-parses or re-validates data the boundary already
   parsed. Delete the inner copy.

A guard at a system boundary (user input, network, file, environment, external API) stays. A
guard a test demands stays, and the test is the proof.

### Dead paths

7. **Compatibility shims.** An old path kept beside the new one, an alias or re-export kept "for
   callers" with no caller, a deprecation notice for code this branch replaced. Delete a shim with
   no caller. When every caller sits inside the branch's hunks, migrate them and delete the shim in
   the same change. A shim with a caller outside those hunks stays, and the report names it,
   because migrating that caller would edit outside Scope.
8. **Unused parameters, exports, and flags.** A parameter nothing passes, an export nothing
   imports, an option with one value, a flag with one reachable branch, a branch marked temporary.
   Delete it.
9. **Debug residue.** Debug logs and prints, tagged or not, throwaway prototypes, variant
   switchers. Delete them.

A symbol on the package's public surface (an entry-point export, a documented API) stays even with
no caller in the repository, because its callers live outside it. Delete it only when the task
removes it from the public API. Otherwise list it under "Did not touch".

### Types

10. **Checker silencers.** A cast to `any` or `unknown`, an `as` assertion, or a suppression
    comment whose only job is to make the type checker pass. Fix the type or delete the cast.

### Shape

11. **One-caller wrappers.** A function, helper, or adapter with one caller that passes its
    arguments through. Inline it.
12. **Speculative generality.** An abstraction, parameter, hook, or seam with one implementation
    and no second use in the task. Inline it back until a real need shows.
13. **Re-implemented helpers.** Code that does what a helper in the codebase already does. Call
    the existing one.
14. **Nesting an early return flattens.** A guard clause whose body is the rest of the function.
    Return early and dedent.
15. **Copy-paste with variation.** The same shape twice inside the diff with small differences.
    Extract only when the codebase already names the shared shape. Otherwise three similar lines
    stay.
16. **Structure the diff cannot fix.** A new conditional bolted onto an unrelated flow, a one-off
    boolean or nullable mode, repeated conditionals on one shape. Flag it for
    `references/refactoring-handoff.md` under **model the domain**. Do not fix it here.

### Scope

17. **Unrelated edits.** Formatting churn, renames, import reorders, or syntax modernizing in code
    the task did not need to touch. Revert the hunks git can restore: those committed on the
    branch, and those you wrote this session. An uncommitted hunk you did not write stays, and the
    report names it, because reverting it would destroy work no commit holds.
    `git diff <base>...HEAD` shows the committed hunks and `git diff HEAD` the uncommitted ones.
    Revert hunk by hunk, never by restoring a whole file, so an uncommitted hunk in the same file
    survives. To revert a committed hunk, edit its lines back by hand, or reverse only that hunk
    taken from `git diff <base>...HEAD -- <file>`. Reversing that whole diff also undoes the
    file's task work, and `git diff <base> -- <file>` also carries the file's uncommitted hunks.
18. **A behavior change inside cleanup.** A hunk that changes what the code does under a cleanup
    label. Split it out and name it in the report.
19. **Style against the file.** A pattern the surrounding file does not use. Match the file.

## Report

One to three sentences, then:

- Counts by rule id, and the files touched.
- Hunks reverted under rule 17, and the uncommitted unrelated hunks left in place.
- Flags handed to the structural handoff (step 3, rule 16).
- The comments step 5 gave to `no-comments`, and what it did with each.
- A "Did not touch" list of slop outside the scope.
- The test and type-check commands with their results.

## Pitfalls

- **Scope is the diff, not the repository.** A whole-file rewrite to satisfy one rule breaks rule
  17 and destroys reviewable evidence. Cut hunks only.
- **A test edit is a behavior change.** Rule 4 of Process is the only proof that a cut is safe;
  nothing else substitutes for it.
- **Do not add a helper to remove a one-caller wrapper.** That trade is rule 12 in reverse.
- **A generated or vendored file is not yours to deslop.** Note it under "Did not touch".
- **Do not run this on a diff you did not read in full.** A truncated read is not a review.

## Verification

- `references/read-the-diff.md` and `references/refactoring-handoff.md` resolve.
- In a git repo with a change, `python3 scripts/save-diff.py` exits 0 and its last line reads
  `<n> rows saved, <k> not shown; covers staged, unstaged and untracked; index <file>`. Run it with
  no argument (or a range from the table in `references/read-the-diff.md`); it has no `--help` and
  rejects an unknown word with exit 2.
- On a real branch: the report names the reviewed parent and a staged tree ID, plus the exact test
  and type-check commands with observed results.

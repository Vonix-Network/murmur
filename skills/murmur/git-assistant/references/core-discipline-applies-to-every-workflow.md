<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Core discipline (applies to every workflow)

- Preflight once per session: `gh auth status` — if it fails, go to the authentication sections before anything else.
- Prefer `gh` over raw REST; drop to `gh api` only for endpoints the porcelain lacks (the cheatsheet lists them).
- Never report CI green without checking `gh pr checks` yourself; never claim merged without verifying `state,mergedAt`.
- Read full context before writing: `gh issue view --comments` / `gh pr view --comments` — decisions live in threads, not titles.
- Sweep for duplicates before creating anything: `gh pr list --search` / `gh issue list --search`.
- Establish the exact repository identity before counting work: requested target, source remote, target remote, local path, branch, and HEAD commit. Similar names, the same upstream, or a related feature do not prove that two forks are the same project.
- Separate a reference clone, comparison worktree, branch, and GitHub fork in both notes and reports; a baseline worktree is not the implementation fork, and a later feature fork is not evidence for an earlier integration target.
- For historical status claims, verify the exact target tuple with fresh Git and GitHub reads; if the target is not identified, report `unverified` instead of substituting the closest-looking repository.

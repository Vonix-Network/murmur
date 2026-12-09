<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Duplicate, backup, and divergent copies

When several copies of one project exist (a swept `-backup`, `-snapshot`, or
`-archive` repo alongside the clean-named one) and the owner wants the latest
version, **consolidate and drop the redundant copies** — do not preserve both or
graft histories unless a project provably cannot be consolidated. Verify remote
existence with the AUTHENTICATED `gh`, never `curl`: a private repo returns 404
and reads as a false "missing repository". Prove containment
(`git merge-base --is-ancestor`) before removing any copy. Latest-version detection, the
absolute-path fetch rule, unrelated-history handling, and the reporting shape are below.
Run `scripts/reconcile-copies.sh <keep-repo> <candidate-repo>` to prove
containment read-only before deleting any duplicate.

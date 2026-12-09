# Integration and collision gates

After workers return, inspect the live tree and candidate packets before merging. Check dirty-tree/base identity, path ownership, shared registries, config-record reload paths, runtime registration/activation, duplicate edits, generated files, changelog/release metadata, and sister-tree drift.

Integrate deterministically, then run fresh build/tests/parity checks from the parent lane. A source file that compiles but is not registered is a dormant candidate, not shipped behavior. A widened record whose reload constructor still uses the old shape is a silent-revert defect.

Detailed patterns: `references/wave-integration-hazards.md`, `references/multi-file-union-merge.md`, `references/review-loop-and-money-write-ordering.md`, and `references/lock-on-server-thread-anti-pattern.md`.

## Lane gates are not repo invariants

Each lane runs its own gates and each lane can be green while the **combined** tree violates a whole-repo invariant that no lane owned. Treat the repo-wide invariant checkers as an integration gate in their own right, not as something a lane's suite already covered.

Typical shape: lane A adds authenticated routes, lane B adds durability, both pass their own `cargo test -p <crate>` + clippy, and the merge makes a documentation checker fail because it recomputes the route count from the router source and compares it to text in the README. Neither lane touched the README, so neither lane's gates noticed.

1. **Re-run every repo-wide checker immediately after the merge commit, before declaring the integration done.** Anything that derives a value from source and compares it against prose, a manifest, a snapshot, a lockfile, or a schema is a merge-sensitive invariant. Run the whole documented checker set, plus a plain full-workspace test, on the merged tree.
2. **Expect a green-until-merged failure, and read it as an integration defect rather than a lane defect.** When such a checker fails after a merge, the fix belongs to the integration commit: update the prose/manifest to the newly true source value, in every place it is stated (README row, CHANGELOG line, marketing page, generated docs). Do not revert the lane's functional change to restore an old count, and do not disable the checker.
3. **Count claims drift in several places at once.** A route/endpoint/crate/test total is usually restated in more than one file. Grep the whole repo for the old number rather than patching the one file the checker named, or the next checker run fails on the copy you did not know about.
4. **A repo-wide checker's own self-test can break from the merge even when the checker is correct.** If the self-test mutates a document by searching for the *current* value computed from source, a lane that changed the source value silently changes what the self-test looks for, and it reports a missing-anchor error rather than a checker failure. Read a self-test failure as "the fixture's assumption moved", inspect the anchor, and fix the self-test to derive its anchor instead of hardcoding it.
5. **A pre-existing checker failure inherited by a lane is not a lane regression.** When a lane branches from a base that already fails a checker, that checker will still fail on the lane and on the merge. Identify it as inherited (check whether the base commit fails the same way) so it is not attributed to the newest lane and does not block progress — but do fix it at the integration point if the merge is where it becomes shipping-relevant.

## Lane evidence must not ship inside the artifact

A worker's `RESULT`/report file is verification evidence, not product content. Committing it into the directory that gets published or packaged means a working document with internal reasoning, residual limits, and unpublishable notes travels with the artifact. Keep lane reports under the coordination/evidence root, and if one was committed into a shippable path, remove it in a dedicated commit before any publish step, preserving a copy in the evidence root.

## Cherry-picking a lane range, not a lane head

When a lane produced several commits (fixes on top of its feature), cherry-pick the whole range `<base>..<lane-head>`, not the head commit alone, or the intermediate fixes are silently dropped. A `--no-commit` range pick can conflict on a non-product file that the integration branch deliberately does not carry (typically a lane report that lives in the shippable tree on the lane but was moved out on integration); resolve that one path deliberately by taking the lane's copy for the evidence root and leaving the product tree clean, rather than aborting the whole range.

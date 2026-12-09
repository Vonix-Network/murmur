<!-- part of the murmur merged skill 'zeroclaw-simplify-review' (cluster OC2); extracted verbatim from the merged body for on-demand loading -->

## Start

Identify the review target from the user's request, supplied diff, PR context, changed-file list, or specific file paths. Then read the ZeroClaw project instructions that are present in the working tree, especially:

1. `AGENTS.md`
2. `CONTRIBUTING.md`
3. `.github/pull_request_template.md`
4. `docs/book/src/contributing/pr-review-protocol.md`
5. `docs/book/src/maintainers/reviewer-playbook.md`

Only load the docs that exist and are relevant to the target. If the target is small, prefer the nearest source files, tests, and trait/factory wiring over broad documentation reads.

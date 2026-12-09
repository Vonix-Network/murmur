<!-- part of the murmur merged skill 'zeroclaw-simplify-review' (cluster OC2); extracted verbatim from the merged body for on-demand loading -->

## Aggregation

Merge and de-duplicate the pass results. Lead with findings, ordered by severity:

- **Blocker**: likely bug, security issue, data loss, incorrect public claim, or reviewer-blocking problem.
- **Important**: should be fixed before PR or merge when practical.
- **Suggestion**: optional simplification or polish.

Each finding should include a file and line reference when possible, the reason it matters, and a concrete fix direction. If no issues are found, say that clearly and list any remaining test or validation gaps.

# Exact-tree and lookup-performance review notes

Use this reference when reviewing an accepted multi-loader candidate or a claimed lookup-speed improvement.

## Candidate identity

Acceptance evidence is bound to the exact candidate source root, tree manifest, pin, and final artifact digest. Do not transfer evidence from a prepared candidate to a sibling dirty checkout merely because the version or branch name matches. Rehash the current tree and final artifacts, then inspect the current package contents.

For multi-loader artifacts, inspect each distributable JAR for every declared mixin config, refmap, nested dependency, and required class. A successful compile/build task is build evidence only; it does not prove packaging closure or runtime activation.

## Lookup performance

Trace the actual loader command path. Confirm whether ordinary lookup invokes `countVisible(...)` before page retrieval; changelog text, test summaries, and worker reports do not prove that a redundant count query was removed. Separate confirmed source facts (count/page sequence, indexes, permits, result caps) from unrun MySQL query plans, scans, and latency claims.

The performance candidate should preserve explicit `#count` semantics while avoiding a mandatory total count for ordinary page display, and must add matched database evidence for representative row volumes and permission-filtered/global queries.

<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Retrieving a worker's real handoff text

A completion summary in the live log is often **truncated** mid-sentence by the writer, so
pulling the last `status=completed` block can lose the `REMAINING`/`DECISIONS` fields you
actually need. Do not reconstruct from the fragment. The branch is the artifact: read the
pushed commit (`git show <sha>:path`), re-run the suite in a clean worktree of it, and treat
the summary as a pointer rather than a source. Where a field genuinely matters and is absent,
ask the child for it with `steer` before it stops rather than guessing.

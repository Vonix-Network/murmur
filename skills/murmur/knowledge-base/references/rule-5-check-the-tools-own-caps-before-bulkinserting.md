<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 5: check the tool's own caps before bulk-inserting

The retrieval tool may cap result rows (e.g. 500). If your insert pushes the count past the
cap the agent sees a silently truncated list. Choose the row set that keeps the count both
**accurate and under the cap**, and preserve the rest in the table but not public.
Distinguish *current* from *historical* rows rather than deleting them.

### The loader's corpus ceiling is a separate cap, and it truncates silently

A startup indexer's page ceiling is not the tool cap above, and it fails worse: it drops
whole subjects **by file order** and the readiness gate still prints PASS.

- **Grep for the literal before trusting the ceiling.** The same number is typically typed
  into several call sites (serve path, readiness gate, each bench mode). A cap expressed as
  repetition instead of one constant cannot be found by reading the config, so the number
  bounding a running bot is invisible from outside.
- **Fix it as one constant read by every call site**, and pin it with a **behavioural** test
  that builds a corpus larger than the old ceiling and requires all of it to be indexed.
  `assert!(CONST >= N)` can never fail on a compiled binary, so it proves nothing.
- **A truncating loader plus a tree larger than the cap is a silent data loss, not a
  performance setting.** After raising a cap, re-read the boot line's loaded-page count and
  compare it to the tree; the two numbers are the whole evidence.

# Durability Negative Evidence and Verifier Workspace Parity

Use this reference when accepting a candidate that changes a durable retry, quarantine, journal, or recovery path, or when the independent verifier runs in a temporary copy.

## Durable framed-journal review

Source inspection is not enough for a durability repair. Require deterministic tests for all of these cases:

1. **Partial frame write:** inject a short write followed by an I/O failure; verify the file returns to its exact pre-append length and no in-memory active entry is published.
2. **Rollback failure:** inject failure during truncation/rollback; verify the store becomes poisoned/disabled and every later append, success marker, and ACK fails closed.
3. **Post-failure recovery:** after a recoverable partial write, prove a later clean append can succeed and is readable after reopen. Do not confuse this with the poisoned-store case.
4. **Durability-marker safety:** prove no later `SINK_SUCCEEDED`/ACK can claim durable progress after an unrollbackable append failure.

Fault injection should be package-private and deterministic, scoped to tests, and placed at the channel/write or filesystem seam. Do not rely on changing a journal path into a directory mid-recovery as the only regression: that tests an environmental path error, not a torn-frame invariant.

## Temporary verifier workspaces

A read-only verifier may copy the candidate to a temporary workspace to protect the original tree. The copy must retain the exact pinned source identity and all acceptance-relevant supporting artifacts required by build-profile configuration. If configuration expects a prebuilt core artifact and the verifier excludes build outputs, seed the exact pinned supporting artifact by hash before rerunning the gate.

Record setup-induced failures separately from candidate failures. A temporary-copy bootstrap failure is not evidence that the source is broken, but it also is not a passing gate. Correct the workspace and rerun the affected gate; never silently count the original parent gate as independent evidence.

## Pin invalidation

Any source, test, documentation, generated artifact, or support-file change after a freeze invalidates the pin and all downstream gate/verifier evidence. Issue a successor pin, recompute the complete dirty-tree manifest, tracked-diff hash, and primary/supporting artifact hashes, then rerun the affected parent gates before fresh independent review.

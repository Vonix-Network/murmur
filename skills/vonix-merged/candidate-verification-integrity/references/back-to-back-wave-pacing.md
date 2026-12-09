# Back-to-back wave pacing

## Owner preference
When the owner explicitly authorizes planned feature waves to launch back-to-back, do not pause for interim confirmation between bounded waves. Continue from the accepted successor candidate into the next implementation wave and its fresh review.

## Safety invariant
Back-to-back pacing does not collapse evidence or authority boundaries:

- Every material edit creates a successor candidate and invalidates prior review/acceptance evidence.
- Run parent-owned deterministic gates after each wave and dispatch a fresh independent read-only review against the exact candidate.
- Preserve candidate-only worker/reviewer roles; neither self-report nor reviewer prose is acceptance.
- Keep final acceptance separate from deployment, restart, migration, publication, messaging, credential, billing, destructive, and other external-effect authority.
- Interrupt only for a real authority decision, material scope/risk change, unavailable required verifier, or unresolved deterministic blocker.

## Compact wave ledger
At each wave boundary record only: candidate path set/hash, changed paths, gates, independent verdict, residual blockers, and next wave scope. Do not carry stale predecessor hashes or reports into the next wave.
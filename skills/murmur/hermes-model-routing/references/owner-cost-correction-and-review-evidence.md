# Owner cost corrections and verifier evidence

Use this reference when an owner corrects model economics or when a routing-doctrine edit needs independent review.

## Cost correction protocol

1. Treat the owner's correction as the current decision, then locate every active duplicate or contrary cost/face claim.
2. Query a dated live provider catalog and record exact model IDs plus provider-exposed pricing fields in a sanitized artifact; never persist credential values.
3. State only what the fields prove. Do not invent units, universal multipliers, cache-adjusted cost, plan semantics, or realized billing.
4. Keep one authoritative current statement. Remove contradictory active rows or label retained material explicitly historical/non-authoritative.
5. Do not change runtime selectors merely because documentation was corrected; runtime changes require their own pin and authority.

## Review evidence gate

For R3 policy/documentation changes, freeze the exact candidate patch and hash. Parent deterministic checks must cover candidate hashes, pre-edit backups, patch identity, scope, and a stale-doctrine sweep. Then obtain separate Opus and Sol read-only reviews against the pinned candidate.

Count a review only when it has:

- candidate access or directly verifiable candidate-bound evidence;
- a final structured verdict (`accept`, `reject`, or `escalate`);
- no unresolved blocker;
- explicit confirmation of scope and forbidden-effect boundaries.

Metadata-only summaries, confidence, tool-call-like output without a final verdict, empty/truncated output, or an explicit statement that the reviewer cannot access the candidate are not independent verification. Record escalation and do not mark the candidate accepted. Parent deterministic PASS is useful evidence, but it cannot substitute for an independent verifier.

## Session-derived pitfall

A long diff embedded in a reviewer prompt can produce tool-call-like output, truncate before the verdict, or cause a provider error. Reduce the review packet to the exact frozen hash plus compact candidate excerpts/checklist where possible, but never omit candidate binding. If the reviewer cannot directly inspect the candidate, fail closed rather than treating the model's intended tool call as a review.

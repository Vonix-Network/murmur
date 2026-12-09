# Terra-only review and verifier recovery

Use this reference for the owner profile whose independent review route is Terra and whose SOL route is questions-only.

## Route contract

- Independent review: the current approved Terra route, with the live model/provider/client/sandbox/reasoning values read from routing configuration and recorded in the packet.
- SOL is not a verifier fallback. Historical SOL probes, reviews, or verdicts are superseded provenance and cannot authorize acceptance.
- Grok is implementation/candidate-only, never the independent verifier.

## Bounded review

1. Freeze the exact candidate, commit/tree, manifests, pin, and brief.
2. Run a fixed-marker Terra probe and verify the actual transcript header.
3. Use a compact brief naming only acceptance-critical files and parent-owned evidence; forbid broad repository/cache traversal, rebuilds, and candidate writes.
4. Require a durable exact-identity verdict with `ACCEPT`, `REJECT`, or `BLOCKED`, plus checks, findings, unavailable evidence, mutations, and effects.
5. On timeout, shell/prompt defect, sandbox failure, missing output, stale hash, or incomplete JSON, classify the attempt as `BLOCKED`; preserve the transcript and do not reinterpret it as a verdict.
6. Retry only after correcting the packet or route cause, with a versioned brief/output path and a fresh Terra probe. Do not change the candidate merely to recover a verifier failure.
7. Accept only after parent-owned gates and the exact Terra verdict independently reconcile to the same pin.

## Provenance

A successful route probe proves reachability only. A process exit code proves neither review completion nor acceptance. Superseded attempts remain referenced as provenance, but only the final exact Terra verdict may enter the acceptance ledger.
# Compact independent review after a rejected candidate

Use this reference when a material candidate was rejected or a broad independent review timed out before producing a complete verdict.

## Proven recovery pattern

1. Preserve the rejected candidate and all failed/partial verifier artifacts. Never repair the reviewed pin in place.
2. Ask the named verifier for a **read-only repair advisory** if useful. Scope it to diagnosis and recommended invariants; prohibit edits, builds, tests, commits, publication, and effects. Store it as advisory provenance, not acceptance evidence.
3. Dispatch a bounded implementation worker against a new successor pin. Give it exact allowed paths, forbidden effects, the advisory finding, negative-path requirements, and required tests.
4. Parent-rerun deterministic gates from the successor tree. Read back the actual root, branch/HEAD, changed paths, untracked paths, test/build logs, artifact classifier, artifact bytes, artifact SHA-256, and `git diff --check`.
5. If the verifier's broad packet times out without a structured verdict, preserve the transcript and `EXIT_CODE=124`/transport result as `BLOCKED_NO_VERDICT`. Check candidate immutability. If the session is ephemeral, a resume attempt may return no rollout; preserve that result and do not call it review evidence.
6. Send one fresh, compact, candidate-pinned review. The packet should contain:
   - candidate ID and canonical digest;
   - exact base commit/tree;
   - raw and canonical pin/manifest identity;
   - exact artifact path, size, and SHA-256;
   - parent-gate ledger path and SHA-256;
   - only the source files/regions needed for the rejected invariant;
   - explicit unavailable runtime/matrix gates;
   - one exact JSON output schema with `ACCEPT|REJECT|BLOCKED`.
7. Require the verifier to inspect only the listed paths and not rerun expensive gates when the parent ledger already proves them. This keeps the review independent while avoiding recursive repository scans and provider timeouts.
8. Accept only after the verifier returns a complete JSON object with matching candidate/artifact identity, expected model/provider/client/sandbox, `mutations=false`, no findings, and a fresh nonempty transcript hash.
9. Recompute candidate file hashes and artifact identity after the review, then write Hermes acceptance separately from owner effect authority. Record unavailable runtime evidence explicitly.

## NBT/container safety example

For opaque NBT or component payloads, genuine `null`/empty data must remain distinguishable from non-null data over the configured cap. Preserve oversized bytes long enough for the action boundary to reject them; reject both single and paired submissions before queue admission; and reject oversized bytes before decoder parsing or any plain-item fallback. Exact-cap data remains a positive boundary case. Tests should cover ordinary actions, paired actions, capture, persistence admission, rollback decode, null/empty behavior, and exact-cap behavior.

## Wrapper hygiene

A gate wrapper that invokes `JAVA_HOME=/path` as though it were a command has not run the intended gate. Record the wrapper defect separately, correct the invocation to `env JAVA_HOME=/path command`, and rerun the real command from the exact successor root. Do not label the wrapper's `127` as a code failure or carry it forward as a passing gate.

## Evidence boundaries

A successful worker exit, advisory recommendation, build artifact, or process status is not acceptance. Acceptance remains candidate-pinned, parent-gated, independently verified, and effect-separated. Runtime unavailable means no runtime or production-readiness claim; full-matrix unavailable means no full parity claim.

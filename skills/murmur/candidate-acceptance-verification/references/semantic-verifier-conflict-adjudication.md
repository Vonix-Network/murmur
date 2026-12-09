# Semantic verifier-conflict adjudication

Use this reference when an independent verifier reports a documentation or metadata defect based on a literal token, while another independent review or the owner’s exact requirement indicates the wording is semantically safe.

## Frozen-candidate procedure

1. Keep the exact candidate, artifact, pin, and manifest unchanged. A wording repair would create a successor pin and invalidate all downstream evidence.
2. Preserve both complete verifier reports. A structured `DEFECT_FOUND` is evidence of a finding, not permission to silently edit or ignore it; a timeout, partial output, or missing durable result remains **no verdict**.
3. Read the exact source sentence and surrounding scope. Classify whether it is an intent/attempt or user-mandated label, a measured numeric result, a guarantee or universal claim, or an ambiguous claim requiring repair/escalation.
4. Run a parent-owned semantic gate against the live frozen candidate. For performance copy, check exact phrase counts/locations, explicit no-matched-benchmark and no-guarantee disclaimers, forbidden measured/guaranteed patterns, and honest deferral of unimplemented families. Save the concrete result.
5. If disagreement remains, obtain a fresh independent review on the same pin using a compact bounded brief. For CLI reviewers, forbid unbounded dependency bytecode and full-log dumps; require JSON-only durable output with exact pin identity, per-check status, findings, blockers, `mutations_made:false`, and `effects:NOT_PERFORMED`. A clean route probe or transport exit is not a substantive verdict.
6. The parent may close a false positive only with a durable adjudication record that names the exact source locations, both verifier reports/routes, the semantic-gate output, the reason the finding is not a concrete defect, and the remaining authority boundary. Do not erase or overwrite the original finding.
7. Accept only when all concrete defects are closed, the fresh independent verdict is complete, the exact artifact/hash still matches, and unresolved blockers are empty. Keep publication/deployment/messaging as separate owner-authorized effects.

## Performance-copy example

The sentence `Attempt FPS Improvment With multiple dragons in view.` expresses an attempted target, not a measured FPS result, when the surrounding release text explicitly says no matched before/after benchmark exists and no universal FPS/MSPT/RAM/gameplay percentage is promised. Literal `FPS` matching alone is insufficient to reject it; reject actual numeric, measured, or guaranteed claims.

## Evidence record

Use a separate record such as `VERIFICATION-CONFLICT-ADJUDICATION.json` outside the candidate root. Include candidate/pin/artifact identity, verifier paths and route headers, the original finding, exact parent semantic checks, disposition, mutation status, and effect status. Do not add the adjudication file to the frozen source manifest unless the candidate itself changes.

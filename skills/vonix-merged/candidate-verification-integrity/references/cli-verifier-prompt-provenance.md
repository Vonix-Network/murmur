# CLI verifier prompt provenance and acceptance closure

Use this reference when a verifier brief is drafted, rewritten, or shown to the owner for comparison.

## Before dispatch

1. Freeze the candidate pin and do not edit the candidate while the brief is being prepared.
2. Read the live pin as JSON and generate a pointer/value/type table from the actual schema. Preserve nested paths exactly (`/candidate/*`, `/scope/*`, `/source_sha256`, and other declared pointers); never invent flattened aliases in the prompt.
3. Embed the exact pin ID/digest, candidate root, artifact path/hash, scoped file/hash manifest, required/forbidden archive entries, callback owner/method/descriptor/injection sites, dirty-tree policy, and route/effect boundary.
4. Validate every embedded prompt field against a real JSON pointer before dispatch. A missing or type-mismatched pointer is a brief defect and should block dispatch; it is not a candidate defect.
5. Save the exact pre-review brief as a durable file outside the candidate. Record its byte count and SHA-256. Do not reconstruct it from transcript prose.

## Brief rewrite review

When an owner asks how a delegation message should have been written, ask the same approved reviewer for a rewrite-only critique. Preserve both exact messages as separate files and record their byte counts and SHA-256 values. Compare structure, not just wording:

- route/model/provider proof versus prompt claims;
- frozen candidate identity and nested schema pointers;
- read-only/effect boundary;
- ordered checks and terminal `DEFECT_FOUND`/`EVIDENCE_BLOCKED`/`NOT_RUN` behavior;
- fixed JSON output schema with per-check statuses;
- recommendation vocabulary that cannot be confused with Hermes acceptance;
- explicit unavailable runtime evidence;
- no parent-report reuse, substitute evidence, broad exploration, writes, builds, launches, or retry loops.

A reviewer may recommend changes to the brief, but does not accept the candidate or authorize effects.

## Substantive review

1. Run a bounded non-sensitive route probe and read the transcript header for actual model/provider/sandbox metadata.
2. Dispatch one fresh substantive review against the unchanged pin using the corrected brief.
3. Read the exact durable JSON output and transcript header. Validate JSON shape, recommendation, pin ID/digest, artifact path/hash, model/provider, `mutations_made:false`, per-check statuses, blockers, findings, unavailable runtime evidence, and route/effects separation.
4. If the result is blocked because the prompt referenced the wrong schema, correct only the brief, keep the candidate/pin frozen, and rerun the same bounded route. Do not create a successor pin for a prompt-only correction.
5. A complete static recommendation is still not Hermes acceptance. Record acceptance in a separate ledger record and read back the record, ledger index, and handoff.
6. If the selected manager's project registry has no matching project, record `NONE_REGISTERED` and the continuity gap. Never invent a project profile or silently broaden the accepted scope.
7. Preserve unavailable runtime proof and owner effects as explicit residuals. Static acceptance does not authorize deployment, upload, restart, publication, production enablement, or messaging.

## Owner-facing reference delivery

When exact before/after briefs are requested, provide the durable files or exact paths plus hashes. Do not substitute a summary, reconstructed excerpt, or model self-report. Keep prompt artifacts outside the candidate scope unless the pin explicitly includes them.

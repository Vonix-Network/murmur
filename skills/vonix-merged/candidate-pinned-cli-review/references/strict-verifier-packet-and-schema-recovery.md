# Strict verifier packet and schema recovery

## Packet contract is evidence

For an independent candidate review, the verifier brief's output contract is part of the acceptance gate. Require the exact top-level field set, field names, value types, and allowed enum values. A semantically correct verdict with a malformed contract is not acceptance evidence.

In particular, if the brief requires `unavailable` as an array, reject a result using a near-match such as `unavailable_evidence`, `null`, or an omitted field. Do not silently normalize, reinterpret, or copy the malformed result into the accepted record.

## Corrected retry procedure

When the verifier result is otherwise useful but the defect is in the packet/contract rather than the candidate:

1. Preserve the original verdict and transcript unchanged as superseded provenance.
2. Verify the candidate source and evidence hashes are unchanged; classify candidate drift separately.
3. Write a versioned corrected brief and a unique output/transcript path.
4. Re-read the corrected brief and mechanically validate its required fields, exact candidate ID, paths, hashes, and no-secret policy.
5. Run a fresh route probe using the same model/provider/sandbox/reasoning settings.
6. Retry the independent review once, then parse the new output strictly.
7. Accept only the corrected verdict when its schema, exact candidate identity, findings, unavailable checks, mutation statement, and effects fields all pass validation.

Do not patch the old verdict in place or treat process exit 0 as a structured verdict. Keep the pre-repair result's digest in the acceptance record as provenance.

## Digest discipline

Compute every long hash mechanically from the authoritative file or ledger. Validate candidate files, manifests, parent gates, the review brief, and the final verifier result independently. When writing an acceptance record, recompute any referenced superseded-result hash instead of using a placeholder or abbreviated value.

## Scope boundary

An independent static acceptance does not prove runtime activation. Keep live service/Pterodactyl verification as `NOT_RUN` or a separately evidenced gate, and keep deployment/restart authority separate from candidate acceptance. A running service from a dirty editable checkout is not proof that the accepted candidate is loaded; record unrelated dirty paths before any restart.

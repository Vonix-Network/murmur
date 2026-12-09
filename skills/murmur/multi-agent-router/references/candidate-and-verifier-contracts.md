<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Candidate and verifier contracts

Workers may return only `candidate_complete`, `blocked`, `needs_escalation`, or `failed`. Candidate packets include pin/candidate digests, changed artifacts, requirement dispositions, exact commands/probes with targets/outcomes, artifact hashes, assumptions, unresolved items, side effects, and next action. Workers never emit `accepted`.

Independent verification requires a separate read-only execution, pinned candidate, predeclared check plan, fresh gates, forbidden-effect checks, and a recommendation of `static_evidence_complete|defect_found|evidence_blocked`. The verifier recommends; Hermes records acceptance. Acceptance never authorizes deploy, publish, message, destroy, credential changes, billing, migration, or production effects.

### Verifier CLI brief discipline

When writing a verifier prompt for `codex exec` or another CLI:

1. **Bind identity in the launcher and manifest.** The launcher selects the exact model/provider; the prompt reports observed immutable route metadata and never treats a model string or provider claim inside prose as proof. Embed the exact pin ID, candidate root, artifact path/hash, scoped paths/hashes, required archive entries, forbidden paths/entries, and exact target descriptors needed by the checks. Do not make the verifier infer missing acceptance inputs from parent reports.
2. **Use an ordered terminal check plan.** Run each named check at most once. A present mismatch is `defect_found`; missing, malformed, inaccessible, or unverifiable required evidence is `evidence_blocked`. On either terminal result, stop immediately and mark later checks `NOT_RUN`; never broaden the search or enter a retry loop.
3. **Separate recommendation from acceptance.** Avoid `ACCEPT`/`REJECT` labels when they could be confused with Hermes acceptance. Use recommendation-only vocabulary such as `STATIC_EVIDENCE_COMPLETE`, `DEFECT_FOUND`, and `EVIDENCE_BLOCKED`, and require an explicit route/effects field stating that Hermes acceptance and owner effect authority remain separate.
4. **Make the result machine-validatable.** Require JSON only, fixed keys, exact pin/artifact identity, `mutations_made:false`, per-check `{id,status,details}` entries, findings, blockers, unavailable runtime evidence, and route/effects separation. Do not request markdown plus JSON or allow extra keys when a parent parser depends on the result.
5. **Align the brief to the live schema.** If the pin stores fields under nested objects such as `candidate`, `scope`, and `source_sha256`, name the exact JSON pointers and require the verifier to validate those pointers. Never embed a flattened manifest while also requiring nonexistent top-level keys; the prompt, pin schema, and parser contract must describe the same structure.
6. **Bound cost and behavior.** Forbid builds, tests, launches, writes, production access, broad filesystem searches, substitute evidence, and parent-report reuse. State the first parse/identity gate and the exact stop behavior before asking for static review.

Done when: the brief is self-contained against the frozen manifest, every embedded field maps to a live pin JSON pointer, route identity is launcher-proven, every terminal state is machine-readable, and no verifier output can be mistaken for Hermes acceptance or owner authorization.

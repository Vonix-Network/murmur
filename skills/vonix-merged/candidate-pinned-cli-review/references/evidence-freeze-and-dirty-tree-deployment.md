# Evidence freeze and dirty-tree deployment

Use this reference for production-bound candidates whose verifier packet includes generated ledgers, manifests, artifacts, or a dirty live checkout.

## Freeze order

1. Create unique, versioned paths for the candidate manifest, parent-gate ledger, artifact manifest, verifier brief, verifier output, and transcript.
2. Ensure the pin exists before running gates. Run parent gates with the exact pin path and a unique gate filename.
3. Build the exact artifact and write a unique artifact manifest. Record both the raw file SHA-256 and any canonical manifest digest.
4. Run the pin finalizer once, after all referenced gate/artifact files exist. Recompute the canonical pin digest with the documented encoding.
5. Read the final pin, manifest, gate ledger, artifact manifest, and verifier brief back. Recompute every referenced hash and assert candidate ID/root/path agreement.
6. Do not rerun a gate, artifact producer, or manifest generator that overwrites one of those files after finalization. A needed rerun uses a successor evidence filename and successor pin.

## Brief preflight

Before dispatch, assert:

- every absolute path exists;
- candidate root, base/HEAD, changed paths, and candidate ID agree across pin, manifest, and brief;
- pin digest, raw manifest hashes, gate hash, and artifact hash recompute exactly;
- the brief contains no secret values or raw protected transcripts;
- the brief is complete after writing and contains no literal truncation markers such as `...[truncated]`;
- the verifier route, model, sandbox, cwd, output path, and read-only/no-effect contract are explicit.

Read the written brief back. A successful write call is not proof that the full payload landed.

## Route separation

Use Sol through the approved Routera/Codex read-only command for the independent verifier when the lane contract names Sol. Terra is a distinct route and must not be substituted without a new contract. Grok Build is a candidate-only implementation/review worker for eligible sanitized work; it cannot accept or independently verify its own candidate.

## Dirty-tree deployment boundary

1. Read live and candidate Git roots/HEADs with separate labeled commands.
2. Compare candidate paths against the live tree and identify unrelated dirty work.
3. Run a non-mutating three-way merge check for every overlapping tracked file using the pinned base, live file, and candidate file.
4. If conflicts exist, do not overwrite live files or force `git apply`. Create an integrated successor candidate containing only the accepted feature plus preserved live changes, then rerun deterministic gates and independent verification.
5. Keep migration, source/artifact swap, restart, and public/user-path verification as separate effect records. Acceptance never authorizes them.

## Recovery

A changed referenced evidence file, candidate drift, malformed brief, or verifier packet mismatch invalidates the in-flight review. Preserve the old record as superseded provenance, create a versioned successor, and rerun the affected checks once. Do not silently update a pin or reinterpret an old verdict.

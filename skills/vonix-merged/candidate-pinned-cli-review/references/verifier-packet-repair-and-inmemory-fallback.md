# Verifier packet repair and no-write fallback

Use this reference when an independent CLI review is materially correct but the review packet or verifier environment prevents a clean disposition.

## Digest discipline

1. Build candidate, manifest, pin, artifact, and ledger hashes from the authoritative files with a script.
2. Keep canonical JSON digests distinct from raw file SHA-256 values; document the encoding.
3. Compare each embedded packet value with the recomputed value and the parent ledger before dispatch.
4. Never abbreviate a digest or hand-copy a long value into a prompt.

If the candidate and parent ledger agree but the packet differs, the packet is defective. Preserve the original verdict, create a versioned corrected brief/output, rerun the same independent route once, and leave the candidate unchanged.

## Read-only filesystem fallback

A read-only verifier may be unable to run tests or smoke commands that require temporary files. Do not convert that host limitation into a durable claim that the tool or candidate is broken. Preserve the transcript and classify only the affected checks as unavailable. When the deterministic parent ledger already proves those exact checks for the pinned candidate, use a corrected compact packet that:

- forbids filesystem writes, package builds, cache exploration, and live calls;
- uses in-memory `compile()`/AST checks and an in-memory fake-provider probe;
- validates identity, source boundaries, and parent-ledger hashes;
- reports authenticated runtime, Discord, deployment, and live user-path evidence as unavailable.

The corrected verifier remains independent because it performs fresh identity/static/provider checks against the exact candidate. Hermes still owns acceptance, and parent evidence remains separate from verifier evidence.

## Closeout

After the corrected review, verify candidate tree cleanliness, manifest hashes, packet/output identity, and the final verdict hash. Keep superseded packet/verdict artifacts for provenance, but index only the final exact verifier result.

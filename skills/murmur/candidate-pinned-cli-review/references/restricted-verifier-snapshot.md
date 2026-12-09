# Restricted-tree verifier snapshot

Use this only when an independent read-only CLI verifier cannot read part of the exact candidate because restrictive source modes cause `EACCES`. Do not chmod, rewrite, or otherwise mutate the pinned candidate after freezing it.

## Safe sequence

1. Record the canonical candidate root, pin digest, manifest algorithm, exclusions, and exact artifact hashes.
2. Create a separate verifier workspace by copying the candidate byte-for-byte with symlinks preserved. Apply the exact manifest exclusions before traversal (`node_modules/**`, `data/**`, `public/uploads/**`, or the exclusions declared by the pin). Make only the snapshot readable; never deploy from it.
3. Recompute the snapshot manifest independently using the pin's algorithm. Require the exact entry count and manifest SHA-256 to match the pinned candidate before dispatching the verifier. A mismatch is `EVIDENCE_BLOCKED`, not a candidate repair opportunity.
4. Run the verifier against the snapshot, while giving it both identities: the canonical pin/candidate path and the snapshot path. The prompt must say that the snapshot is verification-only, not an effect source, and must forbid reading or printing arbitrary non-UI content.
5. Require the verifier to recompute the manifest and named artifact hashes from the snapshot, inspect only the declared source files, and report snapshot use under evidence. Do not treat the parent-created snapshot declaration alone as independent proof.
6. Preserve the snapshot and its manifest evidence with the review packet until acceptance and deployment closeout; do not silently replace it during a review.

## Why this is valid

The snapshot is a transport/permission adaptation, not a candidate successor: bytes, symlink targets, manifest exclusions, entry count, and manifest digest must agree with the frozen candidate. The canonical candidate remains the only deployable identity. If the snapshot changes, or if its manifest cannot be recomputed, the verifier result is unavailable and Hermes fails closed.

## Common mistakes

- Changing permissions in the pinned candidate to make the verifier pass. This changes candidate state and invalidates the pin/review.
- Copying with symlink dereference or without the declared exclusions. That changes the manifest.
- Letting the verifier inspect the whole snapshot conversationally. Hash non-UI files through a bounded script and expose only the named UI/result files to the model's reasoning.
- Treating a readable snapshot as proof that production matches the candidate. It proves only the frozen candidate transport; live activation still needs separate deployment and edge gates.

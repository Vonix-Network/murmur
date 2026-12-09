# Verifier packet preflight

Use this before dispatching any independent CLI review of a dirty-tree candidate. It prevents a valid reviewer from blocking on a malformed evidence packet.

## Required coherence

The exact current candidate identity must agree across:

- candidate ID in the review brief;
- candidate ID in the pin;
- candidate ID in the candidate manifest;
- candidate root, branch, and base/HEAD in all three;
- manifest path and SHA-256 in the pin and brief;
- inventory path and SHA-256;
- pin path named in the verifier brief;
- verifier-brief path and SHA-256 recorded by the pin;
- pin digest recomputed from the canonical pin object;
- complete manifest path set and per-file size/SHA-256 values.

Worker-result identity is provenance, not necessarily current candidate identity. If the implementation worker used another candidate label, record it under `source_implementation` or `worker_result`; do not mix it into the exact current candidate ID fields.

## Deterministic preflight

Before launching the verifier:

1. Create the exact evidence output directory.
2. Assert every path named in the brief and pin exists.
3. Recompute every referenced SHA-256 and compare it with the packet.
4. Recompute the pin's canonical digest after removing only its `pin_digest` field.
5. Compare the manifest's changed-path list with the union of tracked modified paths and untracked paths.
6. Recompute every manifest file size and SHA-256.
7. Assert the brief contains the exact candidate ID, root, manifest path/SHA, pin path, inventory path/SHA, worker-result path/SHA, and the same verifier route; also assert that the pin records the exact brief path and raw hash. Treat missing bidirectional linkage as a packet defect.
8. Only then start the independent reviewer.

Treat any mismatch as an evidence-packet defect and repair it before dispatch. Do not ask the verifier to discover packet construction errors.

## Successor rule

A successor pin is required for a material source change and may also be used for a corrected evidence packet. When only evidence metadata changes, either retain the exact candidate ID with a superseding evidence pin or create a complete successor manifest and update the pin, brief, and manifest together. Never change the candidate ID in only one layer.

## Post-review check

After the reviewer exits, read the structured verdict, then re-run the manifest file/path/hash checks and compare the candidate status to the pre-review snapshot. A reviewer verdict is unusable if the candidate or pinned evidence changed during review.

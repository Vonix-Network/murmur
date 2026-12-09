# Public generated-artifact acceptance

Use this reference when a delegated build generates a large public asset tree (models, textures, manifests, static bundles) and the workers are not the acceptance authority.

## Parent-owned sequence

1. Freeze the candidate contract and disjoint file ownership before dispatch.
2. Generate through a deterministic script; do not accept a worker's file-count claim as evidence.
3. Run parent checks over the complete tree: parse every JSON, validate IDs/references, validate binary dimensions/decodability, check deterministic regeneration, and scan for forbidden metadata.
4. Dispatch a separate adversarial read-only reviewer. Give it concrete hunts: mirrored/reversed geometry bounds, UUID/reference drift, registration/coverage illusion, authority inversion, version mismatch, and generated-artifact binding errors.
5. Repair the generator or shared contract—not individual generated outputs—then rerun the full sweep.
6. Stage only intended public paths. Compute `git write-tree` and store that exact tree identifier in the review pin.
7. If the pin record has a self-referential digest field, hash canonical JSON with that field removed; record the algorithm, not merely a guessed digest.
8. Obtain independent acceptance against the exact staged tree. A worker summary, stale review, or partial verifier transcript is not acceptance.
9. Move orchestration scratch, reports, and bytecode caches outside the public repository before commit.
10. Commit, push, and read back the remote branch plus representative raw artifacts. Report deployment/runtime gaps separately from asset acceptance.

## Failure patterns worth hunting

- Negative procedural lean reverses a cube axis; enforce `from <= to` for every element axis.
- A generator emits valid JSON but Blockbench cannot reconstruct hierarchy; require format/model-format metadata, UUIDs, texture UUIDs, and ordered outliner references.
- A clean model catalog does not prove runtime wiring; verify platform entrypoints, registries, packet authority, cleanup paths, and model-key resolution separately.
- A remote push succeeds locally but the public artifact is stale; fetch the branch SHA and raw URLs after pushing.
- Untracked workflow files contaminate the review scope; keep them outside the public tree rather than weakening the verifier.

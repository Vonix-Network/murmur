# Multi-artifact render closure

Use this reference when a design-sensitive request spans a web UI plus Blender/source/media or other generated visual artifacts.

## Contract

Completion is conjunctive: every named deliverable must be present, changed where required, hash-bound to the final candidate, and covered by a parent gate. Typical deliverables include:

- operating-surface/rotor UI;
- icon or glyph family;
- procedural Blender source and `.blend` artifact;
- public MP4/WebM/poster or other encoded media;
- canvas/fallback implementation;
- focused tests and browser evidence.

An unchanged public artifact is an incomplete candidate even when source geometry changed. A changed source or `.blend` is not proof that the user-facing media changed.

## Procedure

1. **Inventory before dispatch.** Write an exact artifact list and allowed paths in the pin and brief. For each generated artifact, state the producing command or pipeline stage.
2. **Inspect the pipeline.** Confirm whether the worker script renders frames, encodes media, extracts a poster, and copies outputs. Do not assume one command performs all stages.
3. **Capture the base.** Save hashes and representative browser/render samples from the accepted base. Compare candidate and base at the same viewports/frame positions.
4. **Recover safely.** On a worker timeout, inspect the exact session and worktree. Resume the same session only after revalidating scope, route, and candidate identity. A missing/partial worker packet is provenance evidence, not acceptance.
5. **Separate creative from mechanical work.** If candidate-generated frames are complete but encoding/copying is unfinished, the parent may perform that mechanical step only when it is explicitly bounded, uses only candidate-generated frames, and is recorded in the acceptance evidence. It must not invent or redesign visuals.
6. **Gate every output.** Require source/build/tests, exact path allowlist, media type/dimensions/duration/read-back, artifact hash inequality against the base, render samples, browser screenshots, responsive/input/reduced-motion/truthful-state checks, and no forbidden external effects.
7. **Freeze after packaging.** Recompute the complete manifest after any generated-file change. Any material source or artifact change after a review creates a successor identity and requires fresh gates and one fresh independent verifier.
8. **Report honestly.** Distinguish worker status, parent mechanical completion, local verification, independent verification, acceptance, and deployment. Acceptance never authorizes publication or deployment.

## Proven pattern

For a bounded UI-plus-Blender candidate, a reliable closure sequence is:

```text
inspect source and pipeline
→ pin every named output
→ run named design worker
→ read back worktree and render outputs
→ resume exact session if interrupted
→ mechanically encode only proven candidate frames if needed
→ run deterministic and browser gates
→ freeze manifest
→ independent read-only verification
→ Hermes acceptance
→ separate owner-authorized deployment decision
```

Use the smallest sufficient reference and keep raw logs outside the verifier packet unless a discrepancy requires them.
# Generated Asset Candidate Verification

Use this reference when reviewing a large generated asset candidate (models, textures, manifests, resource-pack descriptors, fixtures, or other fan-out output) under a read-only release-gate request.

## Verification recipe

1. **Capture repository boundary before interpreting results.** Run `git status --short --untracked-files=all`, `git diff --cached --name-status`, `git diff --name-only`, `git branch --show-current`, and the current commit. Distinguish files in `HEAD`, staged candidate additions, unstaged tracked changes, and untracked workflow/cache artifacts. Do not assume a clean `git diff` means the candidate is clean: untracked files are invisible to it, and staged files are invisible to default `git diff`.

2. **Derive the expected candidate path set from the canonical manifest/source.** Compare the exact expected set against staged and untracked paths. Report extras separately from missing assets. A candidate boundary is clean only when the expected set matches exactly; orchestration state, session pins, reports, `__pycache__`, and other process artifacts must not be treated as deliverable assets.

3. **Rerun every named gate exactly as written.** Preserve the command and real exit/output in the report. Add the missing-scope checks:
   - `git diff --check` for the worktree;
   - `git diff --cached --check` for staged content;
   - an independent byte-level scan for trailing whitespace, final newlines, NUL bytes, and binary/text surprises when candidate files are untracked or staged;
   - source syntax/compile checks;
   - the repository validator.

4. **Perform an independent full fan-out sweep.** Do not rely only on the candidate's validator. Parse every generated JSON, validate manifest↔filename↔reference bijection, verify every ID/name/number, inspect all geometry bounds and face sets, validate UUID uniqueness, decode embedded data URIs, open/verify every image, and recursively scan metadata for forbidden gameplay/effect keys. Summarize counts as `N/N`, not just a sample result.

5. **Sample across semantic families and positions.** Inspect at least five representative assets covering first/middle/last catalog positions and different geometry families (for example canine, aquatic, fantasy, mechanical, novelty). For each sample compare README/source row, manifest entry, Blockbench source, resource-pack model, and external texture. Cite exact `path:line` evidence for schema and metadata fields.

6. **Separate structural proof from visual proof.** A valid PNG and schema-compatible JSON do not demonstrate that the asset is recognizable, attractive, or correctly rendered. If a desktop/editor renderer is unavailable, say so as an explicit gate limitation. Use image inspection for sampled textures and classify generic procedural placeholders as a visual/art acceptance finding, not as a JSON failure. Check project notes for an explicitly documented starter-blockout scope before assigning severity.

7. **Sweep the generator for class-wide defects.** Inspect the generator's family profiles, texture generation, geometry construction, path/slug logic, and regeneration behavior. A defect in a shared generator path can affect all outputs even when the validator passes. Conversely, a validator omission (for example, not checking coordinate monotonicity or staged-vs-untracked boundary) should be reported as a verification gap only when an actual candidate defect or release risk is demonstrated.

## Evidence rules

- Prefer exact counts and file paths over narrative claims.
- Do not call a gate verified from a command that can vacuously pass because it ignores staged/untracked files.
- Do not claim "no unrelated files" from a clean `git diff`; compare the staged/untracked path set with the expected manifest-derived set.
- Keep visual acceptance, editor import/render, gameplay metadata, and repository hygiene as separate severity buckets.
- If the candidate is staged by external orchestration during a read-only review, do not alter it; record the observed state transition and state that the verifier made no edits.

## Recommended report shape

- `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` findings with `path:line` evidence and impact.
- `Verified clean` with exact gate commands/results and full-sweep counts.
- `Representative inspections` naming at least five assets.
- `Files created or modified` explicitly stating whether the verifier changed anything.
- `Final verdict`: `ACCEPT`, `REJECT`, `ESCALATE`, or `OPERATOR_ACTION_REQUIRED`, distinguishing structural readiness from unresolved external visual/publish gates.

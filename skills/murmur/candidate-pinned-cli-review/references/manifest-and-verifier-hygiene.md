# Manifest and verifier hygiene

Use this reference for material candidate reviews where the candidate contains untracked source or generated artifacts and the verifier must prove exact identity.

## 1. Define both manifest digests

A self-referential manifest should expose two distinct values:

- **Canonical digest:** SHA-256 of compact, sorted-key UTF-8 JSON after removing only the canonical-digest field. Preserve list order. This is the identity used in pins and verifier packets.
- **Raw file digest:** SHA-256 of the serialized manifest file as stored on disk. This is evidence for the packet file itself, not a replacement for the canonical digest.

Name the fields explicitly, or state the encoding in the verifier brief. Never make the reviewer infer whether a value is raw or canonical.

## 2. Preflight the exact candidate

Before dispatch:

1. Read the pin, manifest, worker result, and review brief.
2. Recompute the pin canonical digest and manifest canonical digest.
3. Hash every declared candidate file and compare byte counts.
4. Compare the declared path set with the dirty tree **within the candidate allowlist**.
5. Separately inspect tracked files outside the allowlist against the pinned base. Inherited tracked files are not candidate extras and must not be deleted merely because they are generated-looking.
6. Record candidate ID, root, branch, base/HEAD, allowed paths, and both digest forms in one preflight result.

The candidate may contain ignored or tracked baseline artifacts outside the allowlist. Scope checks must distinguish those from candidate-generated artifacts.

## 3. Keep the verifier read-only in practice

A `read-only` CLI sandbox is a required declaration, not proof. After the verifier exits:

- rehash the candidate files and recheck HEAD/branch/status;
- scan the allowlisted roots for `__pycache__`, `.pyc`, `.pyo`, temporary files, or other generated artifacts;
- compare the before/after path set, not only source content hashes.

If the verifier wrote anything into the candidate, discard its verdict for acceptance, preserve the transcript, list the changed paths, and rerun from a fresh candidate state. A clean source hash does not excuse verifier mutation.

For a read-only verifier, prefer `PYTHONDONTWRITEBYTECODE=1 -B`, AST parsing, imports that do not write, in-memory SQLite, and pure in-memory probes. Do not ask it to run `compileall` or filesystem-backed tests when the sandbox cannot safely prevent writes; record those checks as unavailable and retain the parent gate evidence separately.

## 4. Safe cleanup after verifier contamination

Never run a broad cache cleanup or reset in a dirty candidate. Enumerate each artifact first, then classify it:

- newly generated and untracked → remove only the exact artifact/directory;
- tracked baseline file → restore that exact path from the pinned base if it was deleted or changed;
- source, test, docs, build metadata, or unknown path → stop and issue a successor/reconciliation decision.

After cleanup, recompute the manifest and rerun all affected parent gates plus one fresh independent verifier. The contaminated verifier's findings may inform diagnosis but its verdict is not acceptance evidence.

## 5. High-value semantic negative probes

For isolation-, budget-, idempotency-, provider-, or recovery-sensitive candidates, add direct probes even when the unit suite is green:

- same event ID with changed payload;
- same event ID from another tenant or scope;
- malformed or reused identity hash;
- provider-reported output above the configured maximum;
- zero-byte/token budget including fixed preamble and framing;
- durable result written before recovery-clear state;
- every scope dimension, not only tenant/task;
- actual streaming interface versus synchronous completion;
- invalid configuration limits and whether failure is journaled honestly.

These probes are especially valuable for thin vertical slices where tests exercise the journal directly but not the engine's replay and isolation paths.

## 6. Two ways a green suite hides a live defect

A passing suite proves the assertions ran, not that they reached the production path. Check both shapes explicitly before accepting any repair.

**Unreachable helper (the fix is dead code).** A repair frequently introduces a classifier, validator, or policy function plus unit tests that call it *directly*. If nothing in production calls it, every test passes and the defect is untouched. Confirm reachability by tracing from the real entry point: grep for call sites in production sources only, and assert on the value the production object actually returns (the record's own accessor, the command's real output), not on a direct call to the new helper. A test that invokes the helper directly is testing the helper, not the system. When the fix must influence behaviour, prefer storing the decision on the domain object at construction so the production accessor returns it, and test through that accessor.

**Prediction diverging from the API contract.** Code that predicts an outcome the platform will decide — capacity, slot selection, truncation, ordering — must be validated against the platform's actual behaviour, not against an assumed model. A predicted-fit check that counts `getContainerSize()` while the real insert fills only the main compartment will approve operations the insert then refuses; if the claim is removed and journaled as delivered *before* the insert is attempted, the refusal silently destroys it. Rules:

- Read the concrete implementation (the mapped/symbol-bearing class, decompiled or `javap` output) rather than inferring from a similarly named accessor; `getContainerSize()` and the insert path can disagree by design.
- Make the platform call authoritative: perform the real insert and branch on its boolean return **before** journaling or removing anything. Treat the prediction as a cheap pre-filter that may only reject early, never as permission to commit.
- When a batch can partially succeed, deliver first and record only what actually landed; leave the remainder queued. A batch loop that journals each item before attempting delivery turns one refusal into permanent loss.

For both shapes, run a negative control: disable the fix (or point it at the predecessor) and require the new test to **fail** with the expected count. A test that passes with and without the fix is inert regardless of how specific its assertions look.

## Evidence report

Preserve the original verifier transcript, corrected verdict, parent-gate record, preflight result, candidate manifest, and final integrity read-back. Report rejected/blocked candidates separately from accepted candidates and keep owner effect authority as a distinct state.

# Shared-gate boundary verification and byte-identity discipline

Use this reference when a candidate consolidates a rule into one shared function used by more than one runtime (client + server, or two subsystems), when an independent verifier raises a threshold/boundary note, or when a successor pin is created after a review.

## 1. Recompute byte-identity; never assert it from memory

A claim like "`src/` is byte-identical to the reviewed commit" is a computed fact, not a recollection. Recompute it every time and quote the command in the evidence:

```bash
git diff --stat <reviewed-commit> HEAD -- src/     # empty output = identical
git log --oneline <reviewed-commit>..HEAD -- src/  # which commits touched src/
```

If any commit after the reviewed pin touched `src/`, the earlier review does **not** cover the current tree — even if the change looks behaviour-preserving. That is a fresh-review trigger, not a documentation detail. A refactor that consolidates duplicated logic into one shared function is exactly the kind of change that looks safe and is not byte-identical.

Corollary: when a review note is closed by a docs-only edit, verify `src/` identity *after* the edit, then re-pin, rerun the deterministic gates, and re-publish. The successor's commit/tree/release path are new identities and must be written to every record that names the old ones.

## 2. Keep the three records in lockstep

When a successor pin changes, update all of these in the same pass, or the control plane disagrees with itself:

- the acceptance record JSON (candidate commit, tree, preview release path, source-equivalence prose);
- the acceptance ledger index entry (candidate commit/tree, source-equivalence, preview release, owner-action items naming the candidate);
- the handoff entry (candidate commit/tree, effects, owner actions, correction notes).

Then re-read each and confirm no stale digest or release path survives:

```bash
grep -rn "<old-commit-short-sha>\|<old-release-dir>" <records-dir>
```

Stale digests in a ledger are not cosmetic — a later session will pin against them.

## 3. Measure the effective boundary; do not reason about the operators

When a verifier flags a threshold asymmetry (e.g. one helper uses `<=` and another uses `<` against the same radius), do not settle it by reading the comparison operators. Measure the effective value against the **real** rule:

```bash
node --experimental-strip-types -e "
import('./src/shared/gameLogic.ts').then(m => { /* bisect the accepted region */ });
"
```

Bisect the largest accepted offset and print it with full precision (`toFixed(17)`). The reported effective radius will usually be one ULP below the nominal constant, and which comparison is *binding* is an empirical result — the nominal-looking `<=` may never apply at all.

## 4. Separate the two failure modes in a live probe

A probe that mirrors the server rule inside the page is not a probe of the server rule. Import the real shared function and evaluate the server side in Node against it. Then report two distinct numbers:

- **exact** — the invariant the fix is about; must be 0 violations;
- **server-received** — the same check at the precision the server actually receives (e.g. coordinates rounded to 2 decimals); a small non-zero count here is a transport/precision residual, not a selector defect.

Keep them in separate fields in the report and in the acceptance record. Collapsing them makes a clean fix look broken, or hides a real defect behind a "residual" label.

## 5. Prove symmetry before calling a boundary a defect

Before escalating a threshold note as a client/server disagreement, check whether both sides call the **same** shared function:

```bash
grep -n "<shared-gate-fn>" src/client/<path> src/server/<path>
```

If both sides call one shared gate, an asymmetry between two internal comparisons cannot produce a client/server disagreement — it is consistent and fail-closed on both sides by construction. Record it as a measured, non-blocking note with the effective value and the reason no action is required. Escalate only when the two sides genuinely evaluate different rules or different inputs.

## 6. A docs-only successor still needs a fresh pin

Closing a review note by editing documentation does not exempt the candidate from the pin discipline: commit it, recompute the tree, re-run the deterministic gates on the new HEAD, re-publish, and read back the new release path and public HTTP status. The reviewed source commit stays recorded separately from the published candidate commit so the equivalence claim remains checkable.

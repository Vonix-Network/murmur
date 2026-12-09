# Delegation vs direct CLI worker — route selection

Use when choosing between a Hermes leaf subagent (`delegate_task`) and a direct authenticated CLI worker (Grok Build, Codex/Terra) for a candidate-bound task.

## Selection rule

Route by the shape of the work, not by which tool is closer to hand:

| Task shape | Route |
|---|---|
| Whole-repository or ground-up strategic review; reads dozens of files and large inventories | Direct CLI worker, read-only, one dedicated worktree |
| Bounded single-deliverable implementation with a stated brief and gates | Either; prefer the direct CLI when the owner named that route |
| Short corrective loop after a rejected candidate | Same lineage as the implementing worker |
| One bounded independent advisory review, small scope | Leaf subagent is acceptable |
| Owner-named verifier route (e.g. Terra) | Direct CLI in a separate process; never a leaf child |

## Why a leaf child fails a large review

- **Turn mechanics.** Every turn is one non-streaming API call with a fixed response timeout, and it RESENDS the accumulated context. A long read-heavy review both approaches the per-call timeout and pays for its own evidence quadratically in prompt tokens.
- **Failure mode.** The child dies with `Non-streaming API call timed out` after a long run, and because the brief only named an output path without mandating both files, nothing durable is written. The parent sees `status=failed` with no report.
- **False recovery risk.** A transcript may show the analysis was already complete and only the write failed. That is useful provenance, not a deliverable.

## Preflight before any long corrective loop

Inspect the live budgets and align them with the requested workload: `agent.max_turns` controls the conversation loop, `delegation.max_iterations` controls delegated work. Read both back before starting a multi-hour loop instead of hitting the ceiling mid-run. Raising a budget never relaxes risk, verifier, or effect gates.

## Review-brief requirements

- Name the exact output paths for the full report and a machine-readable summary.
- State that completion may not be claimed until both files exist and contain the exact candidate commit and artifact hash.
- Point the worker at a dedicated read-only worktree, not the live candidate root, so evidence gathering cannot mutate the candidate.
- Require the report to end with the fixed status block (`STATUS`, `CANDIDATE`, `FINDINGS`, `BLOCKERS`, `EFFECTS`).
- Require a findings contract per item: stable ID, classification, severity, exact `file:line`, failing invariant, impact, proof, repair direction, and required regression test.
- Give the worker an explicit reject list so it does not "fix" frozen-by-policy behavior (retired features, deliberate safety guards, unchanged defaults).

## Dedicated review worktree

Isolate the reviewed commit so the worker cannot touch the live tree and the parent can prove immutability:

```bash
git worktree add --detach /path/<project>-review-tree-<date> <candidate-commit>
```

After the run, verify `git -C <worktree> rev-parse HEAD` still equals the pinned commit and `git status --short` is clean; record any files the worker created outside the worktree as incidental evidence. A clean worktree after the review is part of the evidence packet.

## Re-dispatch after a dead child

1. Confirm the candidate did not mutate (HEAD, status, artifact hash).
2. Preserve the failed transcript path and its partial conclusions as superseded provenance.
3. Re-run the review through the direct CLI worker against the same pinned commit, with unique evidence paths.
4. Read back the durable report and reconcile its identity fields against the live commit before feeding any finding into implementation.

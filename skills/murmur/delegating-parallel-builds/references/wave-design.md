# Wave design

Use one large wave when ownership is genuinely disjoint and integration is manageable; do not split merely for ceremony. Keep shared contracts, schema changes, cross-cutting types, release metadata, and migrations on the parent lane or sequence them behind a pinned contract.

Each lane gets an explicit file list and forbidden paths. Freeze shared interfaces before dispatch. For multi-loader/sister-tree work, define the only accepted version/API deltas and require a parity check after integration.

Canary/deployment waves are different: safety gates determine order. A development preference for one big wave never authorizes broad production fan-out.

## Write-first productivity checkpoint

For an implementation lane, make the first owned source, test, or required artifact edit within a bounded discovery window (normally ten minutes). Put the exact first delta and gate in the brief; "inspect the codebase" is not a deliverable. At the checkpoint, reconcile all four signals against the pinned worktree rather than trusting a live PID:

```bash
stat -c '%y %s' "$RUN/transcript.jsonl"
git -C "$WT" diff --shortstat
git -C "$WT" ls-files --others --exclude-standard
git -C "$WT" rev-list --count "$BASE"..HEAD
```

A live process with a growing transcript but no owned delta is read-only activity, not implementation progress. Preserve the transcript and worktree, stop only the exact worker after the bounded window, and issue a narrower successor brief that names the file, symbol, cause, test, and first edit; use a new run directory so the failed attempt remains auditable. Do not force gratuitous code into an audit or artifact-only lane, but do not let a source lane spend the whole budget re-deriving a broad plan.

Legacy details: `references/optimized-split/the-context-contract-for-subagents.md`, `references/pre-wire-shared-surface.md`, `references/wave-0-shim-commit.md`, and `references/requirement-churn-during-long-builds.md`.

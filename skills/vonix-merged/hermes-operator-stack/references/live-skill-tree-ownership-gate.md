# Hermes owns its bundled-skill tree — never gate on exact live skills preservation

## The rule

Do not write an apply gate that requires the live Hermes `skills/` tree to be **byte-identical**
across a gateway start/stop. Hermes re-syncs bundled skills as part of its own lifecycle and will prune
or rewrite entries it manages. A gate that treats that as candidate-caused drift will fail a healthy
apply and then roll back a correct deployment.

## Observed evidence (Windows Hermes, r16 Orchestra apply)

- Before apply: live `skills/` = **341 files**, `autonomous-ai-agents/hermes-agent/**` present.
- After the apply's `hermes gateway start`: live `skills/` = **319 files**; all **22** files of
  `autonomous-ai-agents/hermes-agent/**` were gone; `.bundled_manifest` was rewritten.
- No apply step writes into the live `skills/` tree (the design is additive `skills.external_dirs`),
  so the deletion correlated *only* with the gateway start.
- After restoring the baseline tree from backup and restarting the gateway, the tree stayed at 341 files
  with `hermes-agent` present — i.e. the prune is a resync event, not a per-start deletion.

The apply aborted on `Live stable skill tree changed during apply`. The candidate was correct; the
gate was wrong.

## What this means for provider/profile fleet applies

1. Split the live skill inventory into **Hermes-managed (bundled)** and **operator-owned (local)**.
   Anything listed in `skills/.bundled_manifest` is Hermes-managed; exclude those paths from exact
   preservation gates.
2. Gate on the properties the apply actually owns: the operator's own staged skills, the profile
   configs, the SOUL files, and the absence of unintended new live profiles.
3. Prove the local (non-bundled) skill set is unchanged; report bundled-tree churn as observed
   lifecycle behavior, not a defect.
4. If exact preservation is genuinely required, do not stop/start the gateway inside the same gate
   window. Quiesce, snapshot, apply, and snapshot again without a lifecycle transition between them.

## Idempotent recovery checklist

When such a failed apply has already rolled back partially:

- Read the run's `apply-record.json`; the `pre_apply` block carries the authoritative baseline
  (config hash, SOUL hash, full and stable skills digests and counts).
- Verify the run's `backup/` directory holds `config.yaml`, `SOUL.md`, and a complete `skills` tree.
- Restore files first, then reconcile profiles, then start the gateway — and re-read each target.
- Expect native `profile delete` to exit **1** with `identity settlement is still pending` even when the
  delete succeeded. Treat that wording as success and follow with `profile purge-identity`.
- `profile purge-identity` exits **1** with `exists; purge-identity only settles the identity of a delete
  that has already completed` when the profile still exists — delete it first.
- Parse `hermes profile list` by name token, not by leading glyph or column offset: the output uses
  non-ASCII markers that render inconsistently across consoles, and a `^\s*◆?\s*<name>` regex silently
  misses rows.

## Report shape

Lead with the outcome: what failed, what was restored, and the exact remaining residue. State the
mechanism with the numbers that prove it, and separate "Hermes did this" from "the candidate did this".

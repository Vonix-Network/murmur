# Execution style preference (operator signal)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

**Operator preference (hard):** when a task is clearly operational and gated by environment state (builds, deploys, verification), **do not pause to ask clarifying questions** once a reasonable default path exists. Begin execution immediately, report evidence at checkpoints, and only stop when a decision truly cannot be inferred.

Signals that this applies:
- Explicit directives like "continue", "get started already", or "do all steps until you need me".
- Tasks that are deterministic once source paths, repos, or targets are known (e.g. multi-version mod builds, rollout checklists).

When this preference applies:
- Assume sane defaults (risk-based order, hardest-first testing).
- Batch work aggressively.
- Surface blockers as facts, not questions.

---

# Adversarial review loop

Review only a finished, integrated candidate. The reviewer must seek defects, not summarize. Use a separate execution and, for R3/R4, a cross-family/cross-provider lane. Record findings by severity with file/line, failure mode, suggested fix, and gate that will prove the repair.

Always check: config widening without reload plumbing; files that never activate because registration is missing; server/tick/UI locks held across unbounded I/O; sibling-tree drift; unhandled errors; scope/secret/authority violations; and regressions in required behavior.

Sequence: finished build → adversarial review → repair CRITICAL/HIGH → fresh deterministic gates → independent read-only re-review. Do not verifier-shop or accept a clean worker report.

Detailed branches: `references/review-agent-and-mass-fix-sweep.md`, `references/audit-iteration-loop.md`, `references/optimized-split/the-5-pitfalls-that-will-bite-you.md`, and `references/public-generated-artifact-acceptance.md`.

# Dispatch contract

Before dispatch, pin objective, base/candidate identity, risk, scope, allowed/denied paths, worker role, file ownership, toolchain, expected artifacts, deterministic gates, verifier, stop conditions, and separate effect authority.

Workers are candidate producers. Require structured return data: changed paths, candidate digest, exact commands/results, artifacts/hashes, unresolved items, assumptions, and side effects. Never accept a worker's prose, confidence, exit status, or “completed” label as acceptance.

Sensitive/protected data must use approved routing; do not send credentials or protected payloads through logged G0I. For R3/R4 or consequential work, load `evidence-gated-agent-orchestration` and preserve candidate-only worker authority.

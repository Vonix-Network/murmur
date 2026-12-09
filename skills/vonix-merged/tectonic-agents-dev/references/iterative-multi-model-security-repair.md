# Iterative multi-model security repair loop

Use this class-level workflow for rejected R3/R4 Tectonic Agents candidates with source-level security, database-integrity, auth, billing, or fleet defects.

## Contract

- Treat every worker result as a candidate, never acceptance.
- Preserve the exact dirty-tree baseline and create a successor candidate after every material edit, including migrations, tests, prompts, reports, and workflow state.
- Keep implementation, parent gates, independent verification, acceptance, and owner effects separate.
- Continue automatically after an owner says “fix everything” or “continue”; ask only when a real authority/effect decision or scope ambiguity blocks the next safe step.

## Routing

- Use Grok 4.5 only for sanitized non-sensitive planning, research, UI, or reversible lower-risk design when the live authenticated route is available; record route/auth state and never use it as the sole R3/R4 verifier.
- Use Luna/Codex for correctness-sensitive multi-file implementation and migration/security candidate construction.
- Use Sol through the approved Routera/Codex route for fresh read-only candidate-pinned verification. Same-lineage Luna review is not independent verification.
- Opus is reserved for owner-requested or materially necessary top-level UI/design review through the approved Claude Code route.

## Repair loop

1. Read the latest independent report and classify each finding by stable ID, severity, exact path/line, and evidence status.
2. Dispatch a bounded Luna repair brief that names every unresolved P0–P2 finding, forbids effects, requires real focused tests, and explicitly preserves closed findings.
3. Run parent-owned deterministic gates independently: format, unit/integration tests, typecheck/build/lint, shell/Python checks, security/static contracts, and diff check. Distinguish ignored live tests from passing local tests.
4. Generate a successor manifest from the complete current porcelain path set, including untracked files and directory roots; record branch, HEAD, per-file hashes/bytes, and tracked-diff digest.
5. Dispatch a fresh Sol verification against that unchanged manifest. Recompute identity before trusting the report and invalidate it after any material change.
6. On rejection, repair only the remaining source findings and repeat. Do not declare production readiness when only local gates pass.

## Database-integrity traps

For append-only heartbeat/certificate facts, check more than monotonic comparisons: reject same-key fact rewrites, protect DELETE against delete/reinsert bypasses, remove caller-settable GUC authorization, prevent direct privileged-table mutation, allow narrowly scoped older-generation revocation after rotation, and test repeated revocation plus concurrent races against real PostgreSQL when available. Static SQL substring tests are supporting evidence only.

For file-integrity sidecars, hash exactly the caller-selected artifact; never trust a filename embedded in sidecar text. For invalid-input rate limits, commit attempt accounting before validation or use an independent concurrency-safe transaction. For role selection, bind server authorization, runtime policy/tool scope, attribution, metering, and billing to the role actually executed, or disable selection honestly.

## Reporting

Report only disposition, evidence, changed paths, fresh gate outcomes, residual source defects, external/live blockers, and owner actions. Preserve no secrets or raw credential values. Acceptance never authorizes deployment, migration application, billing, DNS, publication, restart, or other external effects.

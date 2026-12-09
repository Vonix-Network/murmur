# Production Platform Registry and Verification Lessons

Session-derived reference for Tectonic Agents platform builds.

## Canonical role/policy registry

For multi-surface changes touching tenant agents, auth/RLS, billing, runtime manifests, provisioning, dashboard, and training, freeze one canonical role/policy record before fan-out. Per role, define: stable ID, execution mode, provisioned/enabled defaults, trust ceiling, activation lock/gates, authority scope, delegation scope, tool/effector allowlist, model route, metering class, and evidence profile.

Source constants, migrations, manifests, provisioning, API filters, public roster endpoints, dashboard labels, training seeds, and tests must consume or explicitly validate that registry. Keep tenant roles separate from platform-only services (Onboarding, Billing, Researcher/curator, Runtime Supervisor, verification) and ephemeral stages (Architect, Builder, Verifier, Integrator).

Generic `observe/propose/act` is not sufficient authorization. Add role-specific enforcement and negative tests for trust widening, locked-role activation, Reviewer delegation, file mutation, and cross-tenant access. Distinguish `enabled_by_default`, `enabled_locked`, and `locked_until_gates`; an opt-in role that is permanently locked is an explicit pre-production blocker until its signed-claim/effector gate exists.

Migrations should idempotently seed/upsert all canonical rows for existing tenants and normalize legacy rows to disabled/observe/no-authority. A side-effecting GET seed may remain as a repair path, but tenant-facing queries must filter legacy IDs. Public copy must say unavailable/roadmap whenever panel, file, SFTP, build, delivery, live-agent, or Researcher paths lack real effector/read-back evidence.

## Independent verifier packet

Build the verifier packet after parent integration, not from a stale pre-wave snapshot. Include the final blueprint, every changed source/migration/manifest/doc/artifact file, exact diff or file hashes, and current test/build evidence. Record a manifest of packet paths and byte/hash metadata.

If a verifier reports a missing artifact, classify packet incompleteness first and regenerate the packet before interpreting the finding as a candidate defect. Keep code-fixable findings separate from honest external/live blockers. The verifier must receive the actual Showcase/UI files when UI work is in scope.

## Production evidence boundary

Local green tests are offline evidence only. Keep these as separate gates:

- migration apply and database read-back;
- two-tenant RLS and filesystem isolation;
- real Hermes tenant user path;
- provider/billing reservation, hard-stop, settlement, and retry behavior;
- real panel/Discord effectors and read-back;
- Researcher transaction, queue isolation, dedup, purge, and curator evidence;
- deployment/bootstrap/observability;
- visual browser QA at required viewports and interaction state transitions.

Never turn a worker report, manifest entry, source-presence check, screenshot, or local fixture into live acceptance.

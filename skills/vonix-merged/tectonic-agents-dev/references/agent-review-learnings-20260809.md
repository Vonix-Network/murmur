# Agent review learnings — 2026-08-09

This reference records reusable findings from the Opus 5 architecture/UI review and independent GPT-5.6 Sol verification of a Tectonic Agents fleet-platform candidate. It is guidance, not acceptance evidence. Current source, fresh candidate pins, and live evidence override this dated note.

## Fleet and control-channel design

- Keep per-tenant systemd + dedicated non-root identity as the initial isolation default. Containers are an optional tier only when image portability, workload heterogeneity, or a materially stronger boundary justifies the operational cost.
- The control plane must own durable host registry, capabilities, capacity, storage allocations, tenant placements, reservations, leases, and fencing. A placement score without an atomic reservation is not a scheduler.
- Prefer an agent-initiated outbound-only mTLS stream or leased pull channel. Do not create a reverse tunnel, inbound node-control port, cross-host Unix-socket relay, or SSH shell bridge.
- A node agent must not receive control-plane database URLs, tenant database URLs, KEK/encryption keys, Stripe secrets, or platform-admin secrets. Separate the network-facing node agent from a narrow privileged helper with an explicit OS policy boundary.
- Every node job needs an idempotency key, lease expiry, monotonic fencing token, replay/expiry handling, and a durable terminal outcome. Enforce these in SQL transactions and constraints, not only in Rust/Python model code.
- Capacity, heartbeat, certificate generation, and fencing values require monotonic/concurrency enforcement. One active lease must be unique per logical job, not merely per attempt.
- Migration source release requires target start proof, local socket proof, health proof, lease/fence proof, and read-back. A public release endpoint must not bypass the coordinator phases.

## Status, maintenance, and privacy

- `healthy`, `degraded`, `down`, `unknown`, `maintenance`, `cordoned`, and `draining` are distinct states. Maintenance is operator-declared with scope, reason, actor, window/expiry, customer message, and audit trail; it is not inferred from a missing heartbeat.
- Stale telemetry must age from the snapshot's `generated_at` on every render and poll failure. A frozen `freshness_age_seconds` field is insufficient. Once stale, status must become unknown/degraded according to contract and must not remain green.
- Uptime must include missing/unknown observation buckets in its denominator. A sampler outage must not improve the percentage by removing samples.
- Public status needs a server-side allowlist of safe service/region display labels. Client regex/denylist heuristics cannot determine whether `acme` or `prod-01` is a tenant name/hostname. If the server cannot prove a safe label, render withheld generic copy.
- Public status must never expose tenant IDs, hostnames, IPs, internal error text, capacity details, raw scope IDs, or credentials.
- Incidents and maintenance announcements must render even when service/region aggregate arrays are empty. Empty aggregates do not mean no announcements.
- Public status is a separate fleet/status surface, not a renamed origin health endpoint. It needs probe freshness, incident-versus-maintenance semantics, SLO/uptime math, safe aggregate data, and publication/read-back evidence.

## UI security and interaction findings

- Stale state must be checked immediately before every mutation, not only when opening a dialog. A failed refresh can leave an open dialog and an enabled confirm button unless the mutation path rechecks freshness.
- Fleet/node mutations must include snapshot age, heartbeat age, and generated-at checks; a boolean `snapshot.stale` alone is not enough.
- Maintenance dialog reason state must be keyed by intent or reset on intent changes. Start and end reasons must never be reused across opposite actions.
- Confirmation copy must be derived from an exhaustive intent mapping so start/end inversion fails typecheck.
- Every status visualization needs text, age/freshness, explicit unknown/unavailable/degraded/maintenance semantics, and keyboard/accessibility labels. Color-only timelines are insufficient; use text legends and non-color texture/shape where useful.
- UI polish cannot make an unwired 503 backend appear available. Disabled/unavailable controls must explain the missing capability and never show fake success.
- Authenticated populated UI requires real browser verification; typecheck, lint, and build do not prove visual or user-path correctness.
- Dashboard review should include public/customer/admin loading, empty, 401/403, 404, 429, 5xx, stale, unknown, maintenance, disabled, mobile, keyboard, and mock-disabled states.

## Security-audit gates learned from Sol

- For RLS, verify `ENABLE` + `FORCE ROW LEVEL SECURITY`, both `USING` and `WITH CHECK`, grants, tenant-context setup, and negative cross-tenant read/write/inference tests. Substring assertions over migration SQL are not a concurrency or RLS proof.
- For money paths, prove pre-effect reservation, bounded idempotency, serialized terminal transitions, no negative balance, no double charge, and ledger conservation under retry/concurrency.
- For node and helper code, inspect actual key ownership/mode, subprocess arguments/env, systemd authorization boundary, path confinement, and secret redaction. A design document describing a privilege boundary is not proof that the boundary exists.
- For SSRF/panel paths, revalidate the resolved address at connect time, use an allowlist/urlguard, and keep trust, metering, and audit checks server-side.
- For migrations, test against a production-shaped schema/data set, assess locks and rollback/roll-forward, verify privileges/RLS, and read back the migration ledger only after separately authorized apply.
- For backup/restore and monitoring, source scripts and config are candidates only. Require an actual restore drill, alert fire/resolve proof, freshness evidence, and rollback evidence.

## Review and continuation protocol

- Give agents a compact candidate packet: exact identity/manifest, changed paths and relevant diffs/code, invariants, focused gates, screenshots, and known blockers. Let the reviewer choose additional files; do not force a whole-repository rediscovery.
- Connection/drop/timeout/partial output requires continuation of the same session and a targeted follow-up steer. A local transcript is not proof that the provider can resume; if the backend says no conversation, report continuation unavailable rather than silently creating a new lineage.
- Luna/Codex builds candidates; Opus 5 reviews/designs through Claude Code; Sol independently verifies read-only through Routera Codex. Same-lineage review is not independent verification.
- A worker result, exit code, screenshot, source presence, service-active state, or candidate self-report is not acceptance. Pin the exact candidate, recompute path/hash identity, run fresh gates, and preserve rejection until every required property passes.
- Any edit after a verifier run—including UI, docs, support scripts, generated artifacts, or skill references—creates a successor candidate and invalidates the predecessor's verdict.
- Acceptance never authorizes deployment, publication, DNS, credentials, billing, migration apply, destructive work, or other external effects.

## Operational scaling

- Start with one disposable VPS canary, then a second independent node and failure/maintenance drills before claiming multi-node readiness.
- Keep Postgres, `/run` sockets, scratch, hardlink/cache farms, and live Minecraft world I/O on local NVMe/block storage. Remote storage is for bounded durable homes/artifacts/reports only after quota, UID/GID, latency, outage, and restore gates.
- Scale on active runtime CPU/RAM/NVMe pressure, queue delay, probe p95/p99, storage health, and recovery targets—not registered users.
- Defer Kubernetes until fleet size and staffing justify it; systemd isolation plus a host/provider abstraction is the simpler initial control plane.

## Additional verified security learnings from the parent-gated Sol review

- Authorization and attribution must follow the selected role end-to-end. A canonical-string allowlist is not authorization: verify tenant entitlement/role enablement, carry the server-authorized identity through RPC, bind runtime policy and tool scope to it, and make billing/labels match the executed role. Otherwise a disabled specialist can be billed and displayed while an orchestrator turn actually runs.
- File-integrity sidecars must bind to the selected file, not trust a filename embedded in sidecar text. Store one strictly parsed digest, hash the exact selected path, compare directly, and reject extra fields, injected filenames, moved-file ambiguity, and mismatched archive tests.
- Rate limits whose counter update shares a transaction with a later validation failure do not rate-limit invalid inputs: rollback erases the attempt. Commit the attempt accounting before validation (or use a separate concurrency-safe counter transaction), and test unknown-key exhaustion across concurrent callers and process restarts.
- Database monotonicity triggers must reject same-sequence/same-generation rewrites, not only regressions. For append-only heartbeat/certificate facts, make identity/material/time/resource columns immutable; isolate narrowly allowed revocation transitions and test same-value-key/different-facts updates plus concurrent races in PostgreSQL.
- Treat delete/reinsert as an update-equivalent attack on append-only facts: deny or trigger-protect DELETE for the application and migration roles, and verify that the latest row cannot be removed and replaced with the same sequence/generation.
- Do not use a caller-settable transaction GUC as sole authorization for certificate revocation. Use a dedicated narrowly privileged non-login function/owner or an insert-only revocation fact; ensure rotation can revoke older generations, repeated revocation is idempotent, and material replacement remains impossible.
- When repairing a rejected candidate, continue the same implementation lineage only while its role, scope, workspace, and authority remain unchanged; after a gateway/CLI interruption, inspect the durable event log and resume with the CLI's actual subcommand syntax rather than claiming the prior wrapper is still running. A same-session retry must issue a targeted continuation, not a full re-survey.
- A successful worker wave still creates a new candidate: rerun parent-owned gates, bind every dirty-tree path including untracked files, regenerate a successor manifest, and dispatch Sol only against that unchanged successor. Worker gates and a matching HEAD are not acceptance.
- For cost-aware routing, Grok 4.5 is appropriate as a non-sensitive planner/research lane when live-authenticated, but it does not replace Luna implementation or Sol independent verification for R3 security work. If the subscription route is unavailable, use only the approved same-contract fallback and record the route state; never lower the verifier or data-class contract.
- Local green tests do not close live evidence gaps. Keep disposable PostgreSQL RLS/concurrency, restore/RPO/RTO, node/mTLS/privilege, monitoring/alert delivery, TLS/rollback, Stripe E2E, browser user paths, and legal/support/owner sign-off as explicit external gates.

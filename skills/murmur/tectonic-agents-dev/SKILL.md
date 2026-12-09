---
name: tectonic-agents-dev
description: Develop and operate Tectonic Agents; use for Rust/Axum, Next/MUI, Postgres RLS, tenant runtime, billing, storage, KB, and live deployment.
license: MIT
author: Oro / Vonix
version: 2.2.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/tectonic-agents-dev sha256:b5b130fde4389ca1; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Tectonic Agents router

Use for `/root/DEV/tectonic-agents` development, tenant runtime, control-plane, dashboard, billing/pricing, Postgres/RLS, storage placement, knowledge base, systemd, or live deployment. Tecton is distinct from `mcpanel-dev` and `vonix-network`.

## Hard contract

- Treat live host/domain, source HEAD, deployed release, systemd unit, nginx route, database schema/ledger, and runtime tool manifest as separate evidence. Source presence or service-active is not acceptance.
- A binary present in `/opt/tecton-control-plane/releases/<hash>/` does not mean it is deployed — verify the `current` symlink target (`readlink -f /opt/tecton-control-plane/current`) matches the intended release hash. Deployment requires both: (1) binary in releases/, and (2) `current` symlink updated + service restarted.
- Next.js 16 standalone builds require the **full `.next/` directory** in the release, not just `.next/standalone/`. The server expects build manifests and static assets at `./.next/` relative to its working directory; copying only `standalone/` causes startup failure with "Could not find a production build". See `references/nextjs-standalone-deployment.md`.
- Disk-full conditions during Rust compilation produce silent build failures that leave partial artifacts — always verify `cargo build --release` exit code and check for complete binary output before assuming a Grok/worker build succeeded.
- Duplicate route registration in Axum causes panic at startup with "Overlapping method route". This happens when a route is registered both directly in `main.rs` AND via a module's `.routes()` merge. Before adding a new route, search for existing registrations across all modules to avoid conflicts.
- Never read, print, echo, source, persist, or transmit credentials or protected tenant data. Secret-bearing env/config files are accessed only through bounded scripts/approved accessors; outputs are sanitized.
- Tenant isolation is profile/process-per-tenant with unprivileged users and two-ring trust boundaries. Never collapse tenants into one Hermes home. RLS, grants, FORCE RLS, tenant connection setup, and admin/BYPASSRLS boundaries are mandatory.
- UI must be fail-honest: no fake success, mock data, or production fixture imports. Production builds explicitly disable mocks.
- For capability-gated domain output, exact syntax is part of correctness: reject case/spacing/nested/extra-argument variants, treat duplicate evidence or freshness conflicts as blocked, enforce staged-module origin even when imports are cached, preserve the exact fail-closed response contract, and verify executable modes for direct runtime scripts.
- Migrations require offline parse, idempotence/transaction review, grants/RLS checks, schema-clone or staged verification, boot ledger/read-back, and rollback planning.
- Workers are candidates; Hermes owns acceptance. Deployment, billing, credential, DNS, publication, and production effects require separate owner authority.
- For owner-directed "everything must be fixed" work, continue the repair → fresh parent gates → exact successor manifest → independent Sol verification loop until no unresolved candidate P0–P2 defect remains; do not stop at a plan, a worker report, or green compilation. If a required live gate is unavailable, mark it blocked without converting it into a source pass.

## New-product disposition

When the owner explicitly says Tectonic Agents is fully new and should not be preserved until they declare it fully deployed, treat existing Tecton source, dirty worktrees, staged releases, runtime state, and partial deployment as disposable candidate state rather than preservation-sensitive assets. Reconcile and build toward the intended final platform without inventing backup/rollback obligations for the partial setup. This does not authorize destructive, irreversible, credential, billing, DNS, publication, or production effects; those remain separately owner-authorized and evidence-gated. Preserve user/sibling changes only where they are outside the explicitly disposable Tecton scope.

## Strategic target versus transitional implementation

When reconciling owner discussions, architecture briefs, candidate worktrees, and current source, keep these four states separate:

1. **Strategic target** — what Tecton is intended to become. An owner-approved custom-runtime direction can supersede an earlier exploratory recommendation to retain Hermes.
2. **Transitional live path** — what currently runs in production or the canonical source. A Hermes-based tenant runtime may remain here while the custom runtime is being proved; that does not make Hermes the final architectural decision.
3. **Candidate implementation** — an isolated experiment or vertical slice. Passing local tests proves only the implemented slice, not a runtime replacement or cutover.
4. **Cutover/effect status** — whether the accepted custom runtime has replaced live units. Never infer this from architecture prose, source presence, a worker report, or a running service.

For owner-facing recaps of Hermes/Letta/custom-runtime decisions, explicitly report: **long-term target**, **current live path**, **candidate status**, **independent-review disposition**, and **cutover/effects**. Prefer the newest owner correction and pinned implementation brief for strategic intent; use current source, deployment, and runtime evidence for what is actually live. Do not collapse an interim compatibility choice into the final product decision. See `references/custom-runtime-strategy-reconciliation.md`.

## Industry-grade deployment-platform review

For a full Tectonic deployment review, do not stop at tenant process isolation or a passing local build. Review the complete fleet contract before implementation:

1. **Isolation boundary:** default to one unprivileged OS identity and one UUID-instanced runtime per tenant. Use Docker/Podman/systemd-nspawn only when the workload requires a stronger kernel/filesystem boundary or portable image lifecycle; do not add a container layer merely for appearance. Customer SSH/SFTP access is to a separately scoped, non-root account or short-lived SSH certificate, never the runtime account and never root.
2. **Placement authority:** the control plane owns `agent_hosts`, storage devices, tenant placements, capacity reservations, leases, and fencing tokens. Placement is selected from fresh heartbeat/capability data (region, CPU/RAM/NVMe, cached versions, storage reachability, quotas, maintenance/cordon/drain state), not round-robin or source presence. Keep one active compute placement per tenant until replication is explicitly designed.
3. **Node control channel:** prefer an agent-initiated outbound mTLS stream with short-lived bootstrap/rotation, pull-based leased jobs, idempotency keys, and fencing. Do not build a cross-host Unix-socket relay or expose inbound node control ports. Agent hosts receive no control-plane database credentials, KEK, Stripe secrets, or platform admin secrets.
4. **Maintenance versus outage:** model node/service `healthy`, `degraded`, `down`, `unknown`, `maintenance`, `cordoned`, and `draining` as distinct states. Maintenance suppresses false downtime but never fabricates uptime; require reason, actor, start/end or expiry, scope, audit trail, and fresh probe timestamps. Cordon stops new placement, drain moves/stops existing work under a lease, and public status must distinguish incident, planned maintenance, and unknown telemetry.
5. **Status service:** `status.tectonicagents.net` is a separate fleet/status product surface, not a renamed origin health page. It needs component/node/region status, dependency roll-up, probe freshness, incident/maintenance timeline, uptime/SLO math, degraded/unknown handling, public-safe details, and admin/TUI controls with separate publication authority.
6. **Storage boundary:** keep Postgres, `/run` sockets, scratch, hardlink farms, and live Minecraft world I/O on local NVMe/block storage. Use NFS/object/CAS for durable profiles, read-only inputs, artifacts, and write-once reports only after latency, quota, UID/GID, outage, and restore gates pass. Remote profile homes are not backups.
7. **VPS-to-dedicated growth:** start with one disposable VPS canary, then add a second node and failure/maintenance drills before buying dedicated capacity. Size by active runtimes, CPU/RAM/NVMe pressure, queue latency, storage p95/p99, and recovery objectives—not registered users. Treat provider choice (including OVH-like dedicated offerings) behind a host-provider abstraction.
8. **UI completeness:** audit customer onboarding, organization/team roles, invite acceptance/expiry/revoke, runtime/node/placement visibility, maintenance notices, server health/history, deploy jobs, SSH target setup, billing/credits, audit/activity, sessions/security, support, and all loading/empty/error/disabled/mobile/a11y states. Audit admin/TUI node registry, capacity, cordon/drain/maintenance, tenant placement, jobs, incidents, audit, and typed confirmations. Source presence or mock UI is not a live capability.

Use the review matrix and phase gates in `references/agent-deployment-platform-review.md`. Apply the verified Opus/Sol findings in `references/agent-review-learnings-20260809.md`; they are reusable guidance, not acceptance evidence. Apply the additional iterative repair-loop procedure in `references/iterative-multi-model-security-repair.md`. Apply the additional parent-gated Sol findings in the same reference when reviewing role attribution, restore integrity, bootstrap rate limits, monotonic database facts, interrupted same-session continuation, successor manifests, or cost-aware Grok/Luna/Sol routing. Existing multi-storage notes remain useful but are not a substitute for this fleet, status, and customer-surface review.

## Working under "just make it best" on Tecton

When the owner directs a broad readiness push and tells you to stop asking
questions, keep the autonomy bounded this way:

- **Park commercial calls, keep moving.** Pricing, tiers, feature scope, and
  whether to grant free access are the owner's. Park them, continue with
  everything not blocked by them, and batch them into the final report as
explicit open items. Never make a commercial call silently as though it were
  technical.
- **Stop for real authority boundaries regardless.** Credentials, Stripe/billing
  enablement, destructive or irreversible operations, DNS cutover, and publication
  stay separately owner-authorized however emphatic the instruction. Autonomy
  narrows *questions*, never *authority*.
- **Split "code-complete" from "company-ready."** Classify every readiness item as
  agent-closable (code, tests, CI, packaging, tooling, docs honesty) versus
  owner-only (payment keys, legal/counsel, named support owners, human GO/NO-GO,
  restore-drill sign-off, hardware enrollment). Drive the first to completion and
  hand back a precise list for the second. Do not claim an undeliverable "fully ready."
- **The launch auditor is the scoreboard.** `scripts/launch-readiness-audit.py`
  prints `pass=N blocked=M fail=0`; the blocked set is normally human/live evidence
  only. Re-run it after changes and reconcile each blocked entry to agent-closable
  or owner-only before reporting readiness.
- **Write a running plan file** under `/root/work/<initiative>/PLAN.md` for
  multi-phase work: phases, pass/fail evidence, and an explicit effect-boundary
  note stating what changed, what was left untouched, and what needs separate
  authorization.

## Never author a free-access backdoor into the billing path

A "signup code that grants a free start and bypasses Stripe" is structurally
adjacent to an unmetered access hole in a system whose invariant is *refuse
anything but a test key*. If asked to build one, build it so it cannot be
mutated into a backdoor:

- Codes are created **only** by an admin/operator path. No tenant-facing or public
  creation route, ever.
- Store a hash, never the plaintext code.
- Redemption requires the target tenant be already test-scoped. The code may
  activate a test runtime; it must never grant a payable entitlement or alter
  Stripe customer bindings.
- **Single-use and expiring, enforced atomically** with a conditional update
  (`UPDATE ... WHERE redeemed_at IS NULL`), never read-then-write.
- Audit every redemption.
- Fail closed on expired, already-redeemed, wrong-scope, or non-test tenant.
- Ship negative tests: replay, cross-tenant reuse, expired, production-scoped
  tenant, non-admin creation.

Surface the revenue risk to the owner before implementing, and treat the grant
amount and scope as a commercial decision to be parked, not chosen unilaterally.

## Green-CI honesty (verify the suite actually ran)

A CI job that reports a non-zero exit for a *collection* error is not running its tests. Treat "the job is not green" and "the suite executed" as separate claims:

1. Confirm every test module the job is supposed to cover actually **collects**. A single module-level `ImportError` aborts pytest collection and skips every other test in the same job.
2. Confirm the job **installs every runtime dependency** its tests import. A dependency absent from the CI install step turns a real import path into a permanent collection abort that never fails loudly.
3. Pin every test-imported runtime dependency with an explicit bounded range in CI. An unpinned dependency is a time bomb: it silently breaks the suite on the next upstream major bump.
4. Before widening a dependency pin, assume the existing narrow pin is **load-bearing** — it may be hiding real failures rather than expressing hygiene. Widen it, rerun the suite, and treat any newly-surfaced failures as the real backlog.
5. Prefer a dual-major compatibility shim over a hard pin when a dependency moves an API: try the new path first, fall back to the old. Then widen the pin so both lines are genuinely supported.

Probe for import-time dependency drift across the whole repo before trusting any green run:

```bash
grep -rnE "from (mcp|fastapi|uvicorn)\." --include=*.py . | grep -v __pycache__ | grep -v '/\.venv/'
```

Reconcile the list against the CI install lines *and* the declared dependency ranges; a mismatch in either direction is the defect. For the concrete mcp 1.x→2.x shim shape and the `CallToolResult` result-normalization pattern, see `references/dependency-drift-and-ci-completeness.md`.

Rust note: ignore `E0670` "`async fn` is not permitted in Rust 2015" from standalone linters/Pyright-style checkers on `.rs` files — `cargo` is authority. A patch tool reporting those as "pre-existing lint errors" is not a defect; confirm with `cargo check --all-targets` before reacting.

## Route by need

| Need | Load |
|---|---|
| repo/architecture/AGENTS and live stack | `references/README-runtime-and-ops.md` and `references/ops-deploy-and-platform-admin.md` |
| control-plane Rust/API/auth | `references/adding-control-plane-module.md` |
| dashboard Next/MUI/live-mode build or ordered Grok→Kimi review | `references/frontend-audit-playbook.md`, `references/next16-mui7-upgrade-and-verification.md`, and `references/ordered-grok-kimi-review-and-next16-repair.md` |
| Postgres/RLS/schema/migration | `references/rls-tenant-pin-debugging.md` and `references/rbac-rls-isolation-audit.md` |
| migration role provisioning | `references/postgres-migration-role-provisioning.md` |
| pricing/credits/provider pool | `references/pricing-metering-and-artifact-delivery.md` and `references/provider-pool-architecture.md` |
| tenant runtime/provision/trust | `references/runtime-plugin-preflight-and-release-gates.md` and `references/multi-tenant-isolation-and-kb-curation.md` |
| agent training and native Chat UI/event bridge | `references/agent-chat-workspace-and-event-bridge.md` |
| Researcher/KB/shared learning | `references/researcher-kb-skill-manager-packet.md` and `references/shared-learning-layer-and-researcher.md` |
| storage/multi-host placement | `references/multi-storage-multi-host-placement.md` |
| fleet node registration / capacity / cordon | `references/fleet-nodes-and-capacity-honesty.md` |
| legal/public pages | `references/legal-identity-and-public-legal-pages.md` |
| admin TUI | `references/admin-tui-gum.md` |
| modpack/server-pack policy | `references/modpack-server-pack-decision-policy.md` |
| Next.js 16 standalone deploy | `references/nextjs-standalone-deployment.md` |

Use the current repo `AGENTS.md`, live manifests, and current code as authority when historical references disagree. Load only the branch needed.

## Customer-server boot-test workflow

When a tenant requests Minecraft/server/mod work, separate the customer's Pterodactyl target from Tecton's Hermes runtime: Tecton does **not** host Minecraft. Prefer a customer-designated dedicated test server. If none exists, identify the exact production server and ask for explicit confirmation before using it. Target confirmation selects scope only; it never grants deployment, restart, destructive, credential, billing, or production authority.

For an approved production fallback, use this order and fail closed at every boundary:

1. Resolve and re-read the exact tenant-owned server immediately before effects.
2. Read free storage, world size, archive overhead, temporary-work requirement, and reserve; stop if `free < world + overhead + temporary + reserve`.
3. Create the world backup; wait with a bounded timeout; verify operation identity, completion, non-zero size, readability, world identity, checksum, and timestamp.
4. Leave the verified backup in place and verify a clear user-visible retention note.
5. Perform only the explicitly bounded requested boot/mod test.
6. Read back actual server state and requested version/mod evidence; never treat an HTTP acknowledgement or running process alone as success.
7. Report success only when the requested change and boot are both observed; otherwise report `blocked`, `failed`, or `unknown` with exact evidence.

Keep this as a state machine, not prose-only policy. Future backup/file/deployment effectors must be tenant-scoped, idempotent, metered, audited, path-contained, byte/time bounded, and receipt-based. If an effector is not wired, emit `blocked:effector`; never invent backup, upload, deployment, restart, rollback, or boot success. See `references/bounded-boot-test-workflow.md`.

## Required gates

```text
PIN SOURCE/DEPLOY TARGET → CLASSIFY DATA/RISK → TEST/BUILD CANDIDATE
→ RLS/GRANT/MIGRATION/ACTIVATION READ-BACK → LIVE USER-PATH CHECK
→ INDEPENDENT REVIEW → FRESH GATES → ACCEPT OR REJECT
```

For R3/R4, billing, auth/RLS, production, migration, or external effects load `evidence-gated-agent-orchestration` and `hermes-model-routing`. Preserve the full prior runbook in the existing `references/` tree; do not load it wholesale.

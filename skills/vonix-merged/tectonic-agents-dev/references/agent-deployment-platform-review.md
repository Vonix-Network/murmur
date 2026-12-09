# Tectonic Agents — agent deployment platform review matrix

Use this reference when reviewing tenant deployment, remote agent hosts, fleet scheduling, public status, or customer/admin setup. It is a planning and review aid; current executable source and live evidence override historical notes.

## Classification matrix

Classify each capability as `IMPLEMENTED`, `PARTIAL`, `DESIGN-ONLY`, or `MISSING`, and cite a source path plus a live/e2e gate where applicable.

| Surface | Minimum evidence for `IMPLEMENTED` |
|---|---|
| Tenant isolation | Separate unprivileged tenant identity, UUID runtime unit, bounded home, forbidden-path test, and two-tenant negative test |
| Customer SSH/SFTP | Separate customer-facing identity/target, non-root policy, short-lived/rotatable access, host-key pinning, root/jail/path restrictions, audit/read-back |
| Host registry | Durable host row, hashed host identity/token, heartbeat freshness, capability labels, lifecycle state, admin read-back |
| Placement | Fresh capacity/health input, deterministic score/admission, reservation/lease, one-active-placement invariant, failure/retry semantics |
| Node control | Agent-initiated authenticated channel, leased idempotent jobs, fencing, replay/expiry handling, no inbound control port |
| Maintenance | Explicit scope/reason/actor/time window, cordon/drain semantics, admission exclusion, status suppression only for declared window, audit |
| Status service | Separate public-safe API/storage, probe freshness, component/node/region views, incident vs maintenance vs unknown, uptime/SLO math, read-back |
| Runtime health | Real sampler/effector, persisted samples, stale detection, alerting, tenant-facing read path, no synthetic success |
| Storage | Local-vs-remote policy, quotas, UID/GID mapping, mount health, fail-closed admission, restore evidence, migration procedure |
| Customer console | Real routes and callers for onboarding, team/invites, deploy, placement, health, billing, security, support, and error states |
| Admin/TUI | Node/placement/job/maintenance controls with server-side RBAC, typed confirmations, audit, and post-action state evidence |
| Operations | Metrics, logs, alerts, backup freshness, restore drill, SLOs, incident and maintenance runbooks, canary/rollback |

## Recommended isolation decision

Start with per-tenant systemd processes under separate non-root Linux users and strict cgroup/filesystem hardening. A container runtime is optional, not the default: use rootless Podman/Docker or systemd-nspawn where image portability, stronger namespace isolation, or workload heterogeneity justifies the operational cost. Never give a tenant runtime root, host Docker socket, unrestricted SSH, or access to another tenant home.

Customer/server SSH access is a separate path from the Hermes runtime: register a tenant-owned target, use a dedicated non-root remote user or a restricted forced-command account, pin host keys, validate the resolved address at connect time, confine paths, rotate/revoke access, and audit every operation. Do not reuse the Tectonic host-agent identity or a service account.

## Placement contract

Control-plane tables should cover the following logical records (names may vary):

```text
agent_hosts
  id, provider, region, name, status, cordon_state, drain_state,
  capacity_cpu/memory/nvme, allocatable_cpu/memory/nvme,
  labels/capabilities, agent_version, last_heartbeat, maintenance_window,
  created_at, updated_at

agent_host_credentials
  host_id, hash/fingerprint, issued_at, expires_at, revoked_at

storage_devices
  id, kind, region, endpoint metadata, capacity, health, last_probe

storage_allocations
  tenant_id, device_id, root_prefix, quota, state, lease/fencing metadata

tenant_runtime_placements
  tenant_id, host_id, unit_uuid, home/storage references, desired_state,
  observed_state, lease/fencing token, last_observed, transition reason

node_jobs
  id, kind, tenant_id, host_id, idempotency_key, lease_until,
  fencing_token, attempts, desired/observed state, error class, timestamps

status_components / status_events / maintenance_windows
  public-safe component identity, scope, state, reason, start/end, actor,
  incident linkage, update timestamps, publication/read-back metadata
```

Placement must filter first: host not revoked, heartbeat fresh, not in maintenance/cordoned/draining state for new work, capacity reservation available, required labels/storage reachable, and tenant/region policy allowed. Score second: locality, free capacity, cached artifact/version, cost, and spread. Reserve atomically before provisioning. A lost worker must be fenced from completing a newer attempt.

## Control-channel decision

Use an outbound-only host agent connection. Bootstrap should be one-time or short-lived, exchanged for a host credential/certificate, and never appear in logs or job arguments. The host claims a job with a lease and fencing token, reports heartbeats/events/log summaries, and renews only while healthy. CP operations are idempotent and resumable. Expired leases are not proof of failure until fresh host evidence or a bounded timeout says so.

The host agent must be able to operate without CP database access. Keep tenant runtime sockets local to the host. For remote chat/control, use the authenticated stream or a brokered request/response channel; do not move Unix sockets onto NFS or create an ad-hoc SSH relay.

## Maintenance and status model

Use a state machine rather than a boolean:

```text
unknown → healthy | degraded | down
healthy/degraded → cordoned → draining → maintenance | healthy
maintenance → healthy | degraded | down
any state → revoked (operator action; no new work)
```

Maintenance is an operator-declared condition, not an interpretation of a missing heartbeat. A maintenance record includes scope (`node`, `service`, `region`, or `platform`), reason, actor, planned window/expiry, customer-visible message, and whether existing work is allowed to continue. During maintenance:

- exclude the node from new placement;
- optionally drain existing tenants using an explicit lease/migration policy;
- show `maintenance` publicly instead of `down`;
- continue recording probes and distinguish telemetry failure from planned work;
- expire or require renewal; never leave indefinite maintenance silently.

Public status should contain only safe aggregate details: components, regions, state, current/next maintenance, incident timeline, last update/freshness, uptime windows, and support/contact links. Never expose tenant IDs, hostnames, capacity details, internal error text, or credentials.

## UI inventory

### Customer console

- onboarding: organization, connection/channel, server, agent policy, first health check;
- organization/team: current org selector, member list, role changes, invite, resend, expire/revoke, accept/decline, last-owner protection;
- runtime/deploy: desired/observed state, placement region/provider class (not sensitive host identity), job progress, retry/error explanation, provision/restart/stop controls with confirmation;
- servers: current health, freshness, uptime history, players/resources when proven, maintenance banner, server/panel connection state, console/power actions only when real effectors exist;
- access/security: sessions, token rotation/revocation, SSH/SFTP targets, host-key fingerprint, allowed root, test status, audit activity;
- billing: plan, credits, reservation/settlement, invoices, checkout/portal state, hard-stop explanations;
- support: incidents, status link, request/escalation route, export/deletion/privacy controls;
- all pages: loading, empty, 401/403, 404, 429, 5xx, stale/unknown, disabled/coming-soon, mobile, keyboard, and no-mock production checks.

### Admin/TUI

- node registry/detail: lifecycle, heartbeats, capacity, labels, agent version, storage reachability;
- controls: cordon, drain, maintenance start/extend/end, revoke/rotate host credential, restart agent, retry/requeue job;
- placements/jobs: tenant-to-host map, desired/observed state, leases/fencing, failures, retry budget, migration/drain plan;
- status: components, maintenance windows, incidents, public copy preview, publication/read-back, audit;
- safety: platform-admin RBAC server-side, typed confirmations for destructive actions, append-only audit, no secret display.

## VPS → dedicated rollout

1. Single disposable VPS: same-host canary, local NVMe, one tenant, one runtime turn, one maintenance/drain drill.
2. Second independent VPS: host heartbeat/registry, placement reservation, cordon/drain, failure recovery, and cross-host canary before public multi-node claims.
3. Shared durable storage only for bounded profiles/artifacts/reports after quota, UID/GID, latency, outage, and restore gates. Keep Postgres, `/run`, scratch, hardlink cache, and live Minecraft worlds local.
4. Dedicated provider abstraction: represent provider/region/class/capacity in the host registry; do not hardcode vendor APIs into tenant logic. Scale on active runtime CPU/RAM/NVMe, queue delay, probe p95/p99, and recovery targets.
5. Rebalance/migrate only after a placement lease, quiesce/freeze procedure, checksummed transfer, cutover read-back, and rollback path exist.

## Release gates

Before declaring multi-node deployment ready, require fresh evidence for:

- two-tenant isolation and no cross-home access;
- host bootstrap and credential rotation without secret leakage;
- duplicate claim race with fencing and idempotent retry;
- heartbeat loss, stale detection, node cordon/drain, and maintenance expiry;
- tenant placement selection and capacity reservation under contention;
- runtime start/stop/health with real Hermes and real control-plane chat path;
- status maintenance versus outage classification and public read-back;
- storage outage fail-closed behavior and restore drill;
- backup freshness, monitoring alerts, and SLO calculations;
- customer/admin UI route/caller parity and no silent-success stubs;
- independent cross-family review of the final candidate, followed by owner authority for deployment/publication.

Do not treat a passing unit test, active process, source presence, mock response, or “job queued” message as proof of a deployed tenant capability.

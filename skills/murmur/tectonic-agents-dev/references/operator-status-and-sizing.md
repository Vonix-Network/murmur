# Tectonic operator status and five-user sizing

## Purpose

Use this reference when the owner asks what remains, where the final operator guide is, whether Tecton is ready, or what host size supports a small tenant cohort. It is a class-level operator review pattern, not a status ledger.

## Evidence ladder

Always report these separately:

1. **Live deployed behavior** — public HTTP probes, active systemd units, listener paths, and service health.
2. **Repository candidate state** — branch, working-tree cleanliness, test/build output, and deployed release path. A dirty worktree is not the deployed candidate.
3. **External launch gates** — Stripe account/webhook and test payment, real tenant runtime and agent turn, restore/recovery drill, monitoring delivery, support ownership, legal review, and human GO/NO-GO.

Static source artifacts prove implementation intent only. A launch auditor can classify external evidence as `BLOCKED`; do not convert that into PASS. Likewise, HTTP 200 for the web shell or health route does not prove billing, tenant runtime, panel actuation, or agent-turn health.

## Current guide map

For the Tecton repo, distinguish:

- `docs/OPERATOR-SETUP.md` — practical env, Stripe injection, admin TUI, customer smoke, and tenant provisioning runbook.
- `docs/REMAINING-CONFIGURATION.md` — owner-only remaining configuration and launch blockers.
- `OPERATOR-GUIDE.md` — human launch stages and GO/NO-GO checklist.

Verify the files and their timestamps before reporting a guide as missing. Prefer the current `docs/` guide over a stale root-level date/header.

## Five-user sizing baseline

Assumption: five Tecton users/tenants using external AI APIs; no local LLM inference.

- Baseline recommendation: **8 vCPU, 16 GB RAM, 160–200 GB NVMe**.
- Comfortable headroom: **12 vCPU, 32 GB RAM, 250 GB NVMe**.
- GPU: not needed unless local inference is explicitly in scope.
- Keep PostgreSQL backups, build artifacts, and long-retention logs off-host where possible.

The tenant systemd template currently carries per-instance limits of `MemoryMax=1536M` and `CPUQuota=150%`. Five simultaneous instances therefore reserve a theoretical envelope of 7.5 GiB RAM and 750% CPU before PostgreSQL, Node/Next, nginx, panel-MCP, cache, logs, and the OS. Do not size a real deployment at 8 GB RAM solely from low idle RSS measurements.

A shared VPS can be adequate for dogfood if CPU/RAM and disk headroom are verified, but check unrelated workloads and disk utilization. A nearly full host is not a safe migration target even when the application processes are small.

## Tenant-runtime consistency check

Before provisioning the first real tenant, compare all four contracts:

- `infra/systemd/tecton-tenant@.service`
- `tenant-runtime/provision.py`
- `tenant-runtime/runtime_health.py`
- `scripts/launch-candidate-verify.py`

Confirm that the same env-file path is created, loaded, and audited; the same service-user identity is installed and selected; `HERMES_HOME` is the same boundary everywhere; and the provisioner creates every directory required by the unit. In the observed Tecton tree, docs referenced `runtime.env`, the unit referenced `secrets/tenant.env`, and the provisioner did not create that secrets directory; this class of drift can survive unit tests and must be reconciled before claiming BL-1 live readiness.

## Repository hygiene before final status

Record uncommitted changes separately from deployed state. Run the relevant formatter, tests, build, and `git diff --check`; report formatting failures honestly even if functional tests pass. Do not clean or commit a dirty tree without explicit scope and preservation of owner/sibling changes.

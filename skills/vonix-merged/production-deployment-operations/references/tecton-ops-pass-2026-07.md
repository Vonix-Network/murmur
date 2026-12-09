# Tecton operations pass, 2026-07

## Context

Rust/Axum control plane with separate Postgres admin and tenant pools, filesystem migrations, systemd bare-metal deployment, Docker Compose/Caddy alternative, and nginx/Cloudflare production frontage. Scope allowed only `infra/**`, compose, root operational docs, and new scripts; no live destructive deploy.

## P0 defects found and fixed

1. Compose runtime DSNs used placeholder database passwords that did not correspond to the bootstrap role passwords. The durable fix was to require explicit full `DATABASE_URL` and `TENANT_DATABASE_URL` values, with URL-encoding guidance, rather than interpolate raw passwords into DSNs.
2. The systemd control-plane unit omitted `User=`/`Group=`, so it ran as root and had a writable application tree. The fix used an explicit service identity, root-owned immutable release directories, an atomic `current` symlink, no writable release path, empty capabilities, and stricter sandboxing.

## Additive artifacts

- nginx API location snippet: path stripping, forwarding-header replacement, bounded timeouts, 1 MiB JSON body cap, buffering, public metrics denial.
- Caddy active `/readyz` checks and public metrics denial.
- Read-only production preflight: environment permissions, role identity/attributes, RLS enabled+forced with read/write policy presence, exact migration filename comparison, health/readiness.
- Logical backup script: custom format, partial file, `pg_restore --list`, atomic rename, SHA-256, stale-backup metric, retention.
- Restore drill: mandatory disposable admin URL, strict scratch DB grammar, refusal of production-like names, scratch-only drop/create, restore with exit-on-error, RLS and migration-ledger validation, cleanup trap.
- Hardened backup oneshot/timer and Prometheus starter alert rules.
- Runbook covering immutable release activation, expand/migrate/contract, double boot, traffic gating, binary rollback, and incident-only database restore.

## Residual P1 findings

- Auth and panel sidecar rate limiters were process-local. Constrain to one replica until the application uses an atomic Redis-backed limiter; adding Redis alone is not completion.
- `/readyz` queried only the admin pool, so tenant-role failure could remain hidden. Operator preflight checks both, but continuous readiness must be fixed in the application.
- Scripts and rules existed but no real restore drill, off-host retrieval, Prometheus loading, Alertmanager routing, or on-call delivery test was executed.
- Cloudflare requires maintained trusted CIDRs and real-IP configuration; otherwise replacing forwarding headers with socket remote address yields the CDN edge IP for rate limiting.

## Validation lessons

- Compare migration filename sets with `comm`, not only file/ledger counts.
- `systemd-analyze verify` can emit expected missing-ExecStart warnings for repository-only units; also run `systemd-analyze security --offline=yes` and report the score.
- Aggregate host `nginx -t` does not prove an uninstalled repository snippet was included. State clearly that it was syntax-reviewed only unless staged into a temporary complete config.
- When shell password bootstrap must preserve quotes and whitespace without argv exposure, pass inherited environment through base64 in a psql meta-command, decode in SQL, and quote with `format('%L', ...)` before `\gexec`.
- A listable dump is not a successful restore drill. Keep that distinction explicit in the gap report.

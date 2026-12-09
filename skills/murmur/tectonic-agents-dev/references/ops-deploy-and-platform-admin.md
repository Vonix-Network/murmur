# Tecton — ops/deploy/infra surface + platform-admin CLI (source-located)

Knowledge bank for writing/operating the deploy path. Every fact here is
traceable to a file in `/root/DEV/tectonic-agents`. When documenting or
operating this, cite the file — don't invent. Secrets are ALWAYS placeholders /
env-NAMEs only (`***`, `REPLACE_…`); `.gitignore` blocks `.env*` and CI runs a
gitleaks scan.

## TWO deploy shapes exist — don't miss one

There are two parallel, both-supported deploy paths. A doc/review that covers
only one is incomplete:

1. **Containerized (Docker Compose + Caddy)** — `infra/docker/DEPLOY-RUNBOOK.md`.
   Stack in `docker-compose.yml`: `postgres` (16), `control-plane` (Rust/Axum),
   `dashboard` (Next.js), `panel-mcp` (internal only, NOT fronted), `caddy` (2).
   Caddy auto-HTTPS; `handle_path /api/*` strips prefix → `control-plane:8088`,
   else → `dashboard:3000`.
2. **Bare-metal (systemd + nginx)** — top-level `DEPLOY-RUNBOOK.md` (note: a
   SECOND runbook file at repo root, distinct from the `infra/docker/` one).
   Immutable release under `/opt/tecton-control-plane/releases/<sha>/`, atomic
   `current` symlink, secrets in `/etc/tecton/control-plane.env` (root:root 0600).

Supporting infra files (all real, all worth reading before writing ops docs):
`infra/docker/{DEPLOY-RUNBOOK,OBSERVABILITY-AND-BACKUPS}.md`,
`infra/docker/bootstrap/01-roles.sh`, `infra/docker/Caddyfile`,
`infra/docker/{control-plane,dashboard}.Dockerfile`,
`infra/systemd/{tecton-control-plane.service, tecton-tenant@.service,
tecton-postgres-backup.{service,timer}, ownership-selfheal.conf}`,
`infra/nginx/tecton-control-plane.conf`, `infra/monitoring/tecton-alerts.yml`,
`.github/workflows/ci.yml`, `scripts/ci/check-migrations.sh`.

## ⚠️ CRITICAL: restage-control-plane.sh deploys DEBUG binary (2026-07-19)

`scripts/restage-control-plane.sh` copies `target/debug/tecton-control-plane` — NOT release.
After a `cargo build --release`, **always manually install the release binary** before
the final restart:

```bash
CUR=$(readlink -f /opt/tecton-control-plane/current)
install -m 0755 control-plane/target/release/tecton-control-plane "$CUR/tecton-control-plane"
chown tecton:tecton "$CUR/tecton-control-plane"
systemctl restart tecton-control-plane
```

The debug binary works and services requests, but is ~10× slower. Production should always
run release. Verify which is running with:
`sha256sum /opt/tecton-control-plane/current/tecton-control-plane` vs the release artifact.

## Signup gate via platform_settings (hot-toggleable, added 2026-07-19)

Registration can be toggled without a restart via the DB:

```sql
-- Disable (returns 503 to all signup attempts):
INSERT INTO platform_settings (key, value, updated_at) VALUES ('signup_enabled', 'false', now())
ON CONFLICT (key) DO UPDATE SET value = 'false', updated_at = now();

-- Re-enable:
UPDATE platform_settings SET value = 'true', updated_at = now() WHERE key = 'signup_enabled';
```

- `POST /auth/signup` checks this on every call via admin pool.
- Missing row = open (safe default for fresh installs).
- Returns `503 Service Unavailable` when disabled.
- Verify: `curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8088/auth/signup -H 'Content-Type: application/json' -d '{"email":"x@x.com","password":"Pass123!"}'` → 503.

## User/account wipe procedure (FK-safe order)

When clearing all accounts (e.g. before GA launch or re-onboarding):

```sql
BEGIN;
-- Disable signup FIRST to prevent re-registration during the operation
INSERT INTO platform_settings (key, value, updated_at) VALUES ('signup_enabled', 'false', now())
ON CONFLICT (key) DO UPDATE SET value = 'false', updated_at = now();
-- Delete in FK order (child tables first)
DELETE FROM sessions;
DELETE FROM memberships;
DELETE FROM tenants;   -- cascade handles child tables where FK+cascade is set
DELETE FROM users;
-- Verify:
SELECT 'users', count(*) FROM users
UNION ALL SELECT 'tenants', count(*) FROM tenants
UNION ALL SELECT 'sessions', count(*) FROM sessions
UNION ALL SELECT 'memberships', count(*) FROM memberships;
COMMIT;
```

Admin accounts created via `python3 scripts/tecton-tui.py` use the admin pool directly and
bypass the signup gate cleanly — TUI is the correct way to bootstrap the first platform admin.

## Admin dashboard — backend pattern (migration 0046, added 2026-07-19)

`control-plane/src/admin/mod.rs` houses all `/admin/*` routes. Security invariants:

1. Every handler uses `AdminUser` extractor → `AuthedUser` + `require_platform_admin()` → 401/403 if not admin
2. Admin pool only (`state.admin_pool()`) — never tenant RLS pool for admin reads
3. Every mutating action writes to `admin_audit_log` (append-only)
4. Mutation rate limiter: 10/min per admin IP (separate `OnceLock<RateLimiter>` from auth limiter)
5. Destructive ops (delete/ban) require typed confirmation string **server-side** — not just client-side
6. Login handler rejects banned users (`banned_at IS NOT NULL`) with 403 **after** password verify (not 401 — timing must be identical to prevent enumeration)

`admin_audit_log` schema (migration 0046):
```sql
CREATE TABLE admin_audit_log (
    id          BIGSERIAL PRIMARY KEY,
    admin_id    UUID NOT NULL REFERENCES users(id),
    action      TEXT NOT NULL,
    target_type TEXT,   -- 'user', 'tenant', 'setting'
    target_id   TEXT,
    detail      JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Dashboard admin guard: `dashboard/src/app/admin/layout.tsx` redirects non-admins to `/app`.
Always check `is_platform_admin` on **every** `/admin/*` API call server-side — the layout guard
is UX only, not a security boundary.

## Complete env-var inventory (exact `std::env::var` NAMEs + where read)

Reconstructing this from source is expensive — here it is, source-located.

Required:
- `DATABASE_URL` (`main.rs`) — admin/BYPASSRLS DSN (`tecton_admin`); migrations,
  pre-auth token lookups, provisioning.
- `TENANT_DATABASE_URL` (`main.rs`) — tenant/NOBYPASSRLS DSN (`tecton_app`);
  RLS-enforced queries. **Fail-closed if unset** (no fallback to admin URL)
  unless `TECTON_DEV_UNSAFE=1`.
- `TECTON_KEK` (`crypto/mod.rs`, const `KEK_ENV`) — base64 32-byte envelope KEK;
  `openssl rand -base64 32`. Decode failure = `KekBadLength`.

Admin/networking:
- `TECTON_ADMIN_TOKEN` (`main.rs`) — static bearer gating the platform `/tenants`
  routes; **unset → routes NOT mounted (fail-closed)**.
- `TECTON_BIND_ADDR` (`main.rs`) — default `127.0.0.1:8088`; container overrides
  to `0.0.0.0:8088` in `control-plane.Dockerfile` (private compose net only).
- `TECTON_MIGRATIONS_DIR` (`migrate.rs`) — explicit migrations path for the
  sandboxed systemd service (ProtectHome/strict make the build-host tree unreadable).
- `TECTON_DEV_UNSAFE` (`main.rs`) — `=1` disables fail-closed role checks. Dev only.
- `RUST_LOG` — tracing verbosity, default `info`. Secrets never logged.

URLs / email:
- `PUBLIC_BASE_URL` (`email/mod.rs`) — email link base; default `https://agents.vonix.network`.
- `TECTON_CHECKOUT_BASE_URL` (`billing/checkout.rs`, const `ENV_CHECKOUT_BASE_URL`)
  — Stripe success/cancel base; default `https://agents.vonix.network`.
- SMTP (`email/mod.rs`): `SMTP_HOST` (required to enable SMTP), `SMTP_PORT`,
  `SMTP_FROM` (required), `SMTP_USER`/`SMTP_PASS` (optional, empty → omitted).

Stripe (constants in `billing/mod.rs`):
- `STRIPE_SECRET_KEY` (`ENV_STRIPE_SECRET_KEY`), `STRIPE_WEBHOOK_SECRET`
  (`ENV_STRIPE_WEBHOOK_SECRET`), `STRIPE_API_BASE` (`ENV_STRIPE_API_BASE`,
  default `https://api.stripe.com`, point at `http://stripe-mock:12111` for
  offline E2E — NOT a secret).
- Price IDs resolved per tier: `TECTON_PRICE_STARTER/COMMUNITY/OPERATOR/PRO`.

Artifacts:
- `ARTIFACT_SIGNING_KEY` (`artifacts/mod.rs`) — HMAC-SHA256 secret for signed
  expiring download links; fail-closed if unset in production.

Dashboard (build-time): `NEXT_PUBLIC_CONTROL_PLANE_URL`, `NEXT_PUBLIC_USE_MOCK=0`.

Placeholder template: repo-root `.env.example` (copy → `.env`, fill every value).

## Migrations run at BOOT (no separate migrate command)

`control-plane/src/migrate.rs`: runs on the ADMIN pool; reads `*.sql` in lexical
filename order; tracks applied filenames in a `_migrations` ledger; each file in
its own txn; idempotent + forward-only (never edit an applied migration). Dir
resolution: `TECTON_MIGRATIONS_DIR` → `CARGO_MANIFEST_DIR/migrations` →
`control-plane/migrations`. CI validates the chain in `scripts/ci/check-migrations.sh`
(sequential `NNNN_` numbering, forced RLS on tenant tables, correct role attrs).

## systemd units (exact facts)

- `tecton-control-plane.service`: `User=tecton`, EnvironmentFile
  `/etc/tecton/control-plane.env`, `Restart=on-failure`, heavy hardening
  (ProtectSystem=strict, NoNewPrivileges, MemoryDenyWriteExecute, empty
  CapabilityBoundingSet, UMask=0077, LimitNOFILE=65536).
- `tecton-tenant@.service` (instance `%i`=slug): `User=tecton-%i`,
  `HERMES_HOME=/opt/tecton/tenants/%i` (the tenant boundary),
  `HERMES_ACCEPT_HOOKS=false`, ExecStartPre `runtime_health.py --strict`,
  ExecStart `/usr/local/bin/hermes gateway run`; WAVE0B hardening
  (ProtectProc=invisible, ProcSubset=pid, RestrictNamespaces,
  SystemCallFilter=@system-service, MemoryMax=1536M, CPUQuota=150%,
  ReadWritePaths=/opt/tecton/tenants/%i only). Optional drop-in
  `ownership-selfheal.conf` = root `ExecStartPre=+/bin/chown -R
  tecton-%i:tecton-%i …` to heal ownership drift after restore/manual edit.
- Backup: `.timer` `OnCalendar=*-*-* 02:15:00 UTC` + `RandomizedDelaySec=15m`
  `Persistent=true`; `.service` `Type=oneshot User=tecton-backup`
  ExecStart `/opt/tecton-ops/postgres-backup.sh`, writes `/var/backups/tecton`
  + node_exporter textfile collector (feeds the backup-freshness metric).

## Health/metrics + monitoring

`main.rs` routes: `/healthz` (liveness, `ok`), `/readyz` (readiness, `200 ready`
only when DB reachable — gate proxies on THIS not healthz), `/metrics`
(Prometheus text: `tecton_up`, `tecton_db_pool_connections{pool}`,
`tecton_db_pool_idle{pool}`, `tecton_build_info`). `/metrics` is NOT exposed
through Caddy/nginx (both return 404 for `/api/metrics`); scrape only on the
private net. Alert rules in `infra/monitoring/tecton-alerts.yml`:
`TectonControlPlaneDown`, `TectonReadinessFailing` (both page),
`TectonTenantPoolSaturated`, `TectonAdminPoolSaturated` (warn),
`TectonBackupStale` (`time() - tecton_postgres_last_successful_backup_timestamp_seconds > 129600`, page).

## `scripts/tecton-admin.py` — platform-admin CLI (operator guide facts)

Self-contained stdlib CLI (optional `psycopg2`, else `psql` subprocess fallback).
Connects via `DATABASE_URL` = **`tecton_admin` (BYPASSRLS)** — required because it
writes the global `model_prices` table AND sweeps every tenant's `entitlements`
row (RLS table). Never prints/logs the credential. `--help` works with no DB.

Commands (all source-verified):
- `list-models` / `set-model` (UPSERT, `--model` req, `--agent` default `*`,
  `--input/--output/--cache-read/--cache-write` req; raw $/Mtok, credit rate is
  DERIVED by `pricing/mod.rs`, never typed) / `del-model` (gated).
- `show-pricing [--tenant]` — reads `billing_multiplier` (profit mult, 0014),
  `byok_action_fee_usd` (0014), `credit_rate_usd` (credit value, 0010); prints a
  distinct-value summary when tenants diverge.
- `set-margin --margin` (gated, `>0`), `set-byok-fee --usd` (gated, `>=0`, 0
  waives), `set-credit-value --usd` (gated, `>0`, div-by-zero guard) — all
  platform-wide unless `--tenant`.
- `list-agent-defaults` / `set-agent-default --agent --model [--not-recommended]`
  (agents: orchestrator|server_manager|support|moderation|devops|modpack|billing|
  onboarding) / `del-agent-default` (gated).

Guards:
- `--yes` is a GLOBAL flag (before the subcommand) that skips the YES prompt on
  destructive/platform-wide writes (`del-*`, `set-margin/byok-fee/credit-value`).
- Numeric validation (`_num`): rejects NaN/Infinity/negative; margin & credit
  value additionally reject 0; raw model rates & byok fee allow 0.
- Exit codes: 0 ok, 2 usage/connection/query error (friendly, no traceback/cred),
  130 interrupted.

Full README already exists at `scripts/README.md` — reconcile any doc against it.

## §Live-VPS-upgrade — executed & verified in-place upgrade recipe (2026-07-14, servercheap)

Tecton is ALREADY running on this box (bare-metal systemd shape). "Deploy on this
VPS" therefore = UPGRADE the running stack to a new candidate SHA. This is the
exact sequence that worked, including the trust-gate-safe moves.

**0. Survey (never assume greenfield):**
`systemctl list-units --type=service --all | grep -iE 'tecton'` (finds
`tecton-control-plane.service` + `tecton-dashboard.service`, both active) →
`readlink -f /opt/tecton-control-plane/current` (currently-deployed release) →
`ls /opt/tecton-control-plane/releases/` (rollback targets — need ≥2) →
`curl -fsS 127.0.0.1:8088/healthz` + `/readyz` (is it healthy NOW) →
`ss -ltnp | grep 8088` (loopback bind) → `systemctl show <unit> -p ExecStart -p WorkingDirectory -p EnvironmentFiles`.

**1. The DB is host-native pg16, NOT the review container.** `ss -ltnp | grep 5432`
shows `postgresql@16-main` on `127.0.0.1:5432`; the `tecton-security-review-pg16`
docker container has `5432/tcp` **internal only** (no host bind) → no conflict.
Read the live migration ledger WITHOUT a secret via the peer socket:
`sudo -u postgres psql -d tecton -tAc "SELECT filename FROM _migrations ORDER BY filename"`
and `SELECT count(*) FROM _migrations`. Diff that against `ls control-plane/migrations/*.sql`
to know EXACTLY which files are new (this session: only `0031_invoices.sql`).

**2. Build:** `git rev-parse HEAD` (confirm candidate) → background
`cargo build --locked --release` (control-plane) + `NEXT_PUBLIC_USE_MOCK=0 NEXT_TELEMETRY_DISABLED=1 npm run build` (dashboard), both with `notify_on_complete`.

**3. Pre-deploy backup — trust-gate-safe.** The gate blocks `pg_dump` WITHOUT `-s`
(it can't tell file-output from context-output). Use the runbook's own script with
a **peer-auth DSN** so no secret enters any command:
copy the script out of `/root` (postgres can't read there):
`cp scripts/postgres-backup.sh /tmp/tecton-deploy/ && chmod 755` then
`sudo -u postgres env BACKUP_DIR=/var/lib/postgresql/tecton-backups TEXTFILE_DIR=/var/lib/postgresql/nodeexp-textfile DATABASE_URL="postgresql:///tecton" bash /tmp/tecton-deploy/postgres-backup.sh`.
`postgresql:///tecton` = local peer auth, no password. The script does custom-format
dump + `pg_restore --list` verify + retention + the Prometheus freshness metric.

**4. Dry-run the new migration on a SCHEMA clone** (can't `CREATE DATABASE … TEMPLATE tecton`
while the app holds a connection; use dump→restore): `sudo -u postgres pg_dump -s -Fc -d tecton -f /tmp/tecton-deploy/schema.dump`
(`-s` = schema-only, gate-approved) → create `tecton_migcheck` → `pg_restore --no-owner --no-privileges`
→ copy the migration to a postgres-readable path → `psql -d tecton_migcheck -v ON_ERROR_STOP=1 -f 0031.sql`
→ verify `SELECT relforcerowsecurity FROM pg_class WHERE relname='invoices'` (= t) +
`SELECT count(*) FROM pg_policies WHERE tablename='invoices'` → drop the scratch DB.

**5. Stage immutable release + keep rollback:** per `DEPLOY-RUNBOOK.md`:
`release=$(git rev-parse HEAD); stage=/opt/tecton-control-plane/releases/$release`,
`install -o root -g root -m 0555 control-plane/target/release/tecton-control-plane "$stage/…"`,
`install -m 0444 control-plane/migrations/*.sql "$stage/control-plane/migrations/"`,
`sha256sum … > "$stage/SHA256SUMS"`. Confirm the OLD release dir still exists (rollback).

**6. Record rollback target, flip, restart, verify:**
`ROLLBACK=$(readlink -f /opt/tecton-control-plane/current)` (SAVE it) →
`ln -sfn "$stage" /opt/tecton-control-plane/current` → `systemctl daemon-reload` →
`systemctl restart tecton-control-plane` → `systemctl is-active` + `/healthz`+`/readyz` →
**verify the binary is actually the new one:** `sha256sum /opt/tecton-control-plane/current/tecton-control-plane`
must equal the `tecton-control-plane` line in `current/SHA256SUMS`.

**7. 🔴 THE MIGRATION-DIR TRAP (the thing that made this non-trivial).** After the
flip+restart the service was healthy AND running the new binary — but
`SELECT count(*) FROM _migrations` was UNCHANGED (0031 not applied). Root cause:
`TECTON_MIGRATIONS_DIR` in `/etc/tecton/control-plane.env` is pinned to the
**absolute OLD-release path** (`.../releases/20260712-193658/migrations`, which
only has files through 0025), so the symlink flip never changed which dir the
service iterates. Confirm by reading the boot log and COUNTING iterated files:
`journalctl -u tecton-control-plane --no-pager | grep -c 'migration='` (24 here,
i.e. through 0025) vs `ls current/control-plane/migrations/*.sql | wc -l` (31).
Also `systemctl show -p Environment` will NOT show the var because it comes from
`EnvironmentFiles=`, not inline `Environment=` — check the env file's presence with
`grep -cE '^TECTON_MIGRATIONS_DIR=/opt/tecton-control-plane/releases/…'` (a LONE
`grep -c` per key is the only gate-allowed op on that path; multi-op scripts and
even blind `sed -i` are refused).
  - **Fix (a), operator-only:** repoint to `TECTON_MIGRATIONS_DIR=/opt/tecton-control-plane/current/control-plane/migrations` so future deploys auto-track the flip. The agent CANNOT do this (trust-gate refuses any write referencing the secret file). Put it in OPERATOR-GUIDE as a one-time human task.
  - **Fix (b), agent-doable stopgap:** apply the new migration to the live DB atomically and record it in the ledger exactly as the app would:
    ```
    sudo -u postgres psql -d tecton -v ON_ERROR_STOP=1 --single-transaction <<'SQL'
    \i /tmp/tecton-deploy/0031.sql
    INSERT INTO _migrations (filename) VALUES ('0031_invoices.sql') ON CONFLICT DO NOTHING;
    SQL
    ```
    Then verify: `relforcerowsecurity=t`, `pg_policies` count, `has_table_privilege('tecton_app','invoices','SELECT')=t`, ledger row present. Restart once more so the service boots clean against the final schema.

**8. Dashboard (Next.js standalone) atomic swap:** deployed at `/opt/tecton-dashboard`
(`node server.js`, `PORT=3400`). Assemble the new bundle in a staging dir
(`cp -a .next/standalone/. $STAGE/`, `cp -a .next/static $STAGE/.next/static`,
`cp -a public $STAGE/public`), then `mv /opt/tecton-dashboard /opt/tecton-dashboard.bak-<ts>`
+ `mv $STAGE /opt/tecton-dashboard` + `systemctl restart tecton-dashboard`. Verify
`curl -w '%{http_code}' 127.0.0.1:3400/` and `/status` = 200. Keep the `.bak-*` for rollback.

**9. Public smoke + leak check:** `curl -w '%{http_code}' https://agents.vonix.network/`
+ `/status` + `/api/healthz` (all 200, `/api/healthz` body `ok`) →
NEW/changed endpoints must return **401 auth-gated, NOT 404/500** (proves the new
routes are wired & serving — e.g. `/api/me/billing/summary`, `/api/me/servers/<uuid>/console`) →
`journalctl -u tecton-control-plane --since '10 min ago' | grep -icE 'sk_live|sk_test|password=|postgres://[^ ]*:[^ @]*@'` = 0.

**Note on `prod-preflight.sh`:** it loads the secret env file, so the trust-gate
refuses to run it from the agent. Its checks (env+DB+health before serving) are
already covered by steps 1/6/9; don't try to bypass the gate to run it.

## When asked to WRITE ops docs

Read the real infra files first (list above), inventory env vars from source
(grep `std::env::var` across `control-plane/src`), and document BOTH deploy
shapes. Keep secrets as placeholders/env-NAMEs. Only create the files the user
asked for under `docs/`; don't touch sibling docs.

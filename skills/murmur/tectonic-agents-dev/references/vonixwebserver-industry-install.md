# VonixWebserver industry-grade install (post-staging, pre-cutover)

Companion to `references/vonixwebserver-migration-install.md` (integrity + DB restore).
This file covers **bring-up through local-edge ready** without public cutover.
Evidence example (2026-07-23): `/root/FinalizeTectonic.STATUS.md`.

Handoff status shape:
`MIGRATABLE_FLOOR=PASS · INDUSTRY_INSTALL=LOCAL_EDGE_READY · PUBLIC_CUTOVER=NOT_DONE · OLD_ORIGIN_STILL_LIVE`

## Non-negotiables
- Never print `/etc/tecton/control-plane.env` values (or any secret).
- Keep **old origin live** until owner pins cutover authority + rollback window.
- CP/dashboard bind **127.0.0.1 only**; public edge via nginx.
- Never expose `/api/metrics` (return 404 at nginx).
- Soft-live ≠ paying customers; refuse casual `sk_live_` unlock.

## Ordered path (after digests + DB floor green)

### 1) Secrets pull (names only in chat)
- Env expected by unit: `EnvironmentFile=/etc/tecton/control-plane.env`.
- Required names: `DATABASE_URL` (tecton_admin BYPASSRLS), `TENANT_DATABASE_URL` (tecton_app NOBYPASSRLS),
  `TECTON_KEK`, `TECTON_BIND_ADDR=127.0.0.1:8088`,
  `TECTON_MIGRATIONS_DIR=/opt/tecton-control-plane/current/control-plane/migrations`.
- Prefer pull from old origin over regenerating `TECTON_KEK` (regenerating wipes encrypted tenant secrets).
- SSH host alias `sc` may still say `HostName servercheap` — DNS often fails on the new host.
  Fix `HostName` to the **owner-provided IP**, verify key (`id_claude_vps` or agreed key),
  then `scp` the env file **without cat/type**. Validate with **name presence + redacted DSN shape** only:
  `sed -E 's#(postgres(ql)?://[^:]+):[^@]+@#\1:***@#'`.
- After land: `chmod 600` + `chown root:root`; auth-smoke both DSNs with psql without printing passwords.
  App role without tenant context must see **0 rows** on RLS tables (e.g. `tenants`).

### 2) Migrations dir trap (hits every origin-cloned env)
- Cloned env often pins `TECTON_MIGRATIONS_DIR` to an **absolute old release path** that does not exist here.
- Symptom: CP crash loop / `reading migrations dir … No such file or directory`.
- Fix (values never echoed): rewrite **only that one line** to
  `/opt/tecton-control-plane/current/control-plane/migrations` so future symlink flips track.
- Verify with lone `grep -c` of the expected path, not dumping the file.
- CP applies pending migrations on boot → ledger lag of one idempotent migration is OK if SQL is read.

### 3) Control-plane + preflight honesty
- `systemctl enable --now tecton-control-plane` only after env+DB ready.
- Gate: `curl -fsS http://127.0.0.1:8088/{healthz,readyz}` → 200; ledger count matches expected.
- `scripts/prod-preflight.sh` hard-requires `STRIPE_SECRET_KEY` + `STRIPE_WEBHOOK_SECRET`.
  Soft-live / origin without Stripe will fail closed — document **PARTIAL**, do **not** invent keys.
  Stripe test inject is a later owner-gated slice (`scripts/inject-stripe-env.py`).

### 4) Dashboard: MemoryDenyWriteExecute vs Node/V8
- Packaged `tecton-dashboard.service` sets `MemoryDenyWriteExecute=true`.
- Node 22 / Next standalone **will SIGTRAP** (V8 JIT needs W+X): journal shows
  `Check failed: 12 == (*__errno_location ())` + `status=5/TRAP` / core-dump.
- Prove: same user/env `node server.js` outside systemd works on 3400.
- Fix: drop-in only — keep all other hardening:
  `/etc/systemd/system/tecton-dashboard.service.d/10-node-jit.conf`
  ```
  [Service]
  MemoryDenyWriteExecute=false
  ```
  then `daemon-reload`, `reset-failed`, `start`.
- Loopback gates: `/` `/status` `/roadmap` 200 **and every referenced `/_next/static/*` asset 200**.
  Scrape HTML for asset refs and probe each (P11 packager usually copies static; still verify).

### 5) Postgres grants after `--no-owner --no-privileges` restore
- Logical restore without ACLs leaves tables **owner postgres / no GRANTs**.
- Symptom: backup `pg_dump` as tecton_admin → `permission denied for table …`.
- Re-grant industry two-role model (admin full; app DML; default privileges for future objects).
  Do this as postgres superuser on DB `tecton`.

### 6) RLS holes the drill must catch
- Tenant-scoped tables (`tenant_id` column) need **ENABLE + FORCE** RLS and `tenant_isolation`
  policy matching:
  `tenant_id = (current_setting('app.current_tenant', true))::uuid` (USING + WITH CHECK).
- Seen missing on ship dump: `stripe_checkout_claims`, `stripe_customer_bindings`,
  `stripe_topup_claims`. Patch with ENABLE/FORCE + policy, then take a **new** backup before drill exit criteria.

### 7) Backup timer + restore drill (PG18 host)
- Repo scripts: `scripts/postgres-backup.sh`, `scripts/postgres-restore-drill.sh`.
- Install under `/usr/local/sbin/`, oneshot service + daily timer; `EnvironmentFile=` for DATABASE_URL only.
- Backup dir `/var/backups/tecton` mode 0700; dumps 0600 with companion `.sha256`.
- Drill needs a **readable copy** of the dump for the postgres user (`cp` + `chmod 644` temp; wipe after).
- **PG18 catalog**, not PG16: `pg_tables.forcerowsecurity` does **not** exist.
  Drill SQL must use `pg_class.relrowsecurity` / `relforcerowsecurity` (join `pg_namespace`).
- Offsite destination is a separate owner decision — mark LOCAL_ONLY until configured.
- Journal scrub: no DSN passwords / KEK / `sk_*` in unit journals.

### 8) nginx edge on VonixWebserver (pre-DNS)
- Live host often has **both :80 and :443** with LE for `vonix.network` — do not assume HTTP-only forever.
- For `tectonicagents.net` **before cutover**:
  - Prefer **LE via dns-cloudflare** when `/etc/letsencrypt/cloudflare.ini` exists (`certbot certonly --dns-cloudflare … -d tectonicagents.net -d www.tectonicagents.net`). This does **not** require origin flip.
  - Fallback only: local self-signed under `/etc/ssl/tecton/` for host-header proofs; swap to LE fullchain/privkey when issued.
  - Vhost must: `/` → 3400, `/api/` strip-proxy → 8088 (include P11 snippet semantics), `/api/metrics` → 404.
  - Prove with `curl --resolve tectonicagents.net:443:127.0.0.1 https://tectonicagents.net/...` **without** Cloudflare flip (system CA works once LE is real).
- Leave unrelated sites + default catch-all alone unless owner explicitly wants unknown-host non-2xx changed
  (current Vonix catch-all HTML may return 200; handoff preference ≠ automatic rewrite).

### 9) DNS / cutover geometry (evidence 2026-07-23)
- Public DNS (orange-cloud): `tectonicagents.net` and `*.tectonicagents.net` are **CNAME → `connect.vonix.network`** (proxied).
- Actual origin A record lives on zone `vonix.network`: **`connect.vonix.network` A** → old origin IP (often DNS-only).
- Dedicated this-host marker may already exist: `web.1.connect.vonix.network` A → VonixWebserver IP.
- Cutover action (only with owner GO): update the **`connect.vonix.network` A** content to this host IP; keep old origin warm for rollback.
- Snapshot first: write `/root/FinalizeTectonic.CF-SNAPSHOT.json` (record ids, content, proxied flags). Token: dns-cloudflare credentials often work for zone DNS when broader Hermes CF tokens 403 on `/zones`.
- Acceptance of local proofs ≠ permission to flip origin.

### 10) Offsite backups (VonixStorage)
- SSH Host aliases in unit `Environment=` can get **lowercased** by systemd → `VonixStorage` becomes unresolvable `vonixstorage`. Prefer **numeric IP** + explicit `IdentityFile` in the offsite script (`OFFSITE_IP=…`), not bare Host aliases.
- `sha256sum -c` must run with CWD = backup dir when side files list bare filenames.
- Chain offsite via `OnSuccess=` of the local backup oneshot; do **not** use hard `Requires=` of a failing self-named service.
- Remote verify after rsync; dump mode 600 on both sides.

### 11) Full reset vs migrate-in-place
- If owner wants **fresh DB + new KEK** and only settings/agent-training catalogs retained: follow **`references/vonixwebserver-fresh-reset.md`**.
- Never open old env values into the agent/upstream during that path; generate secrets on-disk only.
- Destructive reset needs **explicit owner approval**; approval-timeout ⇒ stop, do not rephrase/retry.

## Status file
Keep `/root/FinalizeTectonic.STATUS.md` (and copy under `/opt/tecton-migration/` if useful)
to pass/fail + digests + blockers only — no process novels.

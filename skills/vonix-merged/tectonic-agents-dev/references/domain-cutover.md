# Tectonic Agents — domain / origin cutover (tectonicagents.net)

Primary public host: **https://tectonicagents.net**  
Legacy host: **https://agents.vonix.network** (expect 301 → new host; do not rely on POST through the redirect)

This file covers **two** cutover shapes:

1. **Host-name / URL config cutover** (same machine, fix PUBLIC_BASE_URL etc.)
2. **Origin migration cutover** (old VPS → VonixWebserver) — the hard path

Live evidence from the 2026-07-25 VonixWebserver cutover is summarized at the bottom; prefer live probes over that snapshot.

---

## Origin migration cutover (old VPS → new host)

### Authority model

- Owner chat **“cutover approved”** authorizes the *intent* and careful preparation.
- It does **not** authorize a DNS/origin flip while **DB parity** or **edge identity** gates fail.
- Fail closed with `E-EVIDENCE` / `E-AUTHORITY` rather than flipping on a half-empty DB.
- Keep old origin **warm** through the post-cutover rollback window. Never stop old origin as part of first flip.

### Preflight order (do not skip)

1. **Local edge on NEW host** (before any DNS change)
   - `tecton-control-plane` + `tecton-dashboard` active; binds **only** `127.0.0.1:8088` / `127.0.0.1:3400`
   - Loopback: `/healthz` + `/readyz` 200; dash `/` `/status` `/roadmap` 200
   - nginx site enabled with LE (or proven cert) for `tectonicagents.net`
   - Host-header proofs via `--resolve tectonicagents.net:443:<NEW_IP>`:
     - `/` `/status` `/roadmap` `/api/healthz` `/api/readyz` → 200
     - `/api/metrics` → **404**
   - Static: extract `/_next/static/...` from homepage HTML; **all** → 200 (use `-L`, strip junk from regex captures)
   - Digests for migratable package / release / dump if those artifacts are the install source

2. **Who does Cloudflare serve right now?**
   - Compare **body SHA-256** of:
     - public `https://tectonicagents.net/`
     - `--resolve tectonicagents.net:443:<OLD_IP>`
     - `--resolve tectonicagents.net:443:<NEW_IP>`
   - Match public→old or public→new is the truth. Do not trust “CF IPs in dig” alone (always orange-cloud).
   - nginx Server header versions (e.g. 1.24 vs 1.28) are a weak secondary signal only.

3. **DB parity (exact counts — never `pg_stat` estimates)**
   - `pg_stat_user_tables.n_live_tup` / `reltuples` **lied** in the 2026-07-25 run (showed ~11 users while `count(*)=0`).
   - Always:

```sql
SELECT 'tenants', count(*) FROM tenants
UNION ALL SELECT 'users', count(*) FROM users
UNION ALL SELECT 'sessions', count(*) FROM sessions
UNION ALL SELECT 'memberships', count(*) FROM memberships
UNION ALL SELECT 'org_profiles', count(*) FROM org_profiles
UNION ALL SELECT 'credit_wallets', count(*) FROM credit_wallets
UNION ALL SELECT 'kb_entries', count(*) FROM kb_entries
-- add other product tables as needed
ORDER BY 1;
```

   - On **both** old (`ssh sc` / old host) and new.
   - If new is missing tenant/user/session/wallet/billing rows that old has → **block DNS** until resync.
   - If new has **more** curated global rows (e.g. `kb_entries`, `shared_skills`) than old, do **not** blindly full-restore old over new — prefer targeted tenant/user tables.

4. **Env key parity (names + safe values only)**
   - Never print secrets. List keys; for safe keys print values:

```text
SAFE: PUBLIC_BASE_URL, TECTON_CHECKOUT_BASE_URL, TECTON_BIND_ADDR,
      TECTON_MIGRATIONS_DIR, RUST_LOG, SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_USER
SECRET lens only: DATABASE_URL, TENANT_DATABASE_URL, TECTON_KEK,
      TECTON_ADMIN_TOKEN, TECTON_INTERNAL_SECRET, STRIPE_*, SMTP_PASSWORD
```

   - Required at flip time on new:
     - `PUBLIC_BASE_URL=https://tectonicagents.net`
     - `TECTON_CHECKOUT_BASE_URL=https://tectonicagents.net`
     - `TECTON_MIGRATIONS_DIR` → **current** release migrations (not retired old release path)
     - SMTP_* if product mail must work immediately after flip
   - Copy missing non-DB secrets from old via secure path (ssh + file write as root:root 0600). Restart CP after env change; re-check healthz/readyz.
   - Different `TECTON_KEK` / admin tokens between hosts is expected if new was independently provisioned — do **not** overwrite KEK casually (encrypts tenant secrets).

5. **Cloudflare API vs dashboard**
   - Token may live in `/etc/environment` as `CLOUDFLARE_API_TOKEN`.
   - **`/user/tokens/verify` = active does not mean zone DNS works.**
   - Common failure: HTTP **9109** “Cannot use the access token from location …” (IP allowlist) or **401** on `/zones/{id}/dns_records`.
   - If API cannot list/edit DNS: **owner dashboard flip is a valid cutover path**. Do not invent records. Ask owner to set apex (+www) A → **new public IP**, proxied, then reply so you can verify.
   - Zone id may be cached non-secret at `/etc/tecton/cf-zone-tectonicagents.id`.
   - Never paste tokens into Discord. Prefer “unlock IP `65.75.200.189` on existing token” over a new chat-pasted secret.

### Targeted DB resync (when only a few rows differ)

Full `pg_restore` of a single table into an empty DB often fails (missing enums/types). Prefer:

1. On old: `pg_dump --data-only --inserts --column-inserts -t tenants -t org_profiles` (and any other missing tables).
2. Backup new’s current rows of those tables first.
3. On new live DB, explicit `INSERT ... ON CONFLICT DO NOTHING` with `search_path=public` inside a transaction (avoid dump `SET` noise breaking the session).
4. Verify with exact `count(*)` + slug/status readback.
5. Confirm RLS still `ENABLE` + `FORCE` on touched tables.
6. Keep artifacts under `/opt/tecton-migration/cutover-resync/` with timestamps + sha256.

Do **not** treat “old Hermes agent” as available: old `hermes-gateway` may be inactive. Use **SSH structural inspection** (systemctl, psql counts, env key names, release symlinks).

### DNS flip + post-cutover verification

After owner confirms DNS flip (or API flip succeeds):

| Check | Expect |
|------|--------|
| Public `/` body sha | **equals NEW** host-header body sha; **not** old |
| Public `/` `/status` `/roadmap` | 200 |
| Public `/api/healthz` `/api/readyz` | 200 |
| Public `/api/metrics` | **404** |
| Public `/_next/static/*` from homepage | all 200 |
| `https://agents.vonix.network/` | **301** → `https://tectonicagents.net/` |
| Loopback services | still active; healthz/readyz 200 |
| Old origin direct `--resolve ...:OLD_IP` healthz | still 200 (warm rollback) |

Record pass/fail + shas in:

- `/opt/tecton-migration/FinalizeTectonic.STATUS.md`
- `/opt/tecton-migration/.workflow/TECTON-PUBLIC-CUTOVER-*-verify.json` (or successor pin)

### Rollback

```text
1. Cloudflare A/AAAA for tectonicagents.net (+www) → OLD_IP (keep proxied)
2. Do NOT destroy new host stack during rollback window
3. Optional: disable new nginx site only if new must stop answering host-header tests
```

### Explicit non-goals of first web cutover

- Stripe test/live inject (soft-live ≠ paying customers)
- Offsite backup destination
- Tenant runtime / agent VPS split
- Old origin decommission

---

## Host-name / URL config cutover (same machine)

### Already-live (ops plane)

- Nginx/TLS terminate on `tectonicagents.net`
- Dashboard: `tecton-dashboard.service` → `127.0.0.1:3400` (Next standalone `server.js`)
- Control-plane: `tecton-control-plane.service` behind same-origin `/api/` proxy
- Auth cookies are path-scoped (no Domain pin) — host rename alone does not break sessions
- Dashboard uses same-origin `/api` (relative) — **no rebuild required** for host-only cutover unless `NEXT_PUBLIC_CONTROL_PLANE_URL` was baked absolute to the old host

### Runtime must-fix checklist (behavior, not cosmetics)

1. **`PUBLIC_BASE_URL=https://tectonicagents.net`** in `/etc/tecton/control-plane.env`  
   - Code default in `control-plane/src/email/mod.rs` is still `https://agents.vonix.network` when unset.  
   - Used to build verification / invite / reset links in email.  
   - As of cutover audit: **env key was missing** → emails still pointed at legacy host.

2. **`TECTON_CHECKOUT_BASE_URL=https://tectonicagents.net`**  
   - Already set live in cutover audit.  
   - Code defaults in `billing/checkout.rs` + `billing/console.rs` still fall back to legacy host if unset — keep env authoritative.

3. **Stripe webhook endpoint (Dashboard, not code)**  
   - Must be the **new host** absolute URL: `https://tectonicagents.net/api/billing/webhook`  
   - Stripe webhooks are POST; **do not leave only the legacy host if it 301s** — signature/body can break across redirects. Dual-register during transition if needed, then drop old.

4. **SMTP from-address**  
   - Live env: `SMTP_FROM=support@vonix.network` (ok if SPF/DKIM is on vonix.network).  
   - DB `platform_settings.smtp_from` was still `noreply@agents.vonix.network` in cutover audit — update the row if product mail should not advertise the old host.  
   - Code defaults also mention `noreply@agents.vonix.network` / `no-reply@agents.vonix.network`.

5. **Email DNS** only if sending as `@tectonicagents.net` (SPF/DKIM/DMARC). Skip if staying on `@vonix.network`.

6. **OAuth redirect allowlists** (Discord/etc.) if any app registration still lists only `agents.vonix.network`.

### Repo cleanup (next rebuild / PR — not required to “open the site”)

Hardcoded legacy host / defaults to flip when convenient:

- `control-plane/src/email/mod.rs` — `PUBLIC_BASE_URL` default + from defaults + unit asserting old default
- `control-plane/src/billing/checkout.rs`, `billing/console.rs` — checkout base defaults
- `control-plane/migrations/0036_*` seed `smtp_from` (historical; prefer live row update over rewriting applied migrations)
- Dashboard UI copy: settings slug helper `agents.vonix.network/{slug}`, marketing/page strings
- `dashboard/public/.well-known/security.txt`
- Examples/docs: `.env.example`, `docker-compose.yml`, Caddy/nginx comments, `AGENTS.md`

### Safe inspection patterns

- **Never** `cat`/`grep -A` full env files that hold secrets. Structure-only: list **keys**, or print non-secret keys only (PUBLIC/CHECKOUT/SMTP_HOST/FROM/PORT). Values for `*_SECRET`, `*_KEY`, `*_TOKEN`, `DATABASE_URL` → report `<set len=N>` only.
- Confirm live unit env via `systemctl cat tecton-dashboard.service` / `tecton-control-plane.service` (unit text is non-secret) + key presence in env file.
- DB: update `platform_settings` via parameterized SQL; never print connection strings.

### Restart after env change

```bash
systemctl restart tecton-control-plane.service
# dashboard only if NEXT_PUBLIC_* or static host copy changed
systemctl restart tecton-dashboard.service
```

Verify:

- `curl -sI https://tectonicagents.net` → 200/3xx on new cert host
- `curl -sI https://agents.vonix.network` → 301 to new host
- Checkout success/cancel URLs and a test email link host == `tectonicagents.net` when `PUBLIC_BASE_URL` set
- Stripe CLI/dashboard delivery to `/api/billing/webhook` on new host (sig verify OK)

### What does NOT need a domain change

- Core API/business logic, RLS, pricing tables
- Cookie auth model (no Domain attribute)
- Relative dashboard → API routing
- Full product rewrite / full rebuild for host-only ops cutover

---

## 2026-07-25 VonixWebserver snapshot (historical)

| Item | Value |
|------|--------|
| New host | `65.75.200.189` (webserver) |
| Old host | `65.75.201.39` (servercheap, `ssh sc`) |
| Release | `c671d226…-next16-p11` |
| Cutover result | **PASS** — public body sha matched new; paths/static/agents 301 OK; old left warm |
| Pre-flip blocker fixed | new `tenants=0` → synced `t-85f1e21cebff` + `org_profiles`; SMTP_* copied from old |
| CF API | token verify active; zone DNS still IP-allowlist blocked — owner dashboard flip used |
| Status file | `/opt/tecton-migration/FinalizeTectonic.STATUS.md` |

Re-probe live state before trusting this table in a later session.

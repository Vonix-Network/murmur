# Tectonic Agents — Naming & Admin Pattern Reference

## "Free" tier is PAYG BYOK — never call it "Free"

The zero-monthly-fee tier charges `$0.0005/action` platform fee. Calling it "Free" misleads users who expect zero cost; they'll need a payment method before any agents run.

**Correct naming everywhere in the codebase:**
- Tier name: "PAYG BYOK" (not "Free")
- Pricing card display: `amount: 'PAYG BYOK'`, `sub: '$0.0005 / action · no monthly fee'`
- CTA button: "Start with PAYG BYOK" (never "Start free")
- Feature bullet: `$0.0005 platform fee per completed action` (explicit)
- Landing page sublines: "Start on PAYG BYOK — bring your own key, no monthly fee"
- Never use "No card required" — misleading since billing is needed for actions

## Admin Dashboard (added commit 9dda5d5, 2026-07-19)

**Route group:** `dashboard/src/app/admin/`
**API prefix:** `/admin/*` — all routes require `AdminUser` extractor

### Auth security invariants (SOL-verified)
1. Every `/admin/*` handler MUST use `AdminUser` extractor → 401 unauthed, 403 non-admin
2. `AdminUser` fails closed on DB errors (does not grant access)
3. All admin queries use `admin_pool` (BYPASSRLS) — never the tenant RLS pool
4. Dashboard: `middleware.ts` checks session cookie BEFORE serving any admin HTML (client-only auth guard is insufficient — serves 200 to unauthenticated requests)

### Audit log atomicity (H-01 from SOL audit — Critical pattern)
Every mutating admin handler MUST write to `admin_audit_log` **inside the same DB transaction** as the mutation. The `write_audit`/`audit_in_tx` function should accept `&mut Transaction<'_, Postgres>`, not `&PgPool`. If audit insert fails → entire mutation rolls back. Non-transactional audit = silent unlogged changes.

### Ban enforcement (M-01 from SOL audit)
`AuthedUser` extractor must check `banned_at IS NULL` in session lookup query. Ban + session-revoke in two separate autocommit ops creates a race. Fix: `AND u.banned_at IS NULL` in session JOIN, return 403 (not 401) for banned users.

### Last-admin race (M-02)
Use `SELECT pg_advisory_xact_lock(constant)` inside the transaction before admin-count check + mutation. Recheck count after lock, abort if result would reach zero.

### Rate limiter key (M-03)
Key admin mutation rate limiter on `admin.user_id` (authenticated identity), not `ClientIp` (spoofable via X-Forwarded-For).

### Credit delta bounds (M-04)
Define `MAX_ADMIN_CREDIT_DELTA` and `MAX_ADMIN_WALLET_BALANCE` constants. `checked_add` alone does not prevent assigning i64::MAX credits.

### CSV formula injection (M-06)
Any CSV export with tenant-controlled fields needs RFC 4180 escaping AND formula neutralization (prefix `=`, `+`, `-`, `@` leading values with `'`).

### Settings key allowlist (L-01)
`PUT /admin/settings/:key` must validate against an explicit allowlist, not just a format regex. Secret keys (smtp_pass) must never appear in audit log `detail` — redact to `[REDACTED]`.

## Signup Gate

Controlled by `platform_settings` key `signup_enabled`:
- Value `'false'` → `POST /auth/signup` returns 503
- Missing row or any other value → open (safe default for fresh installs)
- Hot-toggleable via DB upsert — no service restart needed
- Admin account creation: `python3 scripts/tecton-tui.py` (uses admin pool directly, bypasses HTTP signup route)

## Release Binary Deploy

`scripts/restage-control-plane.sh` deploys the **debug** binary. Always follow with:
```bash
CUR=$(readlink -f /opt/tecton-control-plane/current)
install -m 0755 control-plane/target/release/tecton-control-plane "$CUR/tecton-control-plane"
chown tecton:tecton "$CUR/tecton-control-plane"
systemctl restart tecton-control-plane
```

## Routera / Codex Invocation (security audit work)

Use the wrapper script — never hardcode credentials:
```bash
python3 /tmp/run-codex-routera.py exec \
  -m openai/gpt-5.6-terra \   # or openai/gpt-5.6-sol for SOL
  -c model_provider=routera \
  --dangerously-bypass-approvals-and-sandbox \
  "$(cat .workflow/fix-spec.md)" > /tmp/fixes.log 2>&1
```

Model IDs (always use full prefixed form — bare names return 404):
- SOL: `openai/gpt-5.6-sol`
- Terra: `openai/gpt-5.6-terra`
- Luna: `openai/gpt-5.6-luna`
- Grok: `xai/grok-4.5`

Invalid Codex CLI flags (exit code 2): `--reasoning-effort`, `--sandbox read-only`, `--ephemeral`

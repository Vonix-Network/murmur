# Secure Venary PAT auth model (2026-08-05)

## Why it existed
UI/backend could mint `admin_api_keys` rows, but `authenticateToken` only ran `jwt.verify`. Stored Hermes `VENARY_ADMIN_KEY` (`vny_pat_*`) always got `401 Invalid or expired token`.

## Core design (Opus-reviewed)
- **Storage:** `token_hash = sha256(plaintext)`; plaintext never stored; mint uses `crypto.randomBytes(32).toString('base64url')` → `vny_pat_` + 43 chars.
- **Auth path:** Bearer-only PAT (cookie-sourced `vny_pat_*` rejected). Format gate before DB. Lookup by hash; require exactly one non-revoked row; expiry evaluated in JS over TEXT ISO (portable).
- **Identity:** `req.user = {id, username}` mirrors JWT login payload; `req.apiKey` has id/name/prefix/scopes only; `req.authMethod = 'pat'|'jwt'`.
- **Least privilege:** `adminPerms = rolePerms ∩ scopes`. PAT success responses must pass `requireAdminScoped` (`enforcePatScopeGate`). Unscoped admin handlers fail closed for PAT.
- **No self-upgrade:** `denyPat` on mint/revoke, reauth, impersonate start, role change, password reset, `/api/auth/refresh`, change-password, 2FA setup/verify. Module-local ptero/minecraft `requireAdmin` also deny PAT.
- **last_used:** fire-and-forget + 60s throttle; use `req.ip` only.
- **Logging:** never log Authorization, plaintext, or hash. Auth failures share JWT error body where possible.

## Files
- `server/services/admin-api-key-auth.js` (+ unit tests)
- `server/middleware/auth.js`
- `server/middleware/admin.js`
- `server/modules/admin/api-keys.js`, `reauth.js`, `impersonate.js`, `index.js`
- `server/modules/auth/index.js`, `twofa.js`
- `server/modules/minecraft/index.js`, `pterodactyl/index.js` (local role gates)

## Known residual
- PAT is for **scoped** automation routes. If a new unscoped admin handler is added without `requireAdminScoped`, gate blocks success — keep adding explicit scopes for intended PAT tools.
- Streaming/SSE responses that set headers before end need explicit scope gates (current admin surfaces are buffered JSON).

## Env wiring for Hermes
- Canonical: `VENARY_ADMIN_KEY` in `~/.hermes/.env` (and/or config env bridge).
- Discord write-only: `/hermes-env VENARY_ADMIN_KEY <token>` via plugin `venary-config` (no read/get, no value echo).
- Do not invent `VENARY_ADMIN_TOKEN` unless code is updated to accept it as an alias.

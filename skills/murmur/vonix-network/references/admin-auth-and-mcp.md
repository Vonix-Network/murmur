# Venary admin auth, PAT, audit, and admin-MCP — what's already built

Use this before designing any "industry-grade" admin/auth/MCP work on Venary.
It's all already in place — don't re-architect it, extend it.

## Source of truth
- `references/ADMIN_API_KEYS_PLAN.md` in the Venary repo — full design doc with
  phase tracker. Phases 1–4 are SHIPPED as of mid-2026. Read it first before
  proposing anything in this space.

## Stack at a glance

### JWT lifecycle (`server/middleware/auth.js`)
- `signToken`: 7-day cookie session (`venary_token` on `.vonix.network` scope).
- `signAdminToken`: 2-hour post-2FA admin session.
- `signPre2faToken`: 5-minute pre-2FA challenge token.
- `signReauthToken`: 5-minute reauth challenge (kept as no-op middleware now —
  operator found per-action reauth too disruptive; `requireReauth` is a pass-through).
- Secret resolution: `Config.resolveJwtSecret()` — env `JWT_SECRET` wins over
  `data/config.json`. Hard-fails on missing/short secret.

### PAT layer (Personal Access Tokens)
- Token format: `vk_live_<32-hex>` (constant `TOKEN_PREFIX = 'vk_live_'`).
- Storage: `admin_api_keys` table — hashed token, scopes JSON, `allowed_ips`,
  `expires_at`, `last_used_at`, `last_used_ip`, `revoked_at`, `revoked_by`.
  Plaintext is shown ONCE at mint and never again.
- Service: `server/services/admin-api-keys.js` — `mint`, `verify`, `listForUser`,
  `listAll`, `revoke`, `touchLastUsed` (debounced), `availableScopesFor`.
- Routers: `me` mounted at `/api/admin/me/api-keys` (own tokens),
  `all` mounted at `/api/admin/api-keys` (superadmin: forensic view + revoke-any).
- Mint hard rules:
  - PATs CANNOT mint sibling tokens (interactive session required).
  - Max 5 mints per user per 24h.
  - 2-year hard expiry cap.
  - Scope set is intersected with the granting admin's CURRENT role perms at
    verify time — a leaked PAT can never gain perms by waiting.

### Auth middleware (`authenticateToken`)
Routes that mount `authenticateToken` accept BOTH:
1. `Authorization: Bearer <JWT>` or `venary_token` cookie → JWT path.
2. `Authorization: Bearer vk_live_...` → PAT path. Sets `req.apiKey = { id, scopes }`
   in addition to `req.user`.

Downstream middleware doesn't need to know which path was used.

### RBAC + scope gating (`server/middleware/admin.js`)
- `loadAdminPerms`: decorates req with `req.userRole` + `req.adminPerms` (Set).
  Normalizes legacy `moderator` → `mod`.
- `requireAdminScoped(permKey)`: enforces (a) admin-tier role, (b) role has the
  perm, AND (c) if request came via PAT, the TOKEN ALSO carries the scope.
  This last check is what makes scoped PATs safe.
- `requireAdmin` (in `auth.js`, not admin.js) is the COARSE gate — admin role
  required, no per-perm check. **Avoid in new code; prefer `requireAdminScoped`.**

### Audit attribution (`server/services/audit.js`)
- Every admin mutation calls `audit({ req, action, targetType, targetId, before, after })`.
- Migration 024 added `actor_token_id` column — PAT-driven actions render as
  "User via token-name" in the audit viewer.

### Admin-MCP (Phase 4) — `server/modules/admin/mcp.js`
- Mount: `/api/admin/mcp/tools` (discovery), `/api/admin/mcp/tool/:name` (invoke).
- Hard-gates: `patOnly` (refuses JWT sessions) + `requireAdminScoped('infra.mcp_invoke')`.
- Currently proxies to `velt-mcp/tools` registry only — does NOT yet expose
  Discord, TempVoice, or moderation tools. Extending this registry is the
  shape for adding new MCP tool sources, NOT building a parallel server.
- Audit is doubled: writes `velt_mcp_audit` row + `admin_audit_log` row with
  `actor_token_id`. Kill-switch and per-tool `requires_flag` checks still apply.

### Rate-limit + slow-down (`server/middleware/security.js`)
- Helmet CSP with `formAction: ['self', 'https://*.vonix.network']` — required
  for OIDC consent across subdomains.
- HPP whitelist: `tags, ids, roles, games`.
- Slow-downs: auth (5-attempt grace, 500ms step), reset (3 / 1s), upload (10 / 200ms).
- Rate-limits: `auth: 20/15min`, `api: 300/min`, `userEnum: 60/15min`, `friendReq: 10/min`.

## Standing rules for new admin work

1. **Per-route scope gating, not coarse `requireAdmin`.** If you're adding
   admin endpoints (Discord, TempVoice, anything new), each route gets its own
   `requireAdminScoped('<domain>.<verb>')`. The `discord/index.js` router still
   uses coarse `requireAdmin` at parent-mount level — this is a known gap; tighten
   it when you touch it.

2. **New scopes need a migration.** Add to `admin_permissions` rows + seed
   `admin_role_permissions` for `admin`, `superadmin`, `mod` as appropriate.
   See migration 011 / 022 for examples.

3. **Sharp-edge perms stay JWT-only.** `users.delete`, `users.impersonate`,
   `donations.refund` — these are denied at PAT mint time. Don't grant new
   sharp-edge perms to PATs without explicit operator OK.

4. **Hermes Discord/admin ops go through PAT + admin-MCP, not raw sudo.**
   Phase 2 retired the `sudo bash -c 'source /etc/venary.env; ADMIN_USER_ID=…'`
   path. The `venary-admin-api` skill documents the bearer-token flow.

5. **MCP tool registry is the extension point.** To add a new tool surface
   (Discord ops, TempVoice ops, moderation), register it under the
   `velt-mcp/tools` registry pattern OR add a sibling registry under
   `modules/admin-mcp/tools/<domain>.js`. Either way it gets routed through
   `/api/admin/mcp/tool/:name` with the existing audit + kill-switch chain.
   Do not stand up a parallel MCP server.

6. **PAT secret never crosses the wire to Hermes.** When wiring Hermes to MCP,
   the PAT lives in `/etc/venary.env` or `~/.hermes/config/mcp.yaml` env vars
   on the SAME box. Treat per the secret-handling policy in the parent SKILL.md.

## Known gaps (as of last audit, mid-2026)

- `modules/discord/index.js` uses coarse `requireAdmin` at parent — should be
  `requireAdminScoped` per route once the scope vocabulary expands.
- TempVoice REST has no scope gate (inherits from Discord parent).
- Discord REST is missing: DM endpoint, guild-kick, member-roles add/remove,
  channel CRUD, fetch-messages-by-channel.
- Admin-MCP tool registry has zero Discord/TempVoice/moderation tools — only velt.
- PAT `allowed_ips` column exists but no UI to manage it.
- PAT last-used IP tracked but no usage histogram chart.
- Session revocation is stateless (JWT-only) — no "active sessions" viewer.

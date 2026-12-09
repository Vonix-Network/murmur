---
name: venary-admin-api-keys-ops
description: Use when admin API-keys load/mint fails before PAT setup.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/venary-admin-api-keys-ops sha256:4c768e298a72f209; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Venary admin API keys ops

## When to use
- API keys page: **Could not load API keys**
- Create modal: **Mint token** grey after name entered
- Owner will mint PAT themselves; agent must make the page/backend live first
- Preflight before `hermes config set env.VENARY_ADMIN_KEY` / server-list admin calls

Do **not** use this for Discord allowlist thrash or Hermes `/venary-config` enablement unless the owner re-requests that track.

## Owner defaults
- Owner mints in browser after the page is healthy.
- Owner replies **PAT set** (never pastes the token in Discord).
- Agent stores only via `hermes config set env.VENARY_ADMIN_KEY` and verifies **presence**, never value.
- Alternate path, only when the owner explicitly asks the agent to mint server-side (e.g. "can you mint token through the VPS"): use the bootstrap-JWT mint below. Never self-authorize it.

## Live truth ladder
1. **Process age vs candidate age**
   - `systemctl show venary.service -p MainPID -p ActiveEnterTimestamp`
   - Compare to mtime of `server/modules/admin/api-keys.js` and mount line in `server/modules/admin/index.js`:
     `router.use('/me/api-keys', require('./api-keys'));`
   - Process older than candidate → `systemctl restart venary` (not Hermes gateway).
2. **Unauth shell**
   - `GET http://127.0.0.1:3199/api/admin/me/api-keys` → **401** once mounted.
3. **DB structural (no secrets)**
   - `admin_api_keys` table exists.
   - `infra.mcp_invoke` and `discord.configure` in permission catalog; admin/superadmin role maps include mint gate perm.
4. **Authenticated probe (status + counts only)**
   - List **200**, scopes **200**, non-empty scopes.
   - Optional mint **201** + immediate revoke **200**.
   - Never print plaintext/token values in chat.

## Owner-authorized server-side mint (bootstrap admin JWT)

`POST /api/admin/me/api-keys` is wrapped in `denyPat` — a PAT can never mint or renew another PAT, so server-side minting needs a short-lived admin JWT signed with `JWT_SECRET` from `/etc/venary.env`. Use the real API path (audit row, scope validation, hashing) rather than hand-inserting `admin_api_keys` rows.

1. **Pick the owning user from the live DB, not from memory.** Query `users` for `role IN ('admin','superadmin')` and confirm the exact account before minting anything against it.
2. **Confirm the scope keys exist and the role carries them.** `SELECT key, category FROM admin_permissions` — a scope name that is not in the catalogue makes the mint 400 on `validateScopes`.
3. **Sign a 10-minute JWT with the app's own jwt library** (`/var/www/VenaryService/node_modules/jsonwebtoken`), claims `{id: <user uuid>, username, role}`, `algorithm: 'HS256'`. `authenticateToken` assigns the decoded payload to `req.user`, and every admin gate reads `req.user.id` — a token without `id` authenticates but fails every permission check.
4. **Mint and land the plaintext in a 0600 host file, never in stdout.** Write `/root/.pat.tmp` with `mode: 0o600` and print only `id`, `prefix`, length and scopes.
5. **Prove the token before storing it:** one scoped read against a route the scopes allow must return 200. A mint response alone is not evidence the key works.
6. **Move it to the consumer env without echoing:** `ssh host 'cat /root/.pat.tmp' | { IFS= read -r T; printf 'VAR=%s\n' "$T" >> .env; }`, then assert only `grep -c` and value length. Never pass a token as a command argument or leave it in shell history — argv is world-readable on the host.
7. **Clean up:** shred the host temp file, delete the mint script, and cite the `admin_audit_log` row as the record of the mint.

Scope discipline: request the least set the task needs (e.g. `discord.read` + `discord.configure` + `infra.mcp_invoke`); do not add `discord.moderate`, `discord.dangerous`, or user/admin scopes because they were available. Credentials are R4 — the owner's explicit "mint it" is the authority; nothing else in the session implies it.

Pitfall: escaping quotes inside a double-quoted `ssh "... psql -c '...'"` fails as `syntax error at or near \\"`. Pipe the SQL in instead — `ssh host 'set -a; . /etc/venary.env; set +a; PGPASSWORD="$DB_PASSWORD" psql -h ... -tA' <<'SQL'` with a quoted heredoc, so nothing is expanded locally.

## UI contract (`admin-mui`)
- Mint disabled when name empty, **zero selected scopes**, scopes loading/error, or empty catalogue.
- Presets (Read-only / Moderation / Full) require scopes to have loaded.
- After UI fix: `npm run build` in `admin-mui` (`VITE_USE_MOCK=0`); nginx root is `admin-mui/dist`; hard-refresh browser.

## Token shape
- Current mint returns `vny_pat_*` (docs may also mention historical `vk_live_*`).
- Field names: `plaintext` (once), `prefix`, `id`.

## Anti-patterns
- Claiming done because files exist on disk while Venary still runs a pre-candidate PID.
- Allowlist archaeology (`DISCORD_ALLOWED_*`) for this defect class.
- Pasting PAT into Discord or agent chat.
- Building into live `dist` without a prior archive when doing risky swaps (prefer archive then build).

## Related
- Broader admin call patterns: `venary-admin-api` (user-owned — recommend `hermes curator adopt venary-admin-api` to merge this ladder there).
- Stack map: `vonix-network`.
- Session detail: `references/session-2026-08-05-api-keys-live.md`.

# Vonix account surfaces — map, probe, and the OIDC provider

Two Rust services, one identity. Read this before adding any login, token or
tenant surface.

## Service map

| | Site | MCP daemon |
| --- | --- | --- |
| repo | `~/DEV/vonix-webapp` (crate `api`) | same repo, crate `discord-mcp` |
| binary | `/opt/vonix-webapp/current/api` | `/opt/discord-mcp/bin/discord-mcpd` |
| unit | `vonix-webapp` | `discord-mcp` |
| listen | `0.0.0.0:8123` | `127.0.0.1:3920` |
| env | `/etc/venary.env`, `EnvironmentFile=` | `/etc/discord-mcp.env` (0640) |
| host | `vonix.network` | `mcp.vonix.network` |

Site deploy shape: `/opt/vonix-webapp/releases/<UTC timestamp>/api` plus a
`current` symlink repointed atomically, then `systemctl restart vonix-webapp`.
Roll back by flipping the symlink to the previous release and restarting; keep
that release directory.

MCP deploy shape: overwrite `/opt/discord-mcp/bin/discord-mcpd` after copying it
to `discord-mcpd.rollback-<timestamp>`, then `systemctl restart discord-mcp`.
The service binds loopback only, so "public" means the nginx vhost, nothing
else.

Stores:

- site auth: `/opt/vonix-webapp/data/auth.db` (`VONIX_AUTH_DB`)
- MCP tenants: `/var/lib/discord-mcp/tenants.db` (`MCP_TENANT_DB` in the env)
- the MCP daemon has no database of its own beyond that file

## Identity

- Site session cookie: `vonix_session`, `HttpOnly; SameSite=Lax; Path=/`, and
  `Secure` when the request arrived over HTTPS. Set with
  `Domain=.vonix.network` (conditionally — omitted on loopback, IP literals and
  single-label hosts).
- `sessions(token, account_id, created_ts, expires_ts, last_seen_ts, user_agent, ip, csrf)`
  and `accounts(id, username, email, password, display_name, role, banned, …)`.
  Valid = `expires_ts > now`.
- The site's own account id is the tenant id everywhere. The site proxy sends
  it to the MCP daemon as `x-vonix-user` behind `MCP_PROXY_SECRET`.
- Roles in use: `member`, `mod`, `moderator`, `admin`, `superadmin`.

## Probe: one session, two hosts

Seeding a row is equivalent to a login for verification, and no password is
needed. Delete it afterwards.

```python
import secrets, sqlite3, time
c = sqlite3.connect("/opt/vonix-webapp/data/auth.db")
row = c.execute("select id, username from accounts where role='superadmin' limit 1").fetchone()
tok = "probe" + secrets.token_hex(16)
n = int(time.time())
c.execute("insert into sessions (token,account_id,created_ts,expires_ts,last_seen_ts,user_agent,ip,csrf)"
          " values (?,?,?,?,?,?,'127.0.0.1','p')", (tok, row[0], n, n + 600, n, "probe"))
c.commit()
print(row[1], tok)
```

Then present the same cookie to both hosts and require identical identity:

```bash
for h in vonix.network mcp.vonix.network; do
  curl -sk --resolve $h:443:127.0.0.1 -H "cookie: vonix_session=$TOK" https://$h/...
done
```

On the site the endpoint is `/api/auth/me`; on the MCP host it is
`/dashboard/api/status` (fields `authenticated`, `tenant_id`, `username`,
`role`). Same id in both is the assertion. Cover the negatives too: no cookie
`401`, `x-vonix-user` with no cookie `401`, an expired session row `401`, and
`/console/*` + `/admin/mcp` `404` on the MCP host. Finally take a
`tools/list` digest through `POST /mcp` and require it unchanged.

Clean up with a delete on the seeded token, then print `count(*)` for it.

## Vonix Identity — the site's OIDC provider

The site runs its own OIDC provider (Venary AIO, `venary.service`, Node on
`127.0.0.1:3199`). Discovery lives at
`https://vonix.network/.well-known/openid-configuration`, proxied to
`/api/auth/.well-known/openid-configuration`; endpoints are under `/oauth/*`.
It issues RS256 ID tokens and has PKCE support. Seeded public clients are
`vonix-mcpanel` and `vonix-ops`. The dashboard is **not** one of them: it uses
the site cookie, not a code exchange.

### If `/oauth/jwks` returns 500

Symptom is JSON, not HTML: `{"error":"Internal server error"}` with a
journal entry ending `Unsupported state or unable to authenticate data` at
`decryptPem` → `getActiveKey`. That is AES-GCM failing its auth tag, i.e. the
wrong key, not a corrupt row.

Key precedence in `server/modules/auth/oidc/keys.js`: `Config('oidc.kek')` →
env `OIDC_KEK` → `sha256('oidc-kek-fallback:' + JWT_SECRET)`, then
`scrypt(..., 'oidc-jwks-v1')`. `OIDC_KEK` unset plus a rotated `JWT_SECRET` is
the usual cause; compare the key row's `created_at` with the env file's mtime.

Before proposing a rotation, try to recover: decrypt `oauth_jwks.private_key_enc`
offline with every candidate secret (current env, env backups, config.json
`jwtSecret` versions). Print only the filename that works, never a secret. If
none does, the key material is gone.

Blast radius is wider than it looks: `issueTokens()` calls `getActiveKey()`
before signing, so the token endpoint cannot issue **access** tokens either,
and the client's authorization code is already marked `used_at` by then — a
retry gets `invalid_grant: code already used` and the user is stuck rather than
merely erroring.

Rotating a signing key is a credential change: named owner authority, a backup
of the row, and an overlap window. Fix the publisher first — `publicJwks()`
filtering `retired_at IS NULL` drops a retired key immediately instead of
honouring the grace constant, so a rotation invalidates every live token.

Venary is **not a git checkout** on that host; treat `/var/www/VenaryService` as
a deployed tree and back up every file you edit.

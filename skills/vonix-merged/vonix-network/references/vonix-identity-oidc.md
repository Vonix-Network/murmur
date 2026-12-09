# Vonix Identity (OIDC) — single sign-on for all Vonix products

**Status (2026-06-25):** Venary is being upgraded to act as the **OIDC Identity Provider** for the entire Vonix product family — `vonix.network`, `mcpanel.vonix.network`, `ops.vonix.network`, future Kraken dashboard, Tradurai console, mobile app.

## Discovery facts (verified on servercheap 2026-06-25)

- Venary already uses `jsonwebtoken ^9.0.2` HS256 JWT in `server/modules/auth/index.js`.
- 2FA implemented in `server/modules/auth/twofa.js`.
- Venary is a Discord OAuth **consumer** (`server/modules/auth/discord.js`, migration `013_discord_oauth_links.sql`) — it does NOT yet act as an OAuth/OIDC **provider** for downstream apps.
- Migration counter is at `021_*`; next OIDC migration is `022_oidc_provider.sql`.

## New schema (migration `022_oidc_provider.sql`)

Tables:
- `oauth_clients` (id, client_id, client_secret_hash, name, redirect_uris[], scopes[], owner_user_id, created_at, disabled_at)
- `oauth_authorization_codes` (code_hash, client_id, user_id, redirect_uri, scope, code_challenge, code_challenge_method, expires_at)
- `oauth_refresh_tokens` (token_hash, client_id, user_id, scope, expires_at, revoked_at, rotated_to)
- `oauth_consents` (user_id, client_id, scope, granted_at)  -- remembered consent per (user, client, scope)
- `oauth_jwks` (kid, public_jwk jsonb, private_key_enc bytea, alg, created_at, rotated_at, retired_at)  -- rotating signing keys

## New endpoints (under `server/modules/auth/oidc/`)

- `GET /.well-known/openid-configuration` — discovery document
- `GET /oauth/jwks` — JWKS public keys
- `GET /oauth/authorize` — authorization code flow + PKCE required
- `POST /oauth/token` — code → access+refresh+id_token exchange; refresh token rotation
- `GET /oauth/userinfo` — bearer-token-protected profile endpoint
- `POST /oauth/consent` — consent grant handler (frontend: `/oauth/consent` route)

Settings:
- Algorithm: **RS256** with rotating JWKS (HS256 stays for legacy Venary internal sessions).
- Authorization code TTL: 10 minutes.
- Access token TTL: 1 hour.
- Refresh token TTL: 7 days, rotated on use, family-tracking for replay detection.
- PKCE required (`code_challenge_method=S256`).
- All tokens stored hashed at rest (SHA-256).

## Client registration

Admin-only, via Venary admin dashboard. Each Vonix-family product gets one row in `oauth_clients`. First clients:

| client_id | name | redirect_uris |
|---|---|---|
| `vonix-mcpanel` | Vonix MC Panel (free) | `https://mcpanel.vonix.network/api/auth/callback/vonix` |
| `vonix-ops` | Vonix AI Ops Console | `https://ops.vonix.network/api/auth/callback/vonix` |
| `vonix-ops-api` | Vonix Ops Control Plane (service-to-service) | n/a (client_credentials grant) |

## Standing rule

**Any new Vonix-family product authenticates via OIDC against Venary.** NEVER reimplement local auth in a sibling product — register an OIDC client instead. This satisfies the vendor-independence rule (each product still ships as standalone OSS by pointing at any OIDC IdP) while giving users a single Vonix identity.

**Corollary, learned the expensive way: a subdomain UI is not a new product.** If the surface already exists on `vonix.network` behind the site session, do not give the subdomain its own registration form, its own credential prefix, its own cookie pair and its own tenant namespace. That is a second account system for one product: one person ends up with two disjoint workspaces keyed by different ids, sharing no keys, bots, panels or audit, and reconciling them needs a third auth path. See the topology section below before adding any authenticated surface under `*.vonix.network`.

## Implementation notes

- Reuse Venary's existing 2FA challenge in the `/oauth/authorize` flow when the user has 2FA enabled.
- Reuse Venary's existing Discord-link table so "Sign in with Discord" on a client app works transitively.
- Existing Venary sessions auto-SSO: a user already logged into Venary skipping straight from `/oauth/authorize` → consent → redirect with code; no re-login.
- ID token claims: `sub` (Venary user uuid), `email`, `email_verified`, `preferred_username`, `picture`, `discord_id` (if linked), `vonix_roles` (array), `iat`, `exp`, `aud`, `iss=https://vonix.network`.
- Issuer URL: `https://vonix.network` (not the API host, to keep the public-facing identity surface clean).

## Signing-key KEK: how issuance breaks silently

KEK precedence in `server/modules/auth/oidc/keys.js`:

1. `Config('oidc.kek')` — read from `data/config.json`; usually absent.
2. env `OIDC_KEK` — usually **unset** in the live unit.
3. fallback `sha256('oidc-kek-fallback:' + JWT_SECRET)` — what production
   actually uses when neither of the above is set.

The stored envelope `oauth_jwks.private_key_enc` is AES-256-GCM under
`scrypt(KEK, 'oidc-jwks-v1', 32)`, packed `v1 | iv(12) | tag(16) | ciphertext`.

**Consequence to state before touching secrets:** rewriting `JWT_SECRET`
while `OIDC_KEK` is unset and no `oidc.kek` row exists changes the KEK, and every
stored signing key becomes undecryptable. `issueTokens()` calls `getActiveKey()`
before signing *anything*, so `/oauth/token` fails for the access token **and**
the ID token — every client's sign-in dies at once, including clients that had
worked for months. `/oauth/jwks` answers `500` with
`Unsupported state or unable to authenticate data` from `decipher.final`.

It also fails *after* consuming the code: the authorization code is marked
`used_at` before signing, so the user's retry gets `code already used`, not a
retryable error.

Diagnose read-only, never printing a secret:

- Compare mtimes. `stat -c %y /etc/venary.env` against
  `select kid, created_at, retired_at from oauth_jwks`. An env rewrite later than
  `created_at` is the suspect; a key older than the last secret change cannot
  have been encrypted with the current one.
- Test every surviving candidate offline: env file → `OIDC_KEK` or the fallback
  `sha256('oidc-kek-fallback:'+JWT_SECRET)`, plus `jwtSecret` in `data/config.json*`.
  Try `AESGCM(scrypt(kek,'oidc-jwks-v1',32)).decrypt(iv, ct+tag, None)` and report
  **which file matched**, never the value. `scripts/oidc-kek-probe.py` does this.
- One surviving row and no match means the key is gone, not corrupt. Only one
  active row and no retired row is itself the finding: there was no spare to fall
  back to.

Recovery is a credential change and needs explicit owner authority:

- back up the `oauth_jwks` row before touching it;
- generate a new key **and** keep publishing the old `public_jwk` until its
  retired time passes, so tokens minted minutes earlier still verify;
- never print the new or old private material, and do not paste the ciphertext
  into a report.

Two code defects that turn this into an outage — fix them with any rotation:

- `GET /oauth/jwks` calls `getActiveKey()`, which **decrypts the private key**;
  verification only needs the plaintext `public_jwk`. Publish public keys only, so
  a broken private envelope cannot take JWKS down for every relying party.
- `publicJwks()` filters `retired_at IS NULL` even though `RETIRE_GRACE_MS` exists,
  so retiring a key unpublishes it instantly instead of overlapping for the grace
  window. Keep `retired_at IS NULL OR retired_at > now`.

## Topology: the tenant MCP UI is the site's page, not a subdomain app

Verified live:

- `mcp.vonix.network` serves **only `POST /mcp`** (bearer `vnxmcp_...`). Every other
  path is `404` from the vhost's catch-all.
- `discord-mcpd` binds `127.0.0.1:3920`. `/console/*` and `/admin/mcp` are
  loopback-only and require the proxy secret; they are never public routes.
- The account-facing MCP UI is **`vonix.network/mcp-tools`** —
  `crates/web/web/mcp.html` + `mcp.js`, calling `/api/mcp-tools/*`, which proxies to
  the console as `x-vonix-user: <site account id>` behind `MCP_PROXY_SECRET`, under
  the normal site session. It already covers status, keys + per-key policy, bots,
  connection, presence, controls, audit and panels.
- Tenant identity is the **site account id**. Do not mint a second tenant namespace
  for the same product; it forks keys, bots, panels and audit per person.

So a request to "add a dashboard / login for the MCP" resolves to a route on the
Rust site behind the site session, not to a new app on the MCP host. Check
`/mcp-tools` before building one, and check `src/main.rs` for `/api/mcp-tools/*`
before adding proxy endpoints — most of the surface already exists.

## Related

- Vonix AI Ops launch plan: `/root/.hermes/plans/2026-06-25_012052-vonix-ai-ops-website-architecture.md`
- All Vonix product repos: `~/DEV/vonix-ai-ops-*`

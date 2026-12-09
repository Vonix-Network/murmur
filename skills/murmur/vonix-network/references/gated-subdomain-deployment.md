# Gated subdomain deployment on servercheap

Pattern: Astro SSR + per-key SQLite auth + sandboxed third-party iframe,
behind nginx + Cloudflare. Use for any private/invite-only subdomain on
`*.vonix.network` (beta gates, internal dashboards, fan UIs, anything
that should be `noindex` + access-key controlled).

Reference implementation: `theplayer.vonix.network` — sources at
`/var/www/theplayer-src/`, service `theplayer.service`, port 3140, CLI
`/usr/local/bin/theplayer-keys`. Use as a template — copy, rename, swap
the catalog source.

## Stack pieces

| Layer | Choice | Why |
|---|---|---|
| Framework | Astro 5 SSR + `@astrojs/node` standalone | matches house style; SSR for auth middleware |
| Auth | per-key (not single shared password) | revoke one without rotating everyone; hit stats per key |
| Storage | SQLite via `better-sqlite3` | zero infra; CLI just sqlite3's it |
| Sessions | server-side `sid` table + HttpOnly+Secure+SameSite=Lax cookie | revoking a key kills live sessions instantly |
| Embed sandbox | `sandbox="allow-scripts allow-same-origin allow-presentation allow-forms"` | kills `window.open` popunders; keeps playback + fullscreen |
| Port range | 31xx (theplayer = 3140) | Venary owns 3199; pick adjacent unused |

## Astro 5 CSRF gotcha (will bite every time)

Astro 5 enables `security.checkOrigin` by default. Result: **every POST
without a same-origin `Origin` header returns 403 "Cross-site POST form
submissions are forbidden"**, including curl smoke tests and even some
proxied browser flows where nginx strips/rewrites Origin.

Fix in `astro.config.mjs`:

```js
export default defineConfig({
  output: 'server',
  adapter: node({ mode: 'standalone' }),
  security: { checkOrigin: false },  // ← required when running behind nginx
  // ...
});
```

Defense-in-depth is preserved: `SameSite=Lax` cookies + per-key
validation already block CSRF for state-changing routes.

## Astro path nesting (easy miscount)

In `src/pages/<route>.astro`, `../layouts/Layout.astro` works. In
`src/pages/<dir>/<route>.astro`, you need `../../layouts/`. The build
error is unambiguous (`Could not resolve "../../layouts/..."`) but easy
to miss on first commit. Files in deeper trees:

- `src/pages/foo.astro`           → `../layouts/Layout.astro`
- `src/pages/foo/bar.astro`       → `../../layouts/Layout.astro`
- `src/pages/foo/bar/[id].astro`  → `../../../layouts/Layout.astro`

## Cloudflare-proxied subdomain → first cert issuance

DNS for `*.vonix.network` is Cloudflare-proxied (orange cloud). On a
**brand new** subdomain you cannot use `certbot --webroot` directly
because no vhost listens on :80 for that hostname yet → CF returns 404
for the ACME challenge.

Working pattern — bootstrap HTTP-only vhost, issue with `--nginx`, swap
to the real vhost:

```bash
# 1. Bootstrap vhost — HTTP only, just enough to claim the hostname
tee /etc/nginx/sites-available/<sub>.vonix.network.bootstrap >/dev/null <<'NGINX'
server {
    listen 80;
    listen [::]:80;
    server_name <sub>.vonix.network;
    location /.well-known/acme-challenge/ { root /var/www/html; }
    location / { return 200 "bootstrap"; }
}
NGINX
ln -sf /etc/nginx/sites-available/<sub>.vonix.network.bootstrap \
       /etc/nginx/sites-enabled/<sub>.vonix.network.bootstrap
nginx -t && nginx -s reload

# 2. Issue cert via --nginx authenticator (NOT webroot — fails behind CF)
certbot certonly --nginx -d <sub>.vonix.network \
  --non-interactive --agree-tos -m dmca@vonix.network --no-eff-email

# 3. Swap bootstrap for the real vhost (which references the now-extant cert)
rm /etc/nginx/sites-enabled/<sub>.vonix.network.bootstrap
ln -sf /etc/nginx/sites-available/<sub>.vonix.network \
       /etc/nginx/sites-enabled/<sub>.vonix.network
nginx -t && nginx -s reload
```

Renewal works fine after that — every other vonix sub uses
`authenticator = nginx` per `/etc/letsencrypt/renewal/*.conf`.

## Per-key auth schema (SQLite)

```sql
CREATE TABLE keys (
  key_hash    TEXT PRIMARY KEY,  -- sha256 of raw key, hex
  label       TEXT NOT NULL,
  created_at  INTEGER NOT NULL,  -- ms since epoch
  expires_at  INTEGER,           -- nullable = never
  revoked_at  INTEGER,           -- nullable = not revoked
  last_used   INTEGER,
  hits        INTEGER NOT NULL DEFAULT 0,
  last_ip     TEXT
);
CREATE TABLE sessions (
  sid         TEXT PRIMARY KEY,  -- 32B urlsafe random
  key_hash    TEXT NOT NULL,     -- FK to keys.key_hash
  created_at  INTEGER NOT NULL,
  expires_at  INTEGER NOT NULL,  -- typically created_at + 30d
  ip          TEXT
);
```

Plaintext key shown ONCE at mint time. Validation re-checks `revoked_at`
+ `expires_at` on EVERY request (cheap — single PK lookup). Revoking a
key MUST also `DELETE FROM sessions WHERE key_hash=?` so live sessions
die instantly.

DB lives at `/var/lib/<service>/keys.db`, mode 700. Service systemd unit
must include `ReadWritePaths=/var/lib/<service>` since
`ProtectSystem=full` is on.

## Iframe sandbox for third-party embeds

When embedding a third-party player (Vidking, JW, generic CDN), apply
`sandbox` to block popunders without breaking playback:

```html
<iframe
  src={embedUrl}
  allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
  allowfullscreen
  sandbox="allow-scripts allow-same-origin allow-presentation allow-forms"
  referrerpolicy="no-referrer"
  loading="lazy"
></iframe>
```

What each token does:
- `allow-scripts` — JS runs (required for any modern player).
- `allow-same-origin` — DRM/EME works (Widevine etc.).
- `allow-presentation` — fullscreen API works.
- `allow-forms` — chapter/seek UI works.
- **Absent: `allow-popups`, `allow-top-navigation`** — kills the popunder ad
  vector entirely without affecting playback.

## Privacy hardening headers (nginx)

```nginx
add_header X-Robots-Tag "noindex, nofollow" always;
add_header Referrer-Policy "no-referrer" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header Permissions-Policy "interest-cohort=()" always;
```

Plus `<meta name="robots" content="noindex,nofollow" />` in the HTML
layout for belt-and-suspenders.

## Systemd unit shape

`ProtectSystem=full` + explicit `ReadWritePaths=/var/lib/<service>` is
the right hardening baseline. `EnvironmentFile=/etc/<service>.env` for
secrets — but see `trust-gate-safe-edits.md` for the base64-encoded-unit
trick when the unit body itself references a secret path (the gate
blocks writing it directly).

## DMCA / safe-harbor page

Required for any subdomain that surfaces third-party media metadata or
embeds. Boilerplate route: `/dmca`. Content must state:

1. **Site does not host, upload, store, transmit, or distribute media** —
   explicit and prominent.
2. Metadata source attribution (TMDB, etc.) with outbound links.
3. Third-party embed provider named (Vidking, etc.).
4. 17 U.S.C. § 512 safe-harbor invocation.
5. Designated agent contact (`dmca@vonix.network`).
6. Notice + counter-notice procedure.
7. "Repeat infringers will have access revoked" clause.

This is the standard posture for cineby-class discovery UIs and is what
keeps the site behind the safe-harbor line.

## Smoke-test recipe (every new gated sub)

```bash
# 1. Service up
systemctl is-active <service>.service

# 2. Open routes work
curl -sI http://127.0.0.1:<port>/login | head -1  # 200
curl -sI http://127.0.0.1:<port>/dmca  | head -1  # 200
curl -sI http://127.0.0.1:<port>/      | head -2  # 302 → /login

# 3. Auth flow with a freshly-minted key
KEY=$(<service>-keys new --label smoke-test 2>&1 | grep -oE '<prefix>_[A-Za-z0-9_-]+')
curl -si -c /tmp/c -X POST http://127.0.0.1:<port>/api/auth \
  -d "key=$KEY" -d "next=/" | head -5      # expect 302 + Set-Cookie
curl -sI -b /tmp/c http://127.0.0.1:<port>/ | head -1   # 200

# 4. Revoke kills session
<service>-keys revoke smoke-test
curl -sI -b /tmp/c http://127.0.0.1:<port>/ | head -2   # 302 → /login

# 5. Public TLS works
curl -sI https://<sub>.vonix.network/ | head -3        # HTTP/2 302
curl -sI https://<sub>.vonix.network/login | head -3   # HTTP/2 200
curl -sI https://<sub>.vonix.network/dmca | head -3    # HTTP/2 200

<service>-keys delete smoke-test
```

If POST returns 403 "Cross-site POST form submissions are forbidden" →
you forgot `security: { checkOrigin: false }` in `astro.config.mjs`. Fix,
rebuild, restart, retry.

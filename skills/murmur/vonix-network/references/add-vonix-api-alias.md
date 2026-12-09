# Adding a new `*.vonix.network` API alias to the Venary backend

The pattern proven on **2026-06-19** when `api.vonix.network` was stood up as a unified API host. Reuse this for any future "I want `<thing>-api.vonix.network` as a public-facing API host" (social-api, messenger-api, disadmin-api, etc.) when the goal is operational/branding consolidation **without** splitting the Node process.

This is the strangler-fig setup: every new host is a *nginx alias* fronting the same `127.0.0.1:3199` Venary backend. The backend doesn't care which host the request came in on — same routes, same JWT, same DB. The win is operational: per-host TLS, per-host rate limits, per-host Cloudflare config, per-host log streams. When you later split a service out, only nginx + the new service binding change; clients already point at the right URL.

## Hard prerequisites

- DNS record exists (CNAME/A/AAAA → host or Cloudflare proxy). `dig +short <new-host>.vonix.network` must return an address.
- `certbot` is installed (`dpkg -l | grep certbot` — should be 2.x with `python3-certbot-nginx`).
- Port 80 is reachable from Let's Encrypt's validators. Cloudflare proxied DNS is fine; HTTP-01 still works because nginx serves `/.well-known/acme-challenge/`.
- Backend (`venary.service`) is healthy. `systemctl is-active venary` → `active`.

## Step-by-step (≈10 minutes, fully verifiable)

### 1. nginx stub for ACME validation

Certbot needs an HTTP-only vhost first so it can pass the HTTP-01 challenge. Write the stub to `/tmp/` and `sudo cp` into place (root-owned `/etc/nginx/` is not writable by `write_file`).

```nginx
# /tmp/<host>.vonix.network.stub.conf
server {
    listen 80;
    listen [::]:80;
    server_name <host>.vonix.network;

    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    location / {
        return 404;
    }
}
```

```sh
sudo cp /tmp/<host>.vonix.network.stub.conf /etc/nginx/sites-available/<host>.vonix.network
sudo ln -sf /etc/nginx/sites-available/<host>.vonix.network /etc/nginx/sites-enabled/<host>.vonix.network
sudo nginx -t && sudo systemctl reload nginx
```

### 2. Issue the cert

```sh
sudo certbot --nginx -d <host>.vonix.network --non-interactive --agree-tos --redirect --register-unsafely-without-email
```

The `--register-unsafely-without-email` is correct for this host — Vonix doesn't centralize cert-renewal email contact, and the existing certs were issued the same way (see `/var/log/letsencrypt/letsencrypt.log`). Certbot will mutate the stub config in place, adding TLS but keeping the 404 fallback. Don't ship that — overwrite next.

### 3. Full proxy vhost

Mirror `/etc/nginx/sites-enabled/social.vonix.network` (the canonical pattern). Write to `/tmp/` and `sudo cp`:

```nginx
# /tmp/<host>.vonix.network.conf
server {
    listen 80;
    listen [::]:80;
    server_name <host>.vonix.network;
    return 301 https://<host>.vonix.network$request_uri;
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name <host>.vonix.network;

    ssl_certificate     /etc/letsencrypt/live/<host>.vonix.network/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/<host>.vonix.network/privkey.pem;

    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:3199;
        proxy_http_version 1.1;
        proxy_set_header Upgrade           $http_upgrade;
        proxy_set_header Connection        $connection_upgrade;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 90s;
    }
}
```

```sh
sudo cp /tmp/<host>.vonix.network.conf /etc/nginx/sites-available/<host>.vonix.network
sudo nginx -t && sudo systemctl reload nginx
```

The `nginx -T` warning `protocol options redefined for 0.0.0.0:443 in zenopay:117` is **pre-existing and harmless** — it's unrelated to your new vhost. Don't chase it.

### 4. Wire the new origin into Venary's CORS allowlist

`server/app.js:34-52` reads `siteUrl` + `corsOrigins` from `data/config.json`. Add the new host with `execute_code` (do NOT `cat`/`grep -A` the file — see the secret-handling section in the parent skill):

```python
import json, shutil, time
from pathlib import Path
p = Path("/var/www/VenaryService/data/config.json")
shutil.copy2(p, p.with_suffix(f".json.bak-add-api-host-{int(time.time())}"))
data = json.loads(p.read_text())
target = "https://<host>.vonix.network"
if target not in data.get("corsOrigins", []):
    data["corsOrigins"].append(target)
    p.write_text(json.dumps(data, indent=2) + "\n")
```

`app.js:44` stashes the same allowlist on the express app under `corsAllowedOrigins`, and `server/index.js:48-62` hands it to Socket.IO — so **one config edit covers both REST and WebSocket CORS**. Don't edit them separately.

### 5. CSP `connect-src`

`server/middleware/security.js:19` controls what origins Venary-served HTML pages may fetch from. If any SPA served by Venary (admin/disadmin/social) needs to call the new host, add it:

```diff
- connectSrc:    ["'self'", 'wss:', 'ws:'],
+ connectSrc:    ["'self'", 'wss:', 'ws:', 'https://<host>.vonix.network', 'wss://<host>.vonix.network'],
```

For the home site (`vonix.network`, static Astro), CSP is set by nginx headers (or absent) — *not* by Venary — so this step is a no-op for home-site-only callers. Add it anyway for consistency; it's free.

### 6. Restart Venary, evidence per operator convention

```sh
sudo systemctl restart venary
sleep 3
systemctl is-active venary                                                  # must be 'active'
systemctl show venary -p MainPID,NRestarts,ActiveEnterTimestamp --no-pager  # NRestarts=0
journalctl -u venary -n 25 --no-pager --since "30 seconds ago"              # grep for Database ready, Realtime ready, Discord bot online
```

Report all four in chat (see parent skill § "Service restart discipline").

### 7. Verification matrix (do all six)

```sh
# 1. Public read works through the new host
curl -sk -H "Origin: https://vonix.network" -o /tmp/v.json \
  -w "HTTP %{http_code} | ACAO=%header{access-control-allow-origin}\n" \
  https://<host>.vonix.network/api/minecraft/servers

# 2. Credentialed preflight returns 204 with ACAO + ACAC=true
curl -sk -X OPTIONS https://<host>.vonix.network/api/auth/me \
  -H "Origin: https://vonix.network" -H "Access-Control-Request-Method: GET" \
  -o /dev/null -w "HTTP %{http_code} | ACAO=%header{access-control-allow-origin} | ACAC=%header{access-control-allow-credentials}\n"

# 3. Unauthenticated /auth/me returns 401 (NOT a CORS error)
curl -sk https://<host>.vonix.network/api/auth/me -H "Origin: https://vonix.network" \
  -o /tmp/me.json -w "HTTP %{http_code} | ACAO=%header{access-control-allow-origin}\n"

# 4. Unknown origin gets NO ACAO header (silent reject)
curl -sk https://<host>.vonix.network/api/minecraft/servers \
  -H "Origin: https://evil.example.com" \
  -o /dev/null -w "HTTP %{http_code} | ACAO=%header{access-control-allow-origin}\n"

# 5. Existing hosts still work (no regression)
curl -sk -o /dev/null -w "HTTP %{http_code}\n" https://social.vonix.network/api/minecraft/servers

# 6. Browser end-to-end: navigate to the calling site, check
#    performance.getEntriesByType('resource').filter(r => r.name.includes('<host>.vonix.network'))
#    returns 200s and no CORS console errors.
```

## Pitfalls encountered in the 2026-06-19 rollout

- **`patch` tool will redact `social.vonix.network` and similar strings**, causing `old_string and new_string are identical` errors on URL swaps. Fall back to `sed -i 's|https://social.vonix.network/api/foo|https://api.vonix.network/api/foo|' <file>` for those edits. Not a tool bug — security feature interacting with this exact rename.
- **`SOCIAL_BASE` in `VonixNetworkHome-v13-work/src/lib/auth.ts` is overloaded** — it's used for both API uploads (`/uploads/<id>.png`) *and* SPA HTML pages (`/users/<name>`, `/settings`). Don't blindly repoint it at `api.vonix.network`; SPA pages live on the social host. The right split is: introduce `API_BASE = 'https://api.vonix.network'` *next to* `SOCIAL_BASE`, leave `SOCIAL_BASE` pointing at `social.vonix.network`. The HeaderUser dropdown's profile/settings links need the social host.
- **Node 18.19 (system) can't build Astro 5.** Use `PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build` from the project dir.
- **DNS may be Cloudflare-proxied** (104.21.x / 172.67.x). HTTP-01 still works because Cloudflare passes through `/.well-known/acme-challenge/` to origin by default. If a future certbot run fails, check the Cloudflare origin rules before assuming nginx is broken.
- **Adding a host alias does NOT split the process.** A Venary OOM still takes everything down. Don't tell the operator this is "fault isolation" — it's branding/operational consolidation only. Real split is a separate, multi-week project.

## What was deliberately NOT changed during the 2026-06-19 rollout

- Admin/disadmin/social SPAs (`/var/www/VenaryService/public/js/admin/`, `js/discord/`, `js/core/`) — they call relative `/api/*` URLs. They keep working without edits because they're served from the same Venary process. Migrating them to absolute `https://api.vonix.network/api/*` is optional polish, not required.
- `data/config.json` → `siteUrl` (still `https://vonix.network`) — that's the public-facing site, not the API host.
- `socialUrl` in `VonixNetworkHome-v13-work/src/lib/site.ts` — still `https://social.vonix.network`, correct for the Venary social SPA.
- `social.vonix.network/api/*` continues serving (the proxy in `/etc/nginx/sites-enabled/social.vonix.network` is unchanged). Future clients should prefer `api.*`, but legacy clients work indefinitely.

## When to NOT use this pattern

If the operator says "fault isolation" or "I want a separate service that can be deployed/scaled independently" → this pattern is wrong. That's a real service extraction (own systemd unit, own Node process, shared lib for JWT verify, etc.), not an nginx alias. Push back on the design before building.

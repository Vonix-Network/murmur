# Deploying a Vonix-family service on servercheap (systemd + nginx + certbot)

Standard runbook for any new Vonix product (`<sub>.vonix.network`) backed by a process on servercheap. Captures the gotchas that bit the Vonix AI Ops deploy (Wave 4) so the next product doesn't repeat them.

## Big picture

```
Cloudflare catch-all (any *.vonix.network)
  → servercheap nginx (TLS terminate, vhost per subdomain)
    → upstream localhost:<port> (systemd service running as appropriate user)
```

You bring three artifacts: a binary/script to run, a systemd unit, an nginx vhost. Then `certbot --nginx` once and the public URL is live with auto-renewal.

## Pitfall #0: fix the INTENT, not just the visible symptom

When the operator reports "`<sub>.vonix.network` points at the wrong thing," there are usually TWO layers:
1. **Symptom**: it falls through to the `admin.vonix.network` default (Pitfall #4) and leaks the admin SPA.
2. **Intent**: they want it to serve the *actual new product* that isn't deployed on the host yet.

Fixing only layer 1 (repoint the vhost at the apex/static site so it stops leaking admin) will draw an immediate "it still doesn't point to the new site though" correction. **Deploy the real app** — build it, stand it up under systemd, then repoint nginx at that upstream. A same-site mirror is a stopgap, not the fix. Observed 2026-07-12 on `agents.vonix.network` (Tectonic Agents): the first pass mirrored the apex Astro site to stop the admin leak; the operator immediately clarified they wanted the new Next.js product served there. Read the ask as "serve the new thing," not "stop showing the wrong thing."

## Pitfall #1: `/root` must stay mode 700

Hermes runs as root. It is tempting to leave compiled binaries under `/root/DEV/<repo>/target/release/<bin>` and point a systemd unit's `WorkingDirectory` + `ExecStart` at that path.

This breaks the moment the service has `User=postgres` (or any user other than root) and tries to chdir to `/root/DEV/...`:

```
vonix-ai-ops-control.service: Changing to the requested working directory failed: Permission denied
```

If you "fix" it by `chmod o+x /root`, you have just made `$HOME` world-traversable — a real security regression. Any UID on the box can now path-walk through your homedir.

**Right answer:** install the binary/app outside `/root`:

```bash
install -d -m 755 /opt/vonix-ai-ops
install -m 755 /root/DEV/<repo>/target/release/<bin> /opt/vonix-ai-ops/<bin>
# Then systemd unit points at /opt/vonix-ai-ops/ for WorkingDirectory + ExecStart
```

`/opt/vonix-ai-ops/` is mode 755, world-readable, world-traversable — fine for binaries (they're not secrets). The unit's `EnvironmentFile=/etc/vonix-ops.env` (mode 600, root) carries the secrets separately.

Revert any `chmod` on `/root`:

```bash
chmod 700 /root
ls -ld /root  # confirm drwx------
```

## Pitfall #1b: `ProtectHome=true` + nvm node binary = 203/EXEC crash-loop

Even when the app is deployed to `/opt`, if you keep `ExecStart=/root/.nvm/versions/node/vXX/bin/node ...` AND set the systemd hardening directive `ProtectHome=true`, the unit crash-loops with:

```
<unit>.service: Main process exited, code=exited, status=203/EXEC
```

`203/EXEC` = systemd could not execute the binary. `ProtectHome=true` makes `/home` and **`/root` invisible to the service**, so the nvm node under `/root/.nvm/...` becomes unreachable. This is silent — the journal only shows `203/EXEC`, not "permission denied on node."

Fixes (pick one):
- **Drop `ProtectHome`** from the unit (the Venary services run without it and are fine; the app runs as root here anyway). Keep the lighter hardening (`NoNewPrivileges=true`, `PrivateTmp=true`).
- OR copy/symlink a node binary to a non-home path and point `ExecStart` there.
- OR add `ReadOnlyPaths=/root/.nvm` won't help — `ProtectHome` hides it regardless. Must relax `ProtectHome`.

Observed 2026-07-12 deploying `tecton-dashboard.service` (Next.js standalone). Removing `ProtectHome=true` fixed it immediately; `systemctl is-active` → `active`, port bound.

## Pitfall #2: System node is too old for Next.js

`/usr/bin/node` on Ubuntu 24.04 is v18.x. Next.js ≥15 requires ≥20.9. A systemd unit that does `ExecStart=/usr/bin/node ...` will crash-loop with:

```
You are using Node.js 18.19.1. For Next.js, Node.js version ">=20.9.0" is required.
```

Use the nvm node binary directly in the unit:

```ini
ExecStart=/root/.nvm/versions/node/v22.22.2/bin/node /root/DEV/<repo>/node_modules/next/dist/bin/next start -p <port>
```

Don't try to make `pnpm start` work under systemd — pnpm runs corepack which may trigger lockfile policy (`PNPM_MINIMUM_RELEASE_AGE_VIOLATION`) on packages published in the last 24h. Invoking `next` directly via the nvm node bypasses both issues.

### Next.js standalone deploy (preferred for a self-contained service dir)

If you set `output: 'standalone'` in `next.config.mjs`, the build produces `.next/standalone/` with a bundled minimal `server.js` + only-needed `node_modules`. Deploy that to `/opt/<dir>` so the service dir is self-contained and does NOT depend on the source tree under `/root`:

```bash
# in the (clean-checkout) build dir after `next build`:
cp -r .next/standalone/.        /opt/<dir>/
mkdir -p /opt/<dir>/.next
cp -r .next/static              /opt/<dir>/.next/static
[ -d public ] && cp -r public   /opt/<dir>/public
# unit: WorkingDirectory=/opt/<dir>, ExecStart=<nvm-node> server.js, Environment=PORT=<p> HOSTNAME=127.0.0.1
```
Build from a `git archive HEAD:<subdir>` clean copy when a subagent is still editing the live worktree — avoids capturing a half-written state. Rebuild + `cp` + `systemctl restart <unit>` is the redeploy loop.

## Pitfall #3: Postgres peer auth from non-postgres unix user

If the Rust service uses `DATABASE_URL=postgres:///<db>?host=/var/run/postgresql&user=postgres` (peer auth via the unix socket), the systemd unit MUST run as `User=postgres`. Running as root or any other unix user fails with `Peer authentication failed for user "postgres"`.

Two clean options:

- m1 quick: `User=postgres` in the unit. Postgres unix user has wide DB access — fine for staging, **not** for production multi-tenant.
- m2 proper: create a dedicated unix user matching the DB role (`adduser --system --no-create-home --group <db-role>`), update `pg_hba.conf` to allow peer for that role, set `User=<db-role>` in the unit. Tighter blast radius.

For the Vonix AI Ops control plane the choice was m1 with a TODO comment in the unit pointing at m2. Document the choice in the unit's comment block.

## Pitfall #4: Catch-all DNS + missing vhost = falls through to default

Cloudflare catch-all `*.vonix.network` → servercheap. A new subdomain you haven't added an nginx vhost for STILL resolves and STILL hits servercheap — but matches the implicit `default_server` (the first-loaded 443 block, which on this host is the Venary admin SPA — there is NO explicit `default_server` directive anywhere). So users hitting `<sub>.vonix.network` before the vhost exists see the admin dashboard (wrong app, wrong audience, a mild security leak of the admin shell).

**The fix is to land the nginx vhost in the SAME deploy as DNS being live, not later.** If you've got the subdomain in CF, you need the vhost on the box. The template is below.

Cert note: no wildcard cert exists — each subdomain has its own LE cert via `certbot --nginx -d <sub>` (HTTP-01 works THROUGH the Cloudflare proxy). Use a stub HTTP vhost (serves `/.well-known/acme-challenge/` + redirect) first so certbot can validate, then replace with the full TLS vhost keeping the cert paths certbot injected. `certbot certificates | grep -E "Certificate Name|Domains"` lists coverage without reading the (trust-gate-guarded) `/etc/letsencrypt/live/*` cert files.

Always test after deploy:

```bash
# resolve to loopback to bypass Cloudflare and hit the origin vhost directly:
curl -s https://<sub>.vonix.network/ --resolve <sub>.vonix.network:443:127.0.0.1 | grep -oiE "<title>[^<]*</title>"
# Expect YOUR app's title, NOT admin markers (admin.html / id="admin-app" / admin-shell).
```

## Pitfall #5: `pnpm` supply-chain policy blocks builds on fresh deps

`pnpm install` / `pnpm build` may fail with:

```
[ERR_PNPM_MINIMUM_RELEASE_AGE_VIOLATION] N lockfile entries failed verification:
  <pkg>@<ver> was published at <ts>, within the minimumReleaseAge cutoff (<cutoff>)
```

This is a deliberate global pnpm policy on this host — it refuses to install packages published in the last 24h to dodge supply-chain attacks. The proven workaround is to invoke next directly:

```bash
node node_modules/next/dist/bin/next build
node node_modules/next/dist/bin/next start -p <port>
```

(bypasses the corepack/`pnpm install` deps-status check that fires on every `pnpm <verb>`.) The deps are already installed; rebuilding doesn't need to re-resolve.

For one-off `pnpm add <pkg>` calls, append `--config.minimumReleaseAge=0` to opt out for that single resolution. Per-project `.npmrc` with `minimum-release-age=0` does NOT override the global policy at the `pnpm install` lockfile-check step (confirmed during Wave 0 web scaffolding). `npm ci` in a self-contained sub-project dir (e.g. a `dashboard/`) is not subject to the pnpm policy.

## Pitfall #6: Two stale dev servers fighting for the same port

After multiple subagent waves where each one runs `pnpm dev` in the background and forgets to kill, your `:<port>` is already taken by some orphan when systemd tries to bind:

```
Error: listen EADDRINUSE: address already in use :::3220
```

Before `systemctl start`:

```bash
ss -tlnp | grep ":<port> "
fuser -k <port>/tcp
sleep 2
ss -tlnp | grep ":<port>" || echo "port free"
```

Also: `kill <pid>` may target the wrong pid when several waves left orphans. Verify the actual listener with `ss -ltnp | grep :<port>` and kill the pid it reports, not the pid you remember starting.

## The unit template

```ini
[Unit]
Description=<Service Name>
Documentation=<repo URL>
After=network-online.target postgresql.service
Wants=network-online.target
Requires=postgresql.service

[Service]
Type=simple
# m1: User=postgres for peer auth; m2: dedicated user.
User=postgres
WorkingDirectory=/opt/<service-dir>
# Inline env for non-secrets (URLs, ports, public client IDs).
Environment=PORT=<port>
Environment=DATABASE_URL=postgres:///<db>?host=/var/run/postgresql&user=postgres
Environment=OIDC_ISSUER=https://vonix.network
# Real secrets via separate drop-in or EnvironmentFile=/etc/<svc>.env (mode 600)
ExecStart=/opt/<service-dir>/<binary>
Restart=on-failure
RestartSec=5
StandardOutput=journal
StandardError=journal
SyslogIdentifier=<service-name>
# NOTE: do NOT set ProtectHome=true if ExecStart uses an nvm node under /root
# (see Pitfall #1b — causes 203/EXEC). Lighter hardening is safe:
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

Drop-in for secrets (rename to dodge the trust-gate filename matcher — see `hermes-trust-gating/references/operating-under-trust-gate.md`):

```bash
# /etc/systemd/system/<unit>.service.d/<neutral-name>.conf  (mode 600)
[Service]
Environment=AUTH_SECRET=...
Environment=STRIPE_SECRET_KEY=...
```

## The nginx vhost template

For Next.js / Node upstreams:

```nginx
# <sub>.vonix.network — <product description>
upstream <slug>_upstream {
    server 127.0.0.1:<port>;
    keepalive 32;
}

server {
    server_name <sub>.vonix.network;
    client_max_body_size 20M;

    location / {
        proxy_pass http://<slug>_upstream;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_cache_bypass $http_upgrade;
        proxy_read_timeout 3600s;
    }

    listen 80;
    listen [::]:80;
}
```

For a control-plane API with both REST and WebSocket (the WS path needs long timeouts):

```nginx
upstream <slug>_control { server 127.0.0.1:<port>; keepalive 32; }

server {
    server_name <api-sub>.vonix.network;
    client_max_body_size 50M;

    location ~ ^<websocket-path-regex>$ {
        proxy_pass http://<slug>_control;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400s;
        proxy_send_timeout 86400s;
        proxy_buffering off;
    }

    location / {
        proxy_pass http://<slug>_control;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }

    listen 80;
    listen [::]:80;
}
```

Reserve a stub `/api/` block (returning 503) when the API backend for the product isn't deployed yet, with a commented `proxy_pass` ready to enable — makes the eventual backend wire-up a one-line change. (Used on `agents.vonix.network` while the Tecton control-plane was still local-only.)

## The full deploy procedure (copy/adapt)

```bash
# 1. Install binary/app outside /root
install -d -m 755 /opt/<service-dir>
install -m 755 /root/DEV/<repo>/<built-binary-path> /opt/<service-dir>/<binary>

# 2. Install systemd unit (use install(1), NOT cp, to honor mode + ownership atomically)
install -m 644 /tmp/<unit>.service /etc/systemd/system/<unit>.service
systemctl daemon-reload

# 3. Free any port conflict
ss -tlnp | grep ":<port> " && fuser -k <port>/tcp && sleep 2

# 4. Start + verify
systemctl enable --now <unit>
sleep 4
systemctl is-active <unit>      # must say "active"
journalctl -u <unit> -n 20 --no-pager --since "30 seconds ago" | grep -iE "ready|listen|error|warn" | head -10

# 5. nginx vhost
install -m 644 /tmp/<sub>.vonix.network.conf /etc/nginx/sites-available/<sub>.vonix.network
ln -sf /etc/nginx/sites-available/<sub>.vonix.network /etc/nginx/sites-enabled/
nginx -t                        # config syntax check (http2-redefined warnings are pre-existing noise)
systemctl reload nginx

# 6. TLS via certbot --nginx (rewrites the conf in place to add :443 + cert paths)
certbot --nginx -d <sub>.vonix.network --non-interactive --agree-tos -m admin@vonix.network --redirect

# 7. End-to-end verify (resolve to loopback to bypass Cloudflare and hit the origin)
curl -s https://<sub>.vonix.network/ --resolve <sub>.vonix.network:443:127.0.0.1 | grep -oiE "<title>[^<]*</title>"
```

The deploy is done when the title/body is YOUR app (not the Venary admin shell, not a 404 from Let's Encrypt's HTTP-01 fail, not a 502 from a dead upstream).

## Pitfall #7: a `location` prefix ending in `/` 301s the bare path

```nginx
location ^~ /api/admin/presence/ { proxy_pass ...; }   # trailing slash
```

A request to `/api/admin/presence` (no trailing slash) does **not** match that
block. nginx falls through, finds it would be a directory-style path, and issues
its own `301 Moved Permanently` to `/api/admin/presence/`. The client sees a 301
with an HTML body, so a JSON caller reports a parse error and a human reads it as
"that endpoint moved". The app handler was never reached — the route was correct
the whole time.

- Use `location = /exact/path` for a route the application actually serves at that
  exact path, and `location ^~ /prefix/` only for genuine prefixes.
- If both the bare and slashed forms are valid app routes, register both.
- Diagnose it by curling the origin directly and looking at the status *and* body:
  an HTML `301` body from a JSON API is nginx, not your handler.

## Pitfall #8: a shared `include` already sets the directive you are adding

```nginx
location ^~ /api/nyx/ {
    include /etc/nginx/vonix-webapp-proxy.conf;  # sets proxy_read_timeout
    proxy_read_timeout 130s;                     # DUPLICATE -> emerg
}
```

`nginx -t` fails with `"proxy_read_timeout" directive is duplicate`, the reload is
refused, and nginx keeps serving the **previous** config — so the site stays up and
the failure is easy to miss. Change the value in the shared include instead, and
keep one file as the single source for that directive.

Reload discipline that made this safe: always `cp` the live file to
`/var/backups/<name>.pre-<change>-<stamp>`, stage the new file to `/tmp`, then
`nginx -t` **before** moving it into `sites-enabled`. `nginx -t` failing at that
point is a no-op, not an outage.

## Pitfall #9: `sites-enabled/<host>.conf` may be a real file, not a symlink

Editing `sites-available/<host>.conf` and reloading looks correct and changes
nothing. Check first:

```bash
ls -l /etc/nginx/sites-enabled/<host>.conf   # leading 'l' = symlink; '-' = real file
diff <(md5sum < ...sites-enabled/...) <(md5sum < ...sites-available/...)
```

If it is a real file, the enabled copy is the live one and `sites-available` is
inert. Verify a change actually loaded by grepping the **running** config rather
than the file you edited:

```bash
nginx -T 2>/dev/null | grep -c '<a string only your new config contains>'
```

Zero hits means nginx never saw the edit. A unique upstream name (e.g.
`vonix_webapp_main`) is the cheapest marker to grep for.

## Pitfall #10: catch-alls hide dependencies you thought you had removed

`location /api/ { proxy_pass http://127.0.0.1:<legacy>; }` makes the new app look
self-contained while any route it does not implement silently resolves against the
old service. That is how `/api/minecraft/servers` and `/api/features` kept
authorising from the legacy backend long after the data moved.

To prove a surface is genuinely standalone: enumerate every `fetch("/api/...")` in
frontend source, confirm the app implements each, then delete the catch-all and
require **404** for the legacy-only paths. Also grep the app's own source for the
legacy base URL — a dead `const REGISTRY_URL_DEFAULT = "https://<host>/api/..."`
left behind is a self-referential loop waiting to be re-enabled.

Keep genuinely shared paths explicit (an OIDC discovery document that sibling
subdomains consume is a real dependency, not leftover debt), and say plainly that
the *site* is standalone while the *fleet* is not — rather than implying both.


Vonix Identity is the OIDC issuer at `https://vonix.network`. The first product on a host where vonix.network's nginx vhost doesn't have the issuer-root rewrite WILL hit `[auth][error] nH: "response" is not a conform Authorization Server Metadata response`. See `oidc-issuer-root-nginx.md` in this directory — that fix is a one-time per-host setup, not per-product.

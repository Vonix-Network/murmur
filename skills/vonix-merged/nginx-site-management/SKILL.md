---
name: nginx-site-management
description: Manage nginx reverse-proxy configs on VonixWebserver behind Cloudflare. Covers enabling/disabling sites, writing Cloudflare-compatible configs (HTTP-only backend), and the current inventory of available site configs from the old VPS migration.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/nginx-site-management sha256:c8e345f499195ebc; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Nginx Site Management on VonixWebserver

## Canonical active guidance

The top section is historical live-state context and is subordinate to current command output. Do not rely on dated listener, certificate, site-count, or filesystem claims without a fresh probe.
> HTTP-only backend with no `:443` listener, and a stale site inventory. **Verify before
> trusting it.** Live reality on 2026-07-25: nginx listens on **80 and 443**, terminates TLS
> with the Let's Encrypt **wildcard `*.vonix.network`**
> (`/etc/letsencrypt/live/vonix.network/fullchain.pem`), and has **7+ enabled sites**.
> Run `ls /etc/nginx/sites-enabled/` and `ss -tlnp | grep -E ':80|:443'` and trust that output
> over any inventory written in this document.
>
> **Wildcard vhosts are cheap:** a new `<name>.vonix.network` needs **no certbot run and no new
> DNS record** — the wildcard cert covers it and Cloudflare already proxies it. Write vhost →
> symlink → `nginx -t` → reload.
>
> **Working static-share reference:** `/etc/nginx/sites-available/share.vonix.network`
> (created 2026-07-25) — static host, explicit file allowlist, `autoindex off`, dotfile/backup
> denies, HSTS + CSP + `X-Robots-Tag: noindex`, HTTP→HTTPS 301.
>
> **403 pitfall:** files staged `0600 root:root` yield **403** (not 404) because workers run as
> `www-data`. Check with
> `NGXUSER=$(ps -o user= -C nginx | grep -v root | head -1); sudo -u "$NGXUSER" test -r FILE`.
> Do **not** use `grep -oP '^\s*user\s+\K\w+'` on nginx.conf — `\w+` stops at the hyphen and
> returns `www` instead of `www-data`.
>
> **`write_file` refuses `/etc/nginx/**`** as a sensitive system path. Stage to `/root/x.conf`,
> then `install -m 0644 -o root -g root /root/x.conf /etc/nginx/sites-available/<name>`.
>
> **CSP + inline JS:** single-file pages with inline `<script>` need `script-src 'unsafe-inline'`
> or they silently stop working. Verify interactivity after adding CSP.
>
> **But if you never wrote an inline script and one is reported, suspect the edge** —
> see "A CSP violation for a script you did not write" below. Do not answer that with
> `'unsafe-inline'`.

This server is the **Vonix web reverse proxy** behind Cloudflare. All `*.vonix.network` and `vonix.network` DNS points here through Cloudflare's proxy.

## Live configuration

The dated inventory below is historical context only. **MUST inspect live state before any edit or reload:** `ls /etc/nginx/sites-enabled/` and `ss -tlnp | grep -E ':80|:443'`. Live command output outranks every historical statement in this skill.

- Do not assume Cloudflare TLS termination, wildcard coverage, enabled-site count, listener ports, or application availability from this document.
- Preserve the existing `nginx -t` gate and separate authorization for reload/public cutover.

## Architecture (verify live)

`User → Cloudflare or direct edge → nginx listener(s) → localhost backend`

The exact TLS termination point, listener set, certificate paths, enabled sites, and backend inventory are live facts, not fixed doctrine.

## Config template for Cloudflare-backed sites

When enabling a site, rewrite its config to this pattern:

```nginx
# {subdomain}.vonix.network — {description}
server {
    listen 80;
    listen [::]:80;
    server_name {subdomain}.vonix.network;

    # Cloudflare visitor IP (trust CF-Connecting-IP)
    set_real_ip_from 103.21.244.0/22;
    set_real_ip_from 103.22.200.0/22;
    set_real_ip_from 103.31.4.0/22;
    set_real_ip_from 104.16.0.0/13;
    set_real_ip_from 104.24.0.0/14;
    set_real_ip_from 108.162.192.0/18;
    set_real_ip_from 131.0.72.0/22;
    set_real_ip_from 141.101.64.0/18;
    set_real_ip_from 162.158.0.0/15;
    set_real_ip_from 172.64.0.0/13;
    set_real_ip_from 173.245.48.0/20;
    set_real_ip_from 188.114.96.0/20;
    set_real_ip_from 190.93.240.0/20;
    set_real_ip_from 197.234.240.0/22;
    set_real_ip_from 198.41.128.0/17;
    set_real_ip_from 2400:cb00::/32;
    set_real_ip_from 2606:4700::/32;
    set_real_ip_from 2803:f800::/32;
    set_real_ip_from 2405:b500::/32;
    set_real_ip_from 2405:8100::/32;
    set_real_ip_from 2a06:98c0::/29;
    set_real_ip_from 2c0f:f248::/32;
    real_ip_header CF-Connecting-IP;

    location / {
        proxy_pass http://127.0.0.1:{PORT};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Workflow to enable a site

0. **Check whether the enabled file is a symlink or a real file** before you edit
   anything — see the trap below. Editing the wrong one silently does nothing.
1. **Check if the app/service is actually running** on the expected port (`ss -tlnp | grep PORT`)
2. **Back up the old config** if it exists: `cp sites-available/{name} sites-available/{name}.bak-cloudflare-migration`
3. **Write the new Cloudflare-compatible config** using the template above (HTTP-only, port 80)
4. **Symlink to sites-enabled** — but only after step 0 confirms it is safe:
   `ln -s /etc/nginx/sites-available/{name} /etc/nginx/sites-enabled/{name}`
5. **Test config**: `nginx -t`
6. **Reload**: `systemctl reload nginx`
7. **Verify**: `curl -sI -H "Host: {subdomain}.vonix.network" http://127.0.0.1/` should hit the right backend

### `sites-enabled/<name>` may be a real file, not a symlink

Do not assume `sites-enabled` points into `sites-available`. On a long-lived host
it is common for an enabled vhost to be a **standalone regular file** left behind
by an older migration, while `sites-available` holds a different, stale copy.
Editing `sites-available` then reloads cleanly and changes nothing.

Confirm before and after every edit:

```bash
ls -l /etc/nginx/sites-enabled/<name>          # '-' = real file, 'l' = symlink
nginx -T 2>/dev/null | grep -c '<your-upstream-name>'   # 0 = your config never loaded
```

Grepping `nginx -T` for a name **you just introduced** (an `upstream` block, a
`location`, a backend port) is the only reliable proof the running nginx has your
file. `nginx -t` passing only proves the configs it already loaded still parse —
it will happily pass while your change is invisible.

When the enabled file is a real file, write **that** path, and back it up first
(`cp ... /var/backups/<name>.enabled-pre-<change>-$(date -u +%Y%m%dT%H%M%SZ)`).
A useful technique if the two copies have drifted: diff them
(`diff sites-enabled/<name> sites-available/<name>`) so you know which is live
before overwriting either.

### Unversioned app JS/CSS must not be given a cache TTL

A fronted app that serves `/admin.js`, `/app.css` and friends from fixed
filenames is broken by any cache lifetime in front of it. `expires 1h` on those
locations makes nginx emit `max-age`, Cloudflare honours it, and the edge then
serves a **20-minute-old bundle** after a deploy. The page runs old code against
new markup: server widgets render empty, features look deleted, and the origin
is already correct. `curl` the origin, watch it serve the right bytes, and the
public URL still returns the old file — that split is the signature.

Two things are needed together:

1. **Revalidate the shell and the bundle.** `add_header Cache-Control "no-cache,
   must-revalidate" always;` plus `expires off;` on the HTML routes *and* on the
   JS/CSS locations. Caching HTML at all pins the old asset URLs into the page.
2. **Version the asset URLs.** Emit `/admin.js?v=<content-hash>` from the server
   so a changed file changes its URL and no cache can conflate the two.

```bash
curl -sD- -o /dev/null https://<host>/admin.js | grep -iE 'cf-cache-status|age|content-length'
# cf-cache-status: HIT, age: 1210, stale size  -> edge cache, not your app
curl -s -o /dev/null -w '%{size_download}\n' \
  --resolve '<host>:443:127.0.0.1' https://<host>/admin.js   # origin, correct size
```

**Still-stale-after-a-fix means the hash is stale.** If you hand-copied the
version table into source, editing the stylesheet ships the old `?v=` and the
browser keeps the previous theme — the fix looks like it did nothing. Generate
the version table **at build time** (a `build.rs`/prebuild step that hashes the
asset directory and emits the lookup) so a hash can never drift from the file it
describes. Then assert it: fetch the URL the served HTML actually references and
assert its bytes contain the new tokens.

When no CDN purge credential is available, do not touch DNS or the API. A
query-string fetch (`?v=probe`) bypasses the stale object and proves the origin
is healthy; state plainly that the edge object expires on its own TTL and that
the versioned URLs prevent a recurrence.

### A CSP violation for a script you did not write is the edge, not the app

A strict `script-src 'self'` on an app that ships no inline script will still log
inline-script violations once the hostname is Cloudflare-proxied. Cloudflare injects
them into the HTML response, from zone settings nobody recorded in the app:

- **JS Detections** (part of Bot Fight Mode) appends an inline loader before `</body>`
  that pulls `/cdn-cgi/challenge-platform/scripts/jsd/main.js`. Its body embeds the
  per-request `__CF$cv$params` (`r:'<ray>'`, `t:'<timestamp>'`), so the text changes on
  every response and **no hash can ever match it**. `'unsafe-inline'` is the only value
  that admits it, which is why turning the feature off is the fix, not editing the CSP.
- **Web Analytics** appends
  `<script src="https://static.cloudflareinsights.com/beacon.min.js/...">`; that needs the
  host in `script-src` plus `cloudflareinsights.com` in `connect-src`.
- **Challenge and detection frames set their own `Permissions-Policy`**, including
  features the origin never sent (`run-ad-auction`, `join-ad-interest-group`,
  `private-aggregation`, `attribution-reporting`). Chrome then prints
  `Unrecognized feature: …` warnings that name no directive in your headers. Grep your
  own policy for the name: absent means the edge, not you.

Tell injection from an app bug before editing anything — compare bytes, not statuses:

```bash
curl -s -H "Host: <host>" https://127.0.0.1/ | grep -c '<script'   # origin
curl -s https://<host>/ | grep -c '<script'                       # public
```

A count that rises through the public name is injection. A count that is zero at both
places means nothing ran, and the page is at fault.

- **Do not relax CSP to silence an injection.** These are third-party scripts on a host
  that holds credentials; `'unsafe-inline'` for a bot's bootstrap is how an XSS becomes an
  account takeover.
- **Turn the feature off zone-side**, which removes the script rather than permitting it:
  Bot Fight Mode Off (drops JS Detections), Web Analytics Off, Rocket Loader Off. These are
  zone settings, so **they apply to every hostname behind the zone** — say so before
  flipping them.
- **A blocked injection usually does not break the page.** Prove the app's own JS ran
  before treating the console as the symptom: evaluate one of its own functions in
  DevTools (`typeof nextUrl`, or the value it returns) and submit a deliberately wrong
  credential to see whether the server's error renders. If both work, the CSP lines are
  cosmetic and the real defect is elsewhere.

### Replacing a site's backend without breaking its sibling paths

When a vhost currently serves one app and must now be served by a new one, route
**only the paths the new app owns** and leave everything else on the old backend.
Budget for this up front by grepping every route in the new app
(`grep -oE '\.route\("[^"]+"' src/main.rs`) and diffing it against the paths in
the vhost.

Things that are easy to destroy and hard to notice:

- **OIDC discovery and OAuth endpoints** — `/.well-known/openid-configuration`
  and `/oauth/*` are consumed by *other* subdomains. Keep them pointed at the old
  auth service or every sibling's sign-in breaks while the main site looks fine.
- **Unimplemented API prefixes** — leave a catch-all `location /api/` on the old
  backend and add more specific `location` blocks for the new app's routes. Exact
  matches (`location = /api/foo`) beat prefix matches, so the new app wins the
  routes it implements and everything else keeps working.
- **Redirects other sites depend on** (a `/wiki` hop, a legacy alias).

Verify the preserved paths return something *meaningful*, not just a non-500: an
OAuth endpoint answering `400` (its own input validation) is healthy, `502` is not.

Use `--resolve` to probe the origin directly and separate origin behaviour from
CDN behaviour:

```bash
for p in / /login /api/servers /healthz; do
  printf '%-20s ' "$p"
  curl -s -o /dev/null -w '%{http_code}\n' \
    --resolve "<host>:443:127.0.0.1" "https://<host>$p"
done
```

Probe **www and the apex separately** — commonly one is a redirect and the other
serves. A `301` on `www` for every path is correct, not a broken route.

### A prefix `location` ending in `/` 301s the path without one

`location ^~ /api/admin/presence/` does **not** match a request for
`/api/admin/presence`. nginx falls through, and its directory redirect answers with
a **301** — which for a `GET` looks like a redirect you did not write, and for a
`POST` breaks the call outright. The route exists in the app and answers 200 on the
origin, so the app looks fine and the public URL does not work.

Use `location = /path` for exact routes. Reach for a prefix only when you want a
whole subtree, and then confirm both forms:

```bash
for p in /api/admin/presence /api/admin/presence/series; do
  printf '%-32s ' "$p"
  curl -s -o /dev/null -w '%{http_code}\n' --resolve "<host>:443:127.0.0.1" "https://<host>$p"
done
```

A `301` where you expected `200` is this, not an auth failure.

### A duplicated directive makes `nginx -t` fail — and nginx keeps the old config

Adding `proxy_read_timeout 130s;` to a `location` that already `include`s a shared
proxy snippet carrying the same directive fails with
`"proxy_read_timeout" directive is duplicate`. That is nginx refusing the whole
config, and `systemctl reload nginx` then does nothing — the site keeps serving the
previous configuration, so the symptom is "my change had no effect" rather than an
outage.

Put the longer timeout in the shared include when several locations need it, and
keep per-location overrides to directives the include does not set. Read the include
before adding a directive next to it.

### Widening a vhost that served exactly one path

A vhost written for a single endpoint usually ends with `location / { return 404; }`.
Adding a UI to that host widens the map, and the failure mode is that the widening
also publishes the backend's internal surfaces, which share the port and are often
protected only by a header the client controls.

- **Write the refusals first.** Before the new proxy, add an explicit deny for every
  internal prefix the backend serves (`location ^~ /console`, `location ^~ /admin`).
  A later catch-all, or a copied `proxy_pass /`, then cannot expose them. Prefix
  matching takes the *longest* match, so order and position do not matter — that is
  why the explicit blocks are durable.
- **A header-based guard is an accident guard, not a trust boundary.** `Host`,
  `X-Forwarded-*`, `X-Real-IP` and `CF-*` are all set by the caller when it connects
  to the port directly. The durable control is that the public router never mounts
  the admin routes, so a widened proxy has nothing to reach. Prove it at the raw
  port, not only through the public name.
- **Method-gate a protocol path** that must accept one verb:
  `limit_except POST { deny all; }` answers `403`, which confirms the path exists.
  Where indistinguishability matters, `if ($request_method != POST) { return 404; }`
  is safe — a `return` is the one `if` form allowed in a location.
- **Never cache the shell.** The HTML carrying asset URLs needs `no-store`; a cached
  shell pins the previous bundle into the next deploy. Leave per-asset caching to
  the app, which knows whether its filenames are content-hashed.

Prove both layers after the reload:

```bash
for p in / /assets/app.js /console/keys /admin/mcp; do
  printf '%-22s ' "$p"
  curl -s -o /dev/null -w '%{http_code}\n' --resolve "<host>:443:127.0.0.1" "https://<host>$p"
done
# then the raw port, forging what a direct caller would send
curl -s -o /dev/null -w 'raw public Host: %{http_code}\n' \
  -H 'Host: <host>' -H 'X-Forwarded-For: 203.0.113.9' http://127.0.0.1:<port>/console/keys
curl -s -o /dev/null -w 'raw loopback Host: %{http_code}\n' \
  -H 'Host: 127.0.0.1:<port>' http://127.0.0.1:<port>/console/keys
```

`404` on the first two raw probes and **not** `404` on the third is the whole
assertion: refused from outside, still present for the internal caller.

## Available site configs (from old VPS migration)

These exist in `sites-available/` but need rewriting for Cloudflare:

| Config | Purpose | Old Backend Port |
|--------|---------|-----------------|
| admin.vonix.network | Venary MUI admin dashboard | 3199 |
| agents.vonix.network | Legacy alias → tectonicagents.net redirect | — |
| ai.vonix.network | Unknown (check config) | TBD |
| api.vonix.network | API service | TBD |
| beta.vonix.network | Beta environment | TBD |
| bmc5-maps.vonix.network | Minecraft map viewer | TBD |
| mcpanel.vonix.network | MCPanel | TBD |
| messenger.vonix.network | Messenger service | TBD |
| mobile-api.vonix.network | Mobile API | TBD |
| ops.vonix.network | Ops dashboard | TBD |
| ops-api.vonix.network | Ops API | TBD |
| panel.vonix.network | Pterodactyl panel | TBD |
| phoenix.vonix.network | Phoenix service | TBD |
| routie.vonix.network | Routie service | TBD |
| social.vonix.network | Social service | TBD |
| tectonicagents.net | Tectonic Agents dashboard + API | 3400 (dash), 8088 (API) |
| theplayer.vonix.network | Player service | TBD |
| uni.vonix.network | Unknown | TBD |
| vanilla-maps.vonix.network | Minecraft vanilla map viewer | TBD |
| vonix.network | Main landing page | TBD |
| wiki.vonix.network | Wiki (BookStack?) | TBD |

## Pitfalls

- **Never enable old configs as-is** — they reference SSL certs that don't exist on this server and listen on 443
- **Always test with `nginx -t` before reload** — a broken config takes down all sites
- **Check the app is actually running** before enabling its nginx proxy — otherwise you'll get 502s
- **The 000-staging-catchall** serves as the default server; don't remove it until you have a proper default
- **Cloudflare IP ranges** in the template may need updating; check https://www.cloudflare.com/ips/

# Host-based path redirects must never swallow API/websocket traffic

## Symptom

An admin/social SPA served on a legacy subdomain loads its HTML fine but every data call fails:
login does nothing, tables stay empty, the console shows HTML where JSON was expected. Public curl of
the site root returns 200, which makes it look healthy.

## Cause

A "legacy subdomain → path on the unified host" middleware rewrote **every** request whose path did not
already start with the target prefix. The admin SPA calls **same-origin** `/api/*`; on `admin.<domain>`
the redirect fired and sent the browser to `/admin/api/*`. The nginx vhost for that hostname proxies
`/api/` to the app but serves everything else from the SPA `root`, so `/admin/api/*` was answered with
the SPA shell — HTML for a fetch that expects JSON.

Measured before/after on the same host:

| Request | Before | After |
|---|---|---|
| `GET /api/settings` | `301 → /admin/api/settings` → HTML | `200 application/json` |
| `GET /api/minecraft/servers` | `301 → …` → HTML | `200 application/json` |
| `GET /api/auth/me` | `301 → …` → HTML | `401 application/json` (correct) |
| `POST /api/auth/login` | `301 → …` | reaches the auth handler |
| `/socket.io/` | unaffected (different prefix) | unaffected |

## The rule

Any host-based URL rewrite must be scoped to **page navigations only**. Compute an explicit
non-page path set and skip the rewrite for it: `/api` and `/api/*`, `/socket.io/*`, `/uploads/*`,
`/health`. Do not infer "is this an API call" from the absence of a file extension or an `Accept`
header — check the path.

```js
const isNonPagePath =
    req.path === '/api' || req.path.startsWith('/api/') ||
    req.path.startsWith('/socket.io/') ||
    req.path.startsWith('/uploads/') ||
    req.path === '/health' || req.path.startsWith('/health/');
if (!isNonPagePath) {
    if (host.startsWith('admin.') && !req.path.startsWith('/admin')) { /* redirect page */ }
    // …other legacy hosts
}
```

Keep other legacy aliases (in-app path aliases such as `/disadmin → /admin/discord`) outside the guard:
they are page paths and must keep redirecting.

## Verifying it (and its absence)

Probe the **bare origin with an explicit `Host` header** so you exercise app and nginx routing without
DNS or Cloudflare in the way, then confirm the same result on the public URL:

```bash
for p in / /admin /api/settings /api/minecraft/servers /api/auth/me /health; do
  printf '%-26s ' "$p"
  curl -sSk -o /dev/null -w '%{http_code} ct=%{content_type} loc=%{redirect_url}\n' \
    -H 'Host: admin.example.network' "https://127.0.0.1$p"
done
```

Assert `Content-Type` is `application/json` (or a real `401`/`400` JSON) for API paths — a `200` with
`text/html` is the failure in disguise. Repeat for the unified host as a regression control.

## Do not be fooled by nginx serving the SPA shell for page routes

On these vhosts `location / { try_files $uri /index.html; }` answers any unmatched **page** path with the
admin shell. A deep-link such as `/users` returning `200 text/html` is correct and never reaches the app;
do not read it as "the redirect is broken" or as evidence about the API fix. Check the response headers:
an nginx-served shell has no app-set headers and a `Last-Modified`/`ETag` for the file on disk.

## Cold-cache boot stall is a separate, environmental failure

After restarting this app on a small VPS, the process sat in `D` state with **0 CPU time** and never bound
its port. `/proc/<pid>/stack` showed `folio_wait_bit_common → filemap_update_page → ext4_file_read_iter`
— a blocking page-cache read while requiring cold `node_modules`, with a different module each attempt.
`/proc/pressure/io` reported `some avg10=99%` / `full avg10=96%`. Reading 400 small JS files took 66s.
The app finally bound after ~135s once the cache warmed.

Diagnose it with: `ps -o stat,time`, `cat /proc/<pid>/stack`, `cat /proc/pressure/io`, `vmstat 1 3`, and a
hand read of the blocking file. Distinguish it from a code defect by confirming the file itself reads fine
and that a fresh process wedges on a *different* module. Do not roll back a correct code change for this;
warm the cache (or preload the module tree) and let it bind.

# Admin host auth: serving the SPA shell for /login breaks the sign-in loop

## Symptom

"admin.<domain> not seeing logged in properly": the admin SPA loads, then shows "Sign in required" and
clicking it appears to do nothing. Every request to `/api/auth/me` returns **401**.

## Cause chain (all three must be fixed; they mask each other)

1. **Unscoped host rewrite mangles API calls.** A legacy-host middleware rewrote any path not starting
   with the target prefix. The SPA calls **same-origin** `/api/*`, so on `admin.<host>` the browser was
   sent to `/admin/api/*`, which the vhost answers from its SPA `root` — **HTML where JSON was expected**.
   Fix: exempt `/api`, `/api/*`, `/socket.io/*`, `/uploads/*`, `/health` from the rewrite.
2. **nginx serves the SPA shell for the auth path.** With `location / { try_files $uri /index.html; }`,
   the SPA's same-origin `/login` href resolves to the **admin shell (200 text/html)**, never the real
   login page — a dead end that looks like a silent click. Fix in the vhost: send
   `^/(login|register|forgot-password|reset-password)(/|$)` somewhere real.
3. **Do not proxy that path back into the app on the legacy host.** Doing so made the app try
   `public/admin.html`, which does not exist → **500 ENOENT**. `public/index.html` is the unified app
   shell, not a per-host file; the admin build is served from `admin-mui/dist` by nginx, so the app has
   no admin HTML to send.

**Correct fix for (2)+(3):** `return 302 https://<unified-host>$request_uri;` for the auth paths. The
session cookie is set on the unified origin with `Domain=.<unified-host>`, which already covers the
`admin.` subdomain, so a single apex sign-in authenticates the admin SPA too. Preserve the SPA's
`?next=` by passing `$request_uri` through.

## Verify like this

```bash
# app-level (bypass nginx) — isolates middleware behaviour
curl -sS -o /dev/null -w '%{http_code} loc=%{redirect_url}\n' -H 'Host: admin.example.network' http://127.0.0.1:3199/login
# through nginx
curl -sSk -o /dev/null -w '%{http_code} loc=%{redirect_url} ct=%{content_type}\n' -H 'Host: admin.example.network' https://127.0.0.1/login
```

Assert: `/api/*` returns `application/json` (a real `401` JSON is correct), `/login` **302s to the apex**,
and `/` still returns the SPA. Then walk the public chain hop by hop and confirm it terminates on the
apex login page with a `200`, not another SPA shell.

**Heads-up:** `127.0.0.1` inside a WSL/dev box is not the remote server. Probe over ssh, or the whole
matrix silently returns empty results.

## Distinguish nginx-served from app-served

An nginx-served static file carries a `Last-Modified`/`ETag` for the file on disk and no app headers. Use
that to tell "the shell answered" from "the app answered" before drawing conclusions.

# Admin MUI preview migration pattern

Session learning from Venary Admin redesign work: when introducing a true React/MUI dashboard into an existing no-build vanilla admin SPA, keep it as an isolated preview until it is verified.

## Use when
- The current admin route is vanilla HTML/CSS/ES modules, but the user wants a real Material UI / React-grade dashboard feel.
- The public website and legacy admin must not be disrupted.
- The user asks for a safe recommended option or overnight dashboard work.

## Pattern
1. **Do not replace the live admin shell first.** Create a sibling preview app, e.g. `admin-mui/`, and build to a separate public prefix such as `public/admin-next/`.
2. **Use a static Astro + React + MUI build** when the host app is Express/nginx and the preview can call the same existing APIs from the browser.
3. **Keep current workflows linked.** Read live dashboard data where safe, but send destructive/complex editor actions back to the legacy admin pages until the preview is approved.
4. **Preserve routes explicitly.** Generate at least `/`, `/dashboard/`, and `/minecraft/` under the preview prefix so direct links work.
5. **Verify the preview as a public route, not just a local build.** A built `index.html` is not enough if nginx or Express falls back to the legacy SPA shell.

## Nginx / Express gotcha
If nginx has a generic admin SPA fallback such as `location / { try_files /admin.html =404; }`, then `/admin-next/` directory URLs can incorrectly serve legacy `admin.html` even when `public/admin-next/index.html` exists.

Fix with a higher-priority nginx location, before the generic SPA fallback:

```nginx
location = /admin-next {
    return 301 /admin-next/;
}
location ^~ /admin-next/ {
    try_files $uri $uri/index.html /admin-next/index.html =404;
    add_header Cache-Control "no-store" always;
}
```

If Express also serves static files with `index: false`, add explicit Express routes for `/admin-next`, `/admin-next/dashboard`, `/admin-next/minecraft` so direct local-origin probes work too.

## Verification ladder
Run all of these before saying the preview exists:

1. `npm run build` from the preview package.
2. `npm audit --omit=dev` for the preview package; if the preview package is isolated, upgrading Astro/React integration is usually safer than carrying known build-tool advisories.
3. Syntax/config checks: `node --check server/app.js`, `nginx -t` if nginx was touched.
4. Service status after reload/restart: `systemctl is-active venary nginx`.
5. Origin checks with Host header and `X-Forwarded-Proto: https`.
6. Public HTTPS checks for:
   - `https://admin.vonix.network/admin-next/` → title `Venary Admin — MUI Preview`, contains `/admin-next/_astro/`, does **not** contain legacy `/js/admin/app.js`.
   - `https://admin.vonix.network/` → still legacy `Venary Admin`, contains legacy admin JS.
   - any public website route the user is worried about.
7. Browser check `/admin-next/` and confirm no console errors. If unauthenticated, the expected state is the preview sign-in gate, not the full dashboard.

## User workflow preference captured
WeedMeister corrected course when the agent drifted to VG while dashboard/website was the priority. For dashboard redesign sessions, keep the lane explicit: dashboard/admin/public website first; pause unrelated code lanes until the user explicitly clears them.

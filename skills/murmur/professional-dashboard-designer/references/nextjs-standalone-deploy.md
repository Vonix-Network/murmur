# Deploying a Next.js App Router app (standalone output) behind nginx + systemd

Captured deploying the Tectonic Agents dashboard to `agents.vonix.network`. The app
builds green but a silent runtime bug bit on deploy — worth a permanent checklist.

## Build for standalone
- In `next.config.mjs`: `output: 'standalone'`. Build with the runtime env baked:
  `NEXT_PUBLIC_USE_MOCK=1 NEXT_PUBLIC_CONTROL_PLANE_URL=https://host/api npm run build`.
- Build from a **clean `git archive` of the committed dashboard**, not the live working
  tree, when a background worker may still be editing files:
  `git archive HEAD:dashboard --prefix=dashboard/ | tar -x -C /tmp/build` then
  `npm ci && npm run build` there. This isolates the deploy from in-flight edits.

## THE STATIC-COPY NESTING BUG (the main gotcha)
Next standalone output is three pieces that must land in the deploy dir like this:
```
/opt/app/                     <- cp -r .next/standalone/.  (server.js + minimal node_modules)
/opt/app/.next/static/...     <- the static chunks
/opt/app/public/...           <- public assets (if any)
```
The trap: `.next/standalone` ALREADY contains a `.next/` dir. If you then run
`cp -r .next/static /opt/app/.next/static`, cp copies the *directory into* the
existing `static` dir → you get `/opt/app/.next/static/static/chunks/...` (nested).
The server's HTML manifest references `/_next/static/chunks/986-*.js` but the file
now lives at `.next/static/static/chunks/...`, so **every JS chunk 404s**.

### Symptom (how it presents)
- Page renders (SSR HTML is correct) but is **not interactive** — hydration fails.
- Browser console: `Failed to load resource: 404` for `/_next/static/chunks/*.js`,
  then `Refused to execute script ... MIME type ('text/html') is not executable`,
  then `ChunkLoadError: Loading chunk N failed` and React error #423.
- `curl -s -o /dev/null -w '%{http_code} %{content_type}' http://127.0.0.1:PORT/_next/static/chunks/<hash>.js`
  returns `404 text/html` instead of `200 application/javascript`.

### Correct copy (contents-into, never dir-into)
```bash
rm -rf /opt/app && mkdir -p /opt/app
cp -r .next/standalone/. /opt/app/
rm -rf /opt/app/.next/static && mkdir -p /opt/app/.next/static
cp -r .next/static/.  /opt/app/.next/static/   # trailing /. copies CONTENTS
[ -d public ] && cp -r public /opt/app/public
```
Verify before restarting: `ls /opt/app/.next/static/static 2>/dev/null && echo NESTED-BUG`
and compare `ls .next/static/chunks | wc -l` (build) vs the deploy dir (must match).

## systemd unit for the standalone server
- `ExecStart=/root/.nvm/versions/node/vX/bin/node server.js`, `WorkingDirectory=/opt/app`,
  `Environment=PORT=... HOSTNAME=127.0.0.1 NODE_ENV=production`.
- **`ProtectHome=true` breaks it** with `status=203/EXEC` when the node binary lives
  under `/root/.nvm/...` (i.e. under HOME). Drop `ProtectHome` (or use a node outside
  HOME). Keep `NoNewPrivileges` + `PrivateTmp`.

## Post-deploy verification ladder (do ALL of these)
1. `systemctl is-active <svc>` = active (not `activating` — that means crash-looping).
2. `curl -sw '%{http_code}' http://127.0.0.1:PORT/` = 200 (not a redirect if it's a landing).
3. Fetch 2-3 referenced chunks → `200 application/javascript`.
4. **Load in a real browser and read the console** — zero errors. SSR-200 alone does
   NOT prove the page works; hydration can be silently broken. This is exactly the
   class of bug the owner's "visual QA with browser screenshots" rule is meant to catch.

## Cache mismatch: browser cache vs CDN edge cache

A stale client requesting old chunk hashes after a redeploy looks identical to the
nesting bug. First separate deploy bug from cache by checking whether the **freshly
server-rendered HTML** references chunks that exist on disk
(`curl / | grep -oE 'chunks/[^"]+\.js'` then `ls` each). Fresh HTML referencing
missing files → real deploy bug.

Then separate the two cache layers, because only one of them is the user's problem:

- **Browser cache** — a single stale tab. Hard-reload or a query param fixes it.
- **CDN/edge cache** — the edge holds the old bundle and serves it to *everyone*.
  Hard-reload does not help, and `Network.setCacheDisabled` in CDP/DevTools
  disables the **browser** cache only; the edge still returns its copy. This is
  the one that produces the confusing report "the feature is just missing".

Distinguish by comparing the public URL against the origin for the same path:

```bash
curl -s -D - -o /dev/null "https://<host>/app.js" | grep -iE 'content-length|cf-cache-status|age|cache-control'
curl -s -D - -o /dev/null --resolve "<host>:443:127.0.0.1" "https://<host>/app.js" | grep -iE 'content-length|cache-control'
```

A different `content-length` plus `cf-cache-status: HIT` and a non-zero `age`
is an edge-cache hit on an obsolete artifact: the origin is correct and the
public edge is wrong. Symptom in the browser is diagnostic — new markup, and the
functions the new bundle defines are `undefined`.

**Durable fix: content hash in the URL.** An `expires 1h` (or any TTL) on a stable
filename is the root cause; raising or lowering the TTL only changes how long the
window lasts. Rewrite asset references to `/app.js?v=<content-hash>` at serve time
and send `Cache-Control: no-cache, must-revalidate` for HTML, JS and CSS. The URL
changes when the file changes, so no cache can conflate two generations.
Fingerprinted filenames work equally well; a bare TTL on an unversioned filename
does not.

Also expect to need one cache-busted load to escape an object already sitting in
the edge; a stale entry expires on its own schedule and the new URLs sidestep it
without a manual purge.

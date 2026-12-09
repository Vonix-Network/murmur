# Home-site service worker cache (public/sw.js)

`vonix.network` (Astro build in `/var/www/VonixNetworkHome-v13-work`) ships a
service worker at `public/sw.js` → `dist/sw.js`. It's a network-first HTML
cache with a `RUNTIME_CACHE` + `STATIC_CACHE` keyed by `SW_VERSION`.

## The trap

After a build + `chmod -R a+rX dist`, live nginx serves fresh HTML — but
returning visitors still see the OLD hero / OLD copy / OLD buttons on a
normal `Ctrl+R` reload, then see the fresh content on `Ctrl+Shift+R`, then
back to old on the next `Ctrl+R`. That alternation is the fingerprint.

Root cause: `networkFirstHTML()` has a 1s timeout that falls back to
`caches.match(request)` in `vonix-runtime-<SW_VERSION>`. If the network
response arrives after 1s (Cloudflare cold path, slow DNS, whatever), the
user is served the cached HTML instead. `Ctrl+Shift+R` sends
`Cache-Control: no-cache` which bypasses the SW entirely, so hard reload
always looks fresh.

Adding `?verify=…` query strings does NOT bust this — the SW keys on the
full request URL and only serves cached HTML for the *exact* URL, but
Astro navigation hits the base path, which IS cached.

## The fix (every time you change hero copy, add/remove sections, change page structure)

Bump `SW_VERSION` in `public/sw.js`:

```js
const SW_VERSION = 'vN-YYYY-MM-DD-<slug>';
```

Then build and mirror the new SW into `dist/`:

```bash
cd /var/www/VonixNetworkHome-v13-work
node node_modules/astro/astro.js build   # via /root/.nvm/versions/node/v22.22.2/bin/node
chmod -R a+rX dist
# `dist/sw.js` is generated from public/sw.js during build; verify:
head -3 dist/sw.js
```

On the browser's next navigation the new SW installs, activates, purges
every cache whose name doesn't match the new version (see the `activate`
handler), and every subsequent reload — soft or hard — matches.

## Rule of thumb

- Structural HTML change (hero copy, sections added/removed, new CTA) →
  MUST bump `SW_VERSION`.
- Data-only change served from `/data/*.json` → no bump needed; the SW
  doesn't cache those (they're not `/_astro/`, `/icons/`, or `/assets/`
  and the response is JSON not HTML).
- New asset under `/assets/` → the STATIC_CACHE is cache-first. Either
  give the file a new filename OR bump `SW_VERSION` so the old
  `vonix-static-*` cache is purged.

## Verification ladder

1. `curl -sSI https://vonix.network/minecraft/` — confirms nginx
   `cache-control: no-cache` is set (this is the CDN edge; not the SW).
2. Open in a fresh incognito window and `Ctrl+R` — should show fresh
   content immediately. Incognito has no SW registered yet.
3. In a normal window: DevTools → Application → Service Workers →
   confirm the new `SW_VERSION` is active, not just "waiting to
   activate". If it's stuck waiting, hit "skipWaiting" once — the SW's
   own `install` handler calls it, but a page refresh is needed to
   trigger activation.

## Pitfalls

- Editing only `public/sw.js` without rebuilding leaves stale
  `dist/sw.js`. `cp public/sw.js dist/sw.js` is safe post-build; the
  file is not hashed.
- If you forget to bump the version, users will keep alternating between
  old and new HTML for hours (until the runtime cache entry naturally
  expires — which for `no-cache` HTML is essentially never, because
  `networkFirstHTML` writes every successful response back to the
  cache).
- Cloudflare `cf-cache-status: DYNAMIC` on the HTML response means CF is
  NOT caching it; the browser's SW is the only cache in play. Don't
  chase CF purges for this class of bug.

# Porting a separately-built frontend into the unified service

Use when folding another standalone site/build (Astro, Vite/React, static HTML)
into the Venary AIO service so it serves from a path on the one origin.

The recurring landmine: **independently-built frontends emit root-absolute
asset paths** (`/_astro/…`, `/assets/…`, `/icons/…`). Two of them, or one of
them plus the host app, collide at the public root and silently break each
other — the page still returns 200 and renders its title, but its CSS/JS 404s.

## Procedure

### 1. Namespace the build output

```bash
rsync -a <source>/dist/ public/<ns>/        # e.g. public/landing/, public/admin-ui/
```

Never drop a second frontend at the public root. Give each its own dir.

### 2. Rewrite root-absolute refs into the namespace

For a hand-port (no build-time base option):

```js
// rewrite in every .html/.js/.css under the namespaced dir
/\/_astro\//g → '/<ns>/_astro/'
/(["'\x27(])\/assets\//g → '$1/<ns>/assets/'
// …and /icons/, /data/ similarly
```

Use a build-time base instead when the project supports it (cleaner — the
bundler rewrites asset refs AND you can pass a router basename):

```bash
VITE_BUILD_BASE=/admin/ VITE_ROUTER_BASE=/admin VITE_API_BASE= npm run build
```

- Vite `base` rewrites emitted asset URLs.
- A client-side router (React Router) also needs its basename set from the same
  value: `<BrowserRouter basename={import.meta.env.VITE_ROUTER_BASE || '/'}>`,
  plus `base: process.env.VITE_BUILD_BASE || '/'` in `vite.config`.
- Empty API base ⇒ the SPA calls same-origin `/api`.

### 3. Register routes BEFORE the SPA catch-all

The host app usually ends with `app.get('*', …)` serving its own shell. Mount
the ported surface's static dir and its SPA fallback **above** that, or the
catch-all swallows every path.

Serve the bare mount path explicitly to avoid `express.static`'s directory
301: `app.get(/^\/admin\/?$/, …sendFile(index.html))` before
`app.use('/admin', express.static(dir, { index: false, redirect: false }))`.

Guard the SPA fallback so asset-looking paths (containing a file extension)
return a real 404 instead of HTML.

### 4. Kill baked-in cross-site navigation

Built bundles often hardcode the old canonical domain for sign-in/logout links
and API base. Grep the **source** (not just the bundle) for the domain:

```bash
grep -rn 'vonix\.network' <src>/ | grep -v __fixtures__
```

- A `MAIN_SITE = 'https://…'` constant → set to `''` (same-origin; keeps the
  session cookie and does not navigate out).
- An embedded API base → rebuild with the empty/base option above.
- `__fixtures__/` matches are mock data, cosmetic — leave them.

### 5. Verify by crawling, not by status code

A 200 on the page proves nothing about its assets. Crawl the served HTML and
assert every local ref resolves:

```js
const refs = [...new Set([...html.matchAll(/(?:src|href)="\/([^"]+)"/g)]
  .map(m => m[1]))];
// GET each; any >= 400 is a broken asset
```

Do this for the mount root **and** one deep client route (e.g. `/admin/users`),
and confirm the API is not shadowed (a 401 proves auth ran rather than the SPA
fallback catching it).

## Reporting the split honestly

The ported surfaces remain **separately built artifacts** unless you add a root
build script. Say so rather than implying a single build produces everything.
Also check whether a `.gitignore`'d build dir needs rebuilding to reproduce the
state — a hand-copied `dist/` is not reproducible.

# Astro service-worker cache closure

Use this reference for Astro/Vite static sites that register a service worker and publish structural HTML changes through a fixed nginx `dist/` root.

## Failure signature

A fresh `curl` or a fresh browser context shows the new page, while a returning browser shows the previous hero/copy/buttons. `Cache-Control: no-cache` and Cloudflare `cf-cache-status: DYNAMIC` do not clear this finding: the browser service worker may be serving a cached HTML response after its network-first timeout.

A public `200`, local build, or source `public/sw.js` presence is not deployment/user-path proof. Inspect the worker version and cache namespaces before blaming CDN state.

## Candidate closure

1. Inspect both `public/sw.js` and generated `dist/sw.js` before pinning.
2. For hero copy, route, section, layout, or above-the-fold CTA changes, bump `SW_VERSION` in the same candidate. Do not publish a structural HTML candidate with an unchanged worker namespace.
3. Rebuild from the composed current-live tree plus the pinned paths.
4. Assert:
   - `dist/sw.js` is byte-identical to the candidate `public/sw.js`;
   - the new version marker is present and the exact immediately preceding live marker is absent;
   - cache bypass rules and fetch strategy are unchanged;
   - the generated homepage still has its candidate-specific H1/links and honest unavailable state.
5. Treat a worker-only repair as a successor candidate. Recompute the manifest/pin and obtain fresh independent verification; prior page acceptance is stale for the new artifact chain.

## Race-free local upgrade probe

Do not seed an old cache from `about:blank`: the Cache API is unavailable there in Chromium. Also do not seed asynchronously in an init script and immediately navigate; page load/service-worker registration can race the seed.

Use a same-origin document that does not register the worker, then navigate to the homepage:

```python
page.goto(BASE.rstrip('/') + '/sw.js', wait_until='domcontentloaded')
page.evaluate("""async (name) => {
  const cache = await caches.open(name)
  await cache.put('/old-homepage', new Response('old cached homepage'))
  return true
}""", OLD_CACHE)
page.goto(BASE, wait_until='domcontentloaded')
page.wait_for_timeout(1500)
registration = page.evaluate("""async () => {
  const reg = await navigator.serviceWorker.ready
  return {scriptURL: reg.active?.scriptURL, state: reg.active?.state}
}""")
page.reload(wait_until='domcontentloaded')
page.wait_for_timeout(500)
keys = page.evaluate('caches.keys()')
assert registration['state'] == 'activated'
assert page.evaluate('navigator.serviceWorker.controller?.scriptURL')
assert OLD_CACHE not in keys
assert NEW_MARKER in page.evaluate("fetch('/sw.js', {cache:'no-store'}).then(r => r.text())")
```

Record the cache keys, worker state, controller URL, H1, page errors, and marker checks in a durable report outside the candidate. `OLD_CACHE` and any old static-cache name must be derived from the exact marker currently served by the live predecessor, not from a much older historical release; a clean context or a stale marker from an earlier migration does not prove returning-client closure.

## Public-edge probe

Run both direct HTTP and a fresh public browser context:

- `GET /sw.js`: 200, JavaScript content type, `Cache-Control: no-cache`, new marker, old marker absent;
- `GET /`: 200, new H1 and destination links;
- representative sibling routes and changed assets: 200;
- retained rollback/dotfile paths: intentional 403;
- unknown path: 404;
- nginx syntax and active worker: pass/active;
- fresh context: worker activated, controls the page, old cache namespace absent, new runtime/static namespaces present.

For pages with auth/API polling, do not wait indefinitely for `networkidle`. Use `DOMContentLoaded` plus a bounded settle wait, then classify expected unauthenticated `401` responses (for example `/auth/me`) separately from page exceptions and failed homepage assets. A transient console 404 should be identified by URL before it is recorded as a release defect.

## Effect and rollback

Back up the current worker source and complete deployed `dist`. Apply only the pinned worker source path, copy the regenerated `dist` to a same-filesystem hidden sibling, then use:

```bash
mv -T --exchange --no-copy "$LIVE/dist" "$LIVE/.dist-publish-<candidate>"
```

Read back the new and retained-old worker hashes immediately. Do not reload nginx solely for a static-root exchange when the vhost is unchanged, but still run `nginx -t` and verify the worker is active. Keep the old sibling and timestamped archive until owner cleanup authority.

## Pitfalls

- Query-string verification alone does not fix the base-path cache entry used by normal Astro navigation.
- `cf-cache-status: DYNAMIC` means the edge is not the likely stale HTML source when the service worker still has the old namespace.
- A screenshot from a fresh context can pass while an existing client remains stale; test the worker update/activation path explicitly.
- A failed browser `networkidle` wait is not a page failure when ongoing API/auth requests are expected; rerun with `DOMContentLoaded` and bounded settling.
- Do not overwrite an accepted pin after discovering a packet/manifest recipe defect. Preserve the no-verdict run, issue a successor pin with an explicit canonicalization recipe, and rerun independent verification.

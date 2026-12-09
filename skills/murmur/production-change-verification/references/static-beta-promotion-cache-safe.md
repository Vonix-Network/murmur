# Cache-safe beta static-artifact promotion

Use this reference when an owner asks to promote a beta homepage or static site into production while preserving an already-accepted frontend behavior fix.

## Why the extra gate exists

A beta `dist/` can be newer in visual design but older in behavioral chunks. First compare the compiled candidate against the currently accepted/live artifact. If the beta bundle reintroduces a stagger, aggregate failure, stale membership fallback, or other accepted-fix regression, do not promote it unchanged. Compose a successor from the beta design plus the accepted behavioral chunks, preserving compatible import names or updating every dependent reference.

## Cache identity is part of correctness

For immutable static assets, a cache-busting URL reaching the origin is not proof that the normal browser URL is correct. The normal URL may be an older CDN/browser/service-worker cache hit.

1. Fetch the exact bare asset URLs referenced by the live HTML.
2. Record `Cache-Control`, CDN cache status, age, status, byte count, and SHA-256.
3. Repeat at least one bare request and require the same candidate bytes on a cache hit.
4. Compare the bare public bytes to the active local artifact, not only to a query-string response.

If an old immutable filename can still resolve to an older bundle, do not reuse it for repaired content. Rename the repaired chunks to unique names, update all HTML/JS imports, and verify old names are absent from the candidate. Increment the service-worker version/cache namespace so activation removes the old static cache. The live route must reference the new names.

## Candidate and effect sequence

- Freeze a successor pin when composing or renaming the artifact; do not reuse the prior verifier verdict.
- Require manifest equality, local reference closure, no special files/symlinks, syntax checks, and a runtime harness for the exact compiled bundle.
- Use an independent read-only verifier against the exact successor.
- Preserve the immediately prior release and the prior production rollback separately.
- Exchange static release directories atomically; do not mutate the active directory in place.
- After exchange, verify the live HTML references the new names, bare unique asset URLs return HTTP 200, repeated requests remain candidate-identical on cache HIT, and representative routes/security boundaries still pass.

## Server-list-specific semantic gates

For a concurrent world/server status loader, inspect the exact compiled chunks and verify:

- every requested ID enters one `Promise.all(...map(async ...))` fan-out without an index-based delay;
- each request receives a distinct `AbortController` signal and aborts at the bounded timeout (2.5 seconds in the Vonix implementation);
- a timeout/failure becomes an explicit error/unknown result and does not throw an aggregate failure that prevents registry rendering;
- the API client accepts and forwards `RequestInit`/`AbortSignal` to `fetch`;
- the world browser renders the live membership before status completion, keeps the existing polling interval, and treats error state as unknown rather than offline.

A source assertion is insufficient: run a mocked compiled-bundle harness with fast and hanging probes, requiring near-zero start spread, fast-result preservation, signal presence, bounded timeout, and non-throwing error results.

## Evidence/reporting

Record the cache-integrity finding, the successor relationship, exact active/rollback roots, manifest and primary asset hashes, bare public cache observations, and any unavailable visual-browser gate. Do not claim the fix is universally live from a cache-busted response alone. A passing query-string probe with a stale bare cache is a deployment residual requiring a cache-safe successor.

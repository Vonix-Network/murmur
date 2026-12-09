# Preview-origin CORS repair reference

Use when an owner preview shows `Failed to fetch` but direct API probes return JSON.

## Reproduction matrix

Probe the exact API route with three origins and both request classes:

- `GET` with `Origin: https://preview.example`
- `OPTIONS` with `Origin`, `Access-Control-Request-Method: GET`, and the minimal requested headers
- Repeat for the production origin and a denied origin

Capture only status plus `Access-Control-*`, `Vary`, `Content-Type`, and relevant cache headers. Never capture bodies, cookies, or credentials.

Interpretation:

- `2xx` JSON without `Access-Control-Allow-Origin` means the API answered but the browser must reject the response.
- Preview `GET`/preflight should echo the exact preview origin when explicitly allowed.
- Denied origins may still receive `2xx`/`204`, but must receive no CORS headers.
- Credentialed global CORS and non-credentialed public-read CORS are separate contracts. Do not merge them for convenience.

## Safe candidate shape

1. Inspect the middleware mount and allowlist first.
2. Add exactly the preview origin to the existing public-read allowlist.
3. Do not use `*`, add `Access-Control-Allow-Credentials`, broaden methods/headers, or attach the middleware to auth/admin/mutation routes.
4. Pin pre-change and candidate hashes, save a rollback copy, and require an exact diff.
5. Run syntax/require checks before activation.

## Independent verification

Prepare the check plan before reading worker output. Avoid recursive searches over workflow/log directories because they can reveal conclusions before the fresh live checks and invalidate verifier ordering. If the verifier sees conclusions early or violates read-only scope, record `BLOCKED` and rerun with an exact file/probe allowlist.

Fresh gates after activation:

- candidate hash matches the accepted candidate;
- service is active and the runtime port/readiness path responds;
- preview `GET` and `OPTIONS` return the expected exact-origin headers;
- production origin remains unchanged;
- denied origin remains headerless;
- auth route remains without preview ACAO;
- browser DOM shows live data, not an error/fallback state;
- browser console has no CORS/JavaScript errors.

Acceptance is not deployment authority. A service restart/config effect remains separately authorized and must have its own read-back.

# Preview reverse-proxy residual repair and edge verification

Use this reference when a Cloudflare-fronted static preview has residual `noindex` or cross-origin auth issues after an otherwise accepted artifact update.

## Bounded repair contract

1. Separate artifact acceptance from edge/config effect authority. Pin the exact vhost/map candidate, back up every live file, and keep production roots and application source outside the candidate unless the defect is demonstrably application-owned.
2. Run `nginx -t` against the installed aggregate configuration before reload. For an nginx-only candidate, do not restart the application service; record its PID before and after.
3. Reload only the required proxy service. Preserve an exact rollback directory containing the prior vhosts and map file.

## Nginx header inheritance

`add_header` is inherited only when the child context has no `add_header`; one location-level header can suppress the server-level security headers. In every affected location, repeat the required security set (`Strict-Transport-Security`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, and any preview-only `X-Robots-Tag`). Verify `/`, login, health, and an asset location independently. Keep cache directives and hidden-path denial unchanged.

## Exact-origin auth CORS

- Put maps in `http` scope (`conf.d/*.conf`), with a default empty value and an exact preview origin; never use `*` for credentialed routes.
- Treat `/auth/*` and legacy `/api/auth/*` as separate route families. Confirm rewrite/proxy URI and query-argument preservation.
- Normal auth responses should emit only exact-origin `Access-Control-Allow-Origin`, `Access-Control-Allow-Credentials: true`, and `Vary: Origin`.
- Preflight-only `Access-Control-Allow-Methods`, `Access-Control-Allow-Headers`, and `Access-Control-Max-Age` must be keyed by the exact `OPTIONS:<origin>` tuple, not by origin alone.
- Decide one owner for normal-response CORS. If the application allowlist does not include the preview origin, nginx may own the exact preview response headers; never make both layers emit the same headers.
- Verify the allowed preview origin, an existing production origin, and a denied origin. Denied/production requests must not receive preview headers; public-read CORS must remain unchanged.

A safe nginx pattern is a return-only `if` for the exact preflight tuple, followed by the unchanged backend proxy. Keep the `if` side-effect-free except for `return 204` and headers in the surrounding location.

## Public verification behind Cloudflare

A generic automated client can receive an edge `403` (for example, an anti-bot response) before reaching the origin. Do not treat that as origin evidence. Use a second independent public path such as a browser or curl with a normal browser user-agent, add a harmless cache-busting query, and record the Cloudflare response separately from the origin contract. Do not use `curl -f` when `401` is an expected signed-out result: it aborts the verifier before the response-header assertions run.

Minimum read-only matrix:

```text
preview /, /login/, /healthz: 200 + X-Robots-Tag: noindex, nofollow
/auth/me and /api/auth/me OPTIONS from preview: 204 + exact preflight headers
/auth/me and /api/auth/me GET from preview: expected 401/2xx + normal CORS only
same routes from production and denied origins: no preview ACAO
one public-read API route from preview: existing public-read CORS unchanged
```

Validate both the response status/body class and headers. A browser rendering check is useful for the user path, but it does not replace the direct header matrix. Store raw headers and a compact machine-readable result for rollback/acceptance evidence.

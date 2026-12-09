# Preview static release and origin matrix

Use this reference for an owner-authorized static-site preview update after the candidate has already passed acceptance. It captures the reusable Vonix pattern from the v4 Mobile Edition preview cutover.

## Scope and rollback

- Keep the candidate outside production source and stage only its built `dist/` payload.
- Preflight the preview nginx vhost, active `current` symlink, prior release, certificate path, root, `/healthz`, security headers, and production root.
- Stage into a unique immutable release directory such as `/var/www/vonix-preview/releases/<timestamp>-<candidate-prefix>`.
- Preserve a rollback copy or prior release; switch only `current` atomically with `ln -sfn`.
- Normalize static directories to `0755`, files to `0644`, and the webserver-readable owner/group. Generate `SHA256SUMS` with the checksum file excluded, then run `sha256sum -c` before and after the switch.
- Read back the active target and compare every candidate payload file by relative path, byte count, and SHA-256. A matching `index.html` alone is not full artifact closure.

## Public edge verification

Verify the actual HTTPS edge, not only source config or local files:

```text
https://preview.example/
https://preview.example/healthz
https://preview.example/login/
representative content and feature routes
```

For each route record HTTP status, content type, cache policy, `X-Robots-Tag`, HSTS, frame/nosniff/referrer protections, and expected title/content. Preserve production isolation evidence by reading the production root and public production index/body hash separately; do not call a preview effect a production deploy.

A server-level nginx `add_header` is not inherited when a more specific `location` declares its own `add_header`; inheritance replaces the parent header set. Therefore verify `curl -I` on `/`, `/login/`, and a representative route. If the vhost source says `X-Robots-Tag: noindex, nofollow` but the public response omits it, report the containment warning and fix the location-level header set in a separate scoped config candidate before formal external review. Do not infer noindex from the vhost source.

## Exact preview-origin API matrix

For each API path requested by the built browser candidate, record:

1. direct `GET` from `Origin: https://preview.example`;
2. exact `OPTIONS` preflight when requests use cookies, `Content-Type: application/json`, Authorization, or other non-simple headers;
3. status, content type, `Access-Control-Allow-Origin`, `Access-Control-Allow-Credentials`, methods, allowed headers, and `Vary`;
4. one denied-origin negative probe;
5. a separate production-origin comparison.

Keep public-read routes separate from auth/session routes. A public endpoint can be healthy while `/auth/me` remains unusable in the browser. An auth `OPTIONS` response that is `200 text/html` or only advertises `Allow: GET,HEAD` without CORS headers is a CORS residual, not a successful preflight. A signed-out `401` is expected only when the browser receives the required CORS headers; without them, Playwright reports `net::ERR_FAILED` and console CORS errors instead of exposing the real `401`.

Do not use a local CORS normalization proxy as evidence of the deployed preview origin. It is useful for candidate acceptance when clearly labeled, but post-cutover verification must include direct public-origin browser requests. Never broaden credentialed auth CORS or use wildcard ACAO to make a preview pass without a separately pinned security review.

## Browser and mobile gates

- Run the representative route matrix at desktop, `390x844`, and `430x932`.
- Assert one main, one route h1, shared header/footer/rail, no horizontal overflow, auth controls, and 44px mobile targets.
- For a fixed bottom dock, measure the dock against the viewport scrollport and the bottom-most substantive visible content at maximum scroll. Do not compare the dock against `main.getBoundingClientRect()` or the full document rectangle: long content necessarily extends behind a fixed dock and that geometry produces false overlap failures.
- If screenshots or vision say a form/section is missing, inspect the current public DOM, computed display/opacity/visibility, bounding boxes, scroll height, and network/API resources before treating it as a defect. A stale screenshot or a vision misread is not a rollback reason.
- Retain both machine-readable summaries and at least one live browser DOM read-back for the root and auth route.

## Reporting

Report disposition, preview URL, active release, rollback handle, candidate/release hashes, route matrix, API-origin residuals, header residuals, visual/browser result, production effect, and exact owner action. A preview `HTTP 200` or active symlink is not acceptance by itself; it is only one part of the effect verification packet.

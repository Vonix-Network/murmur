# Preview edge verification matrix

Use after the preview runtime is active and the exact vhost is serving the intended candidate.

| Request | Expected evidence |
|---|---|
| `GET /` | 200, candidate title/marker, `X-Robots-Tag: noindex, nofollow`, security headers |
| `GET /login` | expected app status/marker and noindex/security headers |
| `GET /pricing` | expected app status/marker and noindex/security headers |
| `GET /docs` | expected app status/marker and noindex/security headers |
| `GET /healthz` | 200 `preview-ok`, no-store, noindex/security headers |
| `GET /docs/connecting-your-key` | expected disabled-route 404 if that is the accepted contract |
| `GET /.env` and backup-like paths | denied; never served as content |
| `GET /server.js` | denied or otherwise not exposed; a public standalone server file is a containment failure |
| production root | unchanged marker/status and unchanged production service identity |

Run both public HTTPS requests and origin host-header requests. A Cloudflare/catchall 200 is not proof of the intended vhost. If an existing preview hostname serves another product, stop and report the identity mismatch instead of using it.

For API-backed candidates, separately probe same-origin public endpoints and, where relevant, exact preview-origin CORS. Static page HTTP success does not prove hydrated API behavior. Browser desktop/mobile verification remains distinct from curl and header evidence.

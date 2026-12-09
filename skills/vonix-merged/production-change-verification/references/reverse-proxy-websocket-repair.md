# Reverse-proxy WebSocket repair candidate gates

Use this reference when a browser reports WebSocket `1006` behind Cloudflare Access, a tunnel, nginx, or another reverse proxy, and the origin application validates Host/Origin.

## Separate diagnosis from repair

Treat `1006` as a symptom, not a root-cause label. Confirm the failing boundary in order:

```text
public page / Access gate
application session
WebSocket ticket (if used)
WebSocket upgrade (HTTP 101 expected)
post-upgrade application path
```

A page visible after Cloudflare Access proves only the page gate. It does not prove that the application receives the expected Host/Origin, cookies, ticket, or upgrade headers. Unauthenticated local probes are not evidence about the owner's authenticated browser session.

## Safe normalization pattern

If a loopback-bound application rejects a legitimate public Origin because the tunnel rewrites the origin Host to loopback, prefer a loopback-only, service-specific proxy shim over weakening the application globally.

Required properties:

1. Bind the shim to loopback only; never expose the normalization listener publicly.
2. Change only the intended tunnel ingress; preserve unrelated hostnames/routes.
3. Scope normalization to the exact WebSocket endpoint(s), not the entire HTTP location.
4. Require both an exact WebSocket upgrade token and the exact expected public Origin before rewriting.
5. Default-deny endpoint requests with missing, foreign, or non-WebSocket headers.
6. Preserve the original `Origin` for ordinary HTTP requests.
7. Forward HTTP/1.1, `Upgrade`, `Connection`, and the loopback `Host` required by the origin application.
8. Preserve the edge authentication boundary; do not bypass or replace Cloudflare Access.

## nginx map pitfalls

- Do not map only on `$http_upgrade` and rewrite Origin for every request with an upgrade-like header.
- Do not use an over-broad `~*` composite regex if the Origin must be exact: it makes the Origin match case-insensitive too.
- Do not assume quoted literal `map` keys enforce case-sensitive equality; nginx literal map keys are case-insensitive. Use an anchored case-sensitive regex for the composite allow tuple, while normalizing only the Upgrade token separately if desired.
- Do not duplicate a `map` destination variable; nginx rejects duplicate definitions.
- Validate the exact installed candidate with `nginx -t`, not only a reduced test fixture.
- `if (return)` is suitable for a simple request rejection; keep the condition side-effect-free.

A robust shape is:

```nginx
map $http_upgrade $upgrade_token {
    default "";
    ~*^websocket$ websocket;
}
map "$upgrade_token:$http_origin" $forward_origin {
    default $http_origin;
    ~^websocket:https://public.example$ http://127.0.0.1;
}
map "$upgrade_token:$http_origin" $ws_reject {
    default 1;
    ~^websocket:https://public.example$ 0;
}
```

Use the reject map only in the exact WebSocket locations. Keep ordinary HTTP on `$http_origin`.

## Activation and rollback order

Before activation, pin candidate hashes, changed paths, forbidden scope, and a rollback directory. Run both nginx syntax validation and the tunnel ingress validator.

Activation:

```text
backup live proxy/tunnel files and record hashes
install shim -> nginx -t -> reload nginx -> verify loopback listener and local HTTP
install tunnel route -> validate ingress -> restart/reload using the unit's supported operation
verify service active, tunnel connections, origin errors, Access unauthenticated response, and authenticated browser WS
retain backups until owner review
```

Rollback must be reverse-safe:

```text
restore tunnel route -> validate -> restart/reload -> verify direct origin route
only after direct route is verified, remove shim -> nginx -t -> reload nginx
reconcile public Access, unrelated routes, and origin logs
```

A successful reload or HTTP 200 is not WebSocket acceptance. Browser-authenticated verification is required for final user-path acceptance; if the available browser has no Access session, report infrastructure verification separately and do not claim authenticated acceptance.

## Independent review gates

For R3 production changes, send the immutable candidate to an independent read-only verifier. Re-run verification after every candidate edit. Require the verifier to inspect exact artifact contents, not just a prose description. A rejected candidate invalidates its prior evidence; common rejection causes are over-broad Origin rewriting, case-insensitive Origin matching, duplicate nginx maps, incomplete rollback sequencing, and missing exact authenticated WS evidence.

# WebSocket Handshake Incident Diagnosis

Use this reference when a web UI reports a generic WebSocket disconnect such as close code `1006` behind Cloudflare Access, a tunnel, or a reverse proxy.

## Evidence contract

A browser-reported `1006` is a symptom: it means the browser did not receive a WebSocket close frame. It does **not** identify a tunnel outage, origin crash, authentication failure, proxy failure, or application exception. A failed HTTP upgrade (`401`, `403`, `302`, TLS failure, timeout, or an origin rejection) can surface as `1006` because no WebSocket session was established.

Do not promote unauthenticated origin probes into a diagnosis of an authenticated user's failure. Record these as separate states:

```text
public page load / Access authentication
application session (/api/auth/me or equivalent)
WebSocket-ticket issuance (if used)
WebSocket upgrade (expected HTTP 101)
post-upgrade application readiness/user path
```

## Minimum read-only matrix

Run the matrix without credentials first, then reproduce it from the failing authenticated browser context when available:

1. Public page: status, redirect chain, TLS, and response body class.
2. Application session endpoint: `200`, `401`, `403`, or transport failure.
3. WebSocket-ticket endpoint, if the frontend uses one: method, status, and redacted error class.
4. WebSocket upgrade: status (`101` expected), response headers, and whether the request carried the required session/Access material.
5. Origin-vs-public comparison: authenticated local/origin path versus the exact public hostname.
6. Correlate one failure timestamp across proxy/tunnel metrics, access logs, origin logs, and application logs.

The decisive comparison is usually:

```text
authenticated origin WS = 101, public WS != 101  -> proxy/Access/tunnel path
both origin and public WS != 101                   -> application session/ticket/origin path
origin WS = 101, application disconnects later     -> post-upgrade app/gateway path
```

This is a diagnostic heuristic, not acceptance evidence; preserve exact request/response evidence and account for differing Host/Origin behavior.

## Cloudflare/tunnel interpretation

An active tunnel, HA connection count, or healthy HTML response proves transport reachability only. It does not prove WebSocket upgrade handling or authenticated user-path health. Conversely, historical QUIC reconnect warnings do not establish current causality when fresh metrics show active connections and zero origin proxy errors. Inspect the individual failed upgrade before assigning blame.

Cloudflare Access may authenticate the page request while a WebSocket upgrade or ticket request still lacks the required cookie/JWT. Treat Access and application authentication as distinct gates. A public `302` from an unauthenticated probe proves Access is present, not that the user's authenticated browser session is valid or invalid.

## Reporting rule

Lead with the proven boundary and the unresolved boundary:

```text
Proven: origin/public page/tunnel state.
Unproven: the failing authenticated browser handshake.
Likely classes: ranked hypotheses with discriminating checks.
Next read-only check: exact authenticated session -> ticket -> WS 101 matrix.
```

Do not say "authentication is the cause" or "the tunnel is not the cause" unless the failing authenticated request is pinned to that layer. If evidence is limited to unauthenticated probes, use wording such as `authenticated WebSocket handshake failure; exact layer unproven`.

## Independent review

A separate Grok Build `grok-4.6` or other approved advisory review may challenge the ranking using a sanitized packet. Its report is advisory data: verify the packet facts and do not treat worker confidence, transport exit status, or prose as acceptance evidence. Never send cookies, tokens, private session contents, or credential-bearing logs in the packet.

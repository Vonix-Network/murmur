# Proxying an HMAC-signed loopback agent into a web UI

Nyx (and any sibling control plane) answers only on `127.0.0.1` and requires an
HMAC signature per request. A browser cannot call it: the signing key must never
eventually reach JS, and the loopback bind is the security property. So the
webapp becomes **the signing party** — the browser posts plain text to our route,
and the server signs and forwards.

## The signature contract

`METHOD\npath\nsha256(body_hex)\ntimestamp_ms`, HMAC-SHA256, hex digest.

- Timestamp is **milliseconds** and the plane enforces a ±60s replay window, so
  clock skew between the two services is a real failure mode.
- The canonical string is built in **one** place on each side. Re-deriving it at
  the call site is how the two drift and every call 401s.
- `sha256` of the **exact request body bytes** — serialise once, hash that buffer,
  send that buffer. Re-serialising a map for the request can reorder keys and
  invalidate the digest.

## Implementation notes

- HMAC-SHA256 is ~40 lines over the `sha2` crate. Pin it with a known-answer test
  against RFC 4231 (case 2: key `Jefe`, msg `what do ya want for nothing?` →
  `5bdcc146…`). A signature implementation with no KAT is untested crypto.
- Read the key from the environment at call time, never at module load, and never
  log or serialise it. Give errors their own codes (`not_configured`,
  `unavailable`, `upstream_error`, `bad_reply`) that contain no key material, and
  assert that in a test.
- Deliver the key via `EnvironmentFile=-/etc/nyx-control.env` in the systemd unit
  so it never appears in a unit file, argv, shell history, or a deploy script.
  The `-` makes a missing file non-fatal; pair it with the `not_configured` code
  so an unwired host is visibly unwired rather than silently empty.
- **`not_configured` must be a distinct state, not an empty answer.** "The agent
  said nothing" and "the agent is not wired here" are different operator facts
  and only one is a defect.

## Timeouts

A tool-using agent takes 1–60s per turn. Two independent bounds need raising:

1. the HTTP client timeout in the proxy (120s),
2. the reverse-proxy read timeout for that location (130s).

A 75s nginx default cuts a legitimate reply mid-flight and surfaces as a 504 that
looks like an agent failure. Add the longer value in the **shared proxy include**,
not per-`location`: nginx refuses a duplicate `proxy_read_timeout` in the same
block and the whole config fails `nginx -t`.

## Prompt-injection posture

The agent reads the knowledge base, which is trusted, but its *output* is model
text. Render it as DOM nodes (`createTextNode`, element constructors), never
`innerHTML`. A markdown renderer that builds nodes is the only version that is
safe to point at model output.

## Verifying it end to end

```bash
# 1. wired?
curl -s https://<host>/api/nyx/status        # {"configured":true,...}
# 2. does a real turn answer, with tool calls?
curl -s -X POST https://<host>/api/nyx/ask -H 'content-type: application/json' \
     -d '{"message":"Which servers are online?","user_id":"probe"}'
# 3. is it limited? (repeat until refused)
for i in $(seq 1 10); do curl -s -o /dev/null -w '%{http_code} ' -X POST \
  https://<host>/api/nyx/ask -H 'content-type: application/json' -d '{"message":"hi"}'; done
```

Expect `200` for the anonymous allowance then `429` with `retry_after_s`.

**A probe that injects only the session cookie tests a different path than a
real login.** The CSRF cookie is issued by the login response; setting the session
cookie by hand yields `403 csrf_failed`, which reads as a broken endpoint but is
the probe's own gap. Drive the real form (or the real login fetch) when verifying
mutations.

## Keeping the agent's session per visitor

Anonymous visitors must not share one conversation. Generate a stable id in
`localStorage` and send it as `user_id`; key the upstream session on it. Without
this, with a channel-scoped session, one visitor's answer leaks context from
another.

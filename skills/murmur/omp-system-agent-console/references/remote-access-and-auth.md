# Exposing an agent console beyond loopback

Depth for the "Serving beyond loopback" section of SKILL.md. Applies to any local
console that drives an agent with file-write access: the risk is not the port, it
is that whoever reaches the port can act as the owner.

## The gate decides what "authenticated" covers

The instinct is to put a token on everything. That breaks the app and does not
add safety, because the shell carries no secrets.

| Surface | Token | Why |
|---|---|---|
| `/`, `/app.js`, `/styles.css`, icons | no | Browser subresource requests cannot carry a custom header. Gating them yields a blank page. |
| `/api/state`, `/api/history`, `/api/command` | yes | Transcript, session state, and every effect. |
| `/api/health`, `/api/metrics` | no | A supervisor must probe without credentials, and must never be rate-limited into reporting a healthy daemon as down. |
| `/ws` | yes, via query | Upgrade cannot set headers from page JS. |

Anything reachable unauthenticated must be safe to publish: readiness booleans,
pid, uptime, counters. Never put the transcript, the workspace path, or a
credential in a health body.

## Token flow that survives a reload

1. Owner opens `http://<host>:<port>/?token=<value>` once.
2. The client reads the query, writes it to `sessionStorage` (per-tab; gone when
the tab closes), then removes it from the address bar with
   `history.replaceState` so it is not bookmarked, screenshotted, or synced.
3. Every request reads it back from `sessionStorage`: `?token=` on the WebSocket
   upgrade, `x-jarvis-token` (or `Authorization: Bearer`) on fetches.

Compare in constant time over fixed-length digests:

```js
import { createHash, timingSafeEqual } from "node:crypto";
const a = createHash("sha256").update(expected).digest();
const b = createHash("sha256").update(provided ?? "").digest();
return timingSafeEqual(a, b);   // equal lengths, so it cannot throw or leak length
```

Refuse to start rather than warn when binding a non-loopback address without a
token, and require a minimum length so a placeholder cannot silently weaken it.

## Ordering a request handler

The sequence matters more than any single check:

```text
rate limit (health/metrics exempt)
health / metrics            -> answer unauthenticated
static (non-/api/ paths)    -> answer unauthenticated, await the call
/api/*                      -> require token
/api/command                -> allowlist command, allowlist fields, cap body
errors                      -> status + JSON + request id
```

Two details that are easy to get wrong and hard to see:

- `return await serveStatic(...)` inside `try`. Without `await`, a rejected
  promise skips the `catch`, nothing is written, and the client hangs. A hang
  looks like a dead server and is invisible to a test that only checks codes it
  received.
- Traversal: resolve the requested path under the web root and reject anything
  that escapes it. A `..` probe must return 400/403/404 quickly — a hang or a
  200 are both failures.

## systemd user unit essentials

```ini
[Unit]
Description=<name>
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=300      # [Unit], NOT [Service] — misplaced is ignored
StartLimitBurst=5

[Service]
Type=simple
ExecStart=/abs/path/to/node /abs/path/to/cli.mjs --config /abs/path/to/config.json
Restart=on-failure
RestartSec=3
KillMode=mixed                 # signal the whole group so the agent child dies
TimeoutStopSec=20
Environment=PATH=/home/<user>/.local/bin:/usr/local/bin:/usr/bin:/bin

[Install]
WantedBy=default.target
```

`ExecStart` needs an absolute interpreter path: a user unit does not inherit your
shell's PATH, which is the usual cause of a service that starts fine by hand and
fails under systemd. `systemd-analyze --user verify <unit>` names misplaced keys
and bad `Documentation=` syntax (`file:/path`, not `file:///path`).

## Verification commands

```sh
# shell must load without a token; data must not
curl -s -o /dev/null -w '%{http_code}\n' http://HOST:PORT/
curl -s -o /dev/null -w '%{http_code}\n' http://HOST:PORT/api/state
curl -s -o /dev/null -w '%{http_code}\n' -H "x-jarvis-token: $TOKEN" http://HOST:PORT/api/state

# a missing path must answer fast, not hang
curl -s -o /dev/null -w '%{http_code} in %{time_total}s\n' http://HOST:PORT/nope.js

# traversal refused
curl -s -o /dev/null -w '%{http_code}\n' --path-as-is 'http://HOST:PORT/../package.json'

# self-healing: kill the agent child, not the unit
kill -9 "$(pgrep -f 'omp --mode rpc' | head -1)"
curl -s http://HOST:PORT/api/health   # new pid, restarts incremented, unit still active
systemctl --user is-active <unit>
```

## Standing risk note

With the host firewall inactive, anything on the LAN reaches the port; the token
is the only gate. Say so plainly when reporting, and keep the agent's workspace
pointed at a scratch directory until the owner deliberately authorises a real
project — that switch is where the console gains write access to live code and
is an owner decision, not a configuration detail.

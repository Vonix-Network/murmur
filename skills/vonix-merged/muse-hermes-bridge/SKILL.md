---
name: muse-hermes-bridge
description: Use when Meta Muse must talk to Hermes; bridge and gates.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/muse-hermes-bridge sha256:8dfb3b68e1308162; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Meta Muse ⇄ Hermes bridge

Muse has **no public API**. Ask which Muse the owner means before designing
anything — the two answers lead to completely different work:

- *the muse.ai web app / Meta's agent talking to my systems* → **custom
  connector** + a public HTTPS endpoint (the work below)
- *me driving Muse from a terminal* → **Muse Code** (a different product) reads
  `mcp_servers` from `~/.config/muse/settings.json`, `transport: stdio`, no
  network exposure at all

| Client | Route | Public URL |
|---|---|---|
| muse.ai web app (consumer agent on Meta's cloud VM) | custom connector — asked for in chat; Muse writes an MCP client on its VM | **required** |
| Muse Code CLI (`muse`, dev.meta.ai) | `mcp_servers` in `~/.config/muse/settings.json`, `transport: stdio` | none |

Muse's web agent cannot reach localhost, LAN, or private-resolving hostnames: it
connects from Meta's cloud. Custom connectors are unreviewed by Meta and run
without the privilege separation built-in connectors get; credentials go into
Muse's Secure Credentials Store via its secure prompt, never the chat.

See `references/muse-route-comparison.md` for the full route comparison
(including why third-party browser-driving shims and reseller APIs rank last)
and the exact custom-connector setup sequence.

## Pick the Hermes surface by capability ceiling, first

Before building anything, ask what the client must be able to *do* on this
machine. Two surfaces, and the choice is not cosmetic — one structurally cannot
do the other's job:

| Requirement | Surface | Why |
|---|---|---|
| Read conversations, poll events, optionally post messages as Hermes | `hermes mcp-serve` + the HTTP bridge (below) | Purpose-built, small allowlist, fail-closed chat scope |
| **Full agent — shell, files, code execution, delegation** | **`api_server` platform** (first-party, in core) | `mcp-serve` can never expose a shell |

**A shell is not a configuration option on the MCP bridge.** `mcp-serve`'s own
source keeps terminal, file, code-execution and process tools out "whatever the
profile enables," and excludes kanban because `kanban_create` hands work to a
dispatcher that runs a full agent — the shell by another route. `--tools` adds
web, browser, vision, image, skills and TTS only. So when the owner asks for
**full Hermes with no tool restriction, do not extend the bridge or widen its
allowlist** — the ceiling is structural, and reaching for the bridge yields a
candidate that cannot satisfy the stated requirement.

Use `api_server` for that: `references/hermes-api-server-surface.md` carries the
verified config, endpoints, toolset composite, multiplex prefix rules, and the
security gaps the edge must cover. It has **no DNS-rebinding Host allowlist and
no per-IP rate limit**, so it needs the edge *more* than the bridge does — reuse
the nginx candidates in `~/DEV/hermes-mcp-bridge/nginx/` instead of writing new
ones.

**Activation loads from a different file than authentication.** On a
machine-level gateway the listener is enabled from `~/.hermes/.env` and
`gateway.api_server` in `~/.hermes/config.yaml`; a profile's `.env` supplies only
that profile's key. Writing `API_SERVER_ENABLED=true` into a profile `.env` is a
no-op for activation. Verify the **listener**, never the config value:
`ss -tlnp | grep <port>`. An empty result after a restart means the platform did
not load — do not ask the owner to restart again on the same theory; read the
gateway log for the platform's own verdict first.

An **unguessable hostname is discoverability reduction, not authentication.** When
the owner asks for "an API key on a hashlike URL", build it, but say once that the
bearer is the only real gate and the path allowlist at the edge is the control
doing the work — Cloudflare logs request paths, so a random subdomain is not a
secret. Do not let the random name substitute for a second auth layer silently.

Full-agent exposure to a connector Meta does not review is a larger blast radius
than the read-only bridge: treat it as R4, require separate named owner authority
for the credential and for the gateway restart, and prove it on loopback before
any edge exists.

## Hermes side — message/read surface (bridge)

`hermes plugins install mcp-serve` (stdio only, no HTTP), then front it with an
authenticated Streamable-HTTP bridge bound to loopback. Implementation and gates:
`~/DEV/hermes-mcp-bridge` (bridge.py, probe_client.py, service unit, nginx
candidates, README with the verified gate table). The reusable pattern, skeleton,
and gate matrix live in the `hermes-mcp-integration` skill, in its
`stdio-to-streamable-http-fronting` reference — load that before writing a new
bridge rather than re-deriving the ASGI shape.

Non-negotiables:

1. **Bearer auth inside the bridge**, never only at the proxy — a proxy
   misconfiguration must not expose the tool surface.
2. **Explicit tool allowlist.** Read-only set by default; keep
   `messages_send`/`permissions_respond` off unless a write is deliberately
   authorized. Do not try to reach terminal/file through this allowlist — that
   requirement needs `api_server` (see the capability-ceiling section above).
3. **Chat scope fails closed.** No configured chat ids = no conversations visible.
4. **DNS-rebinding Host check** — add the public hostname or every proxied request
   returns 421.
5. Stateless Streamable HTTP has no server→client notifications; clients poll
   `events_poll` with a cursor. Leave `events_wait` out (client timeouts).

## Pitfalls that cost time

- `env -u PYTHONPATH`: Hermes exports its venv on PYTHONPATH and ships a newer
  `mcp` than the bridge pins, and the newer `Server` lacks `list_tools()` /
  `call_tool()`. Verify with `print(mcp.__file__, metadata.version("mcp"))` inside
  the bridge venv before touching handler code. Clear PYTHONPATH in the systemd
  unit too.
- systemd **user** unit needs `PATH` with `~/.local/bin`; `hermes` is a sh wrapper
  and the stdio child silently fails to spawn without it.
- Never `Mount("/mcp", …)` in Starlette: it 307s to `/mcp/`, which Streamable-HTTP
  clients don't follow. Use one raw ASGI callable that rewrites the scope path.
- Add the public hostname to `HERMES_BRIDGE_ALLOWED_HOST` (the transport security
  allowlist) or every proxied request returns 421.
- A quick tunnel (`trycloudflare.com`) proves the path but rotates its hostname;
  the durable route is a named tunnel or a VPS vhost + SSH reverse tunnel.
- Hand the port to systemd as soon as the gate passes. Trial instances killed
during that handover each produce a stale `143`/`SIGTERM` background notification;
verify the real state once (`is-active`, `ss -tlnp | grep <port>`, `MainPID`) and
report nothing if it is unchanged.
- **Confirm what already exists before proposing a build.** A prior session may
have installed and gated the bridge already; check
`systemctl --user list-units --type=service --all | grep -iE 'bridge|mcp'`, the
loopback listeners (`ss -tlnp`), `/healthz`, and re-run `probe_client.py` before
designing anything. The remaining work is then often only the separately
authorized edge, and telling the owner otherwise wastes the exchange.

## Gate

`probe_client.py` is the independent client gate: initialize, tools/list, one
allowed call, one denied tool, one out-of-scope read. Add 401 (no/wrong bearer),
421 (foreign Host), 404 (other path). A loopback pass is transport evidence, not
public-activation evidence — re-run through the real edge after cutover, and treat
public exposure as a separately authorized effect.

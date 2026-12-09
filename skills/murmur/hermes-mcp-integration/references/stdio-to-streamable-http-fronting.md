# Fronting a stdio MCP over authenticated Streamable HTTP

Pattern for making a stdio MCP (for example `hermes -p <profile> mcp-serve`) reachable by a remote client that cannot spawn a subprocess — a vendor agent running in another company's cloud, a desktop client, a web app.

```text
remote client
  -> TLS edge (nginx / named tunnel)      exact path, no buffering, rate limit
  -> bridge :loopback  (auth + allowlist + scope)
  -> one long-lived stdio child ClientSession
  -> the stdio MCP server
```

Bind loopback only. The edge owns TLS and the hostname; the bridge owns authorization and the tool surface.

## Dependency isolation probe

Run this *before* debugging any handler error. It distinguishes "my code is wrong" from "my venv is shadowed".

```python
import importlib.metadata as md, mcp, sys
print(sys.prefix); print(mcp.__file__); print(md.version("mcp"))
```

If the reported version is not the one you pinned, a host application is exporting its own site-packages through `PYTHONPATH`. Invoke with `env -u PYTHONPATH .venv/bin/python …` and set `Environment=PYTHONPATH=` in the systemd unit. Symptom of the shadow is an API-shaped `AttributeError` on a class that imported fine.

## Skeleton

One raw ASGI callable. It gates, then delegates; it never uses a prefix `Mount`, which would answer `POST /mcp` with a `307` to `/mcp/` that Streamable-HTTP clients reject.

```python
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings

state = {}

@asynccontextmanager
async def child():
    params = StdioServerParameters(
        command="host-cli", args=["mcp-serve"],
        env={"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]},  # explicit, never inherited wholesale
    )
    async with stdio_client(params, errlog=errlog) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            state["s"] = s
            yield s
            state.pop("s", None)

server = Server("bridge", lifespan=lambda _s: child())

@server.list_tools()
async def list_tools():            # return only ALLOW-listed tools
    listed = await state["s"].list_tools()
    return [t for t in listed.tools if t.name in ALLOW]

@server.call_tool(validate_input=False)
async def call_tool(name: str, arguments: dict):
    if name not in ALLOW:
        return types.CallToolResult(
            content=[types.TextContent(type="text", text="tool not permitted")], isError=True)
    ...  # scope check, delegate, filter payload, audit
```

Notes that matter:

- `validate_input=False` because the upstream server already validates; forwarding an unlisted tool through schema validation produces a confusing schema error instead of a clean refusal.
- Return a `CallToolResult(isError=True)` rather than raising for policy denials: raising becomes a JSON-RPC error the client may surface as a transport fault.
- Mutate results before returning them, not the upstream calls, when the goal is filtering: filter list payloads field-wise so `count` and any `scoped` marker stay truthful.
- `stateless=True` on the session manager keeps one process serving many short-lived HTTP clients, at the cost of no server→client notifications — the client must poll.
- Long-poll tools belong out of the default allowlist: short client HTTP timeouts turn a legitimate wait into a spurious failure.

## Gate matrix

Run every row; a loopback pass is transport evidence only.

| Probe | Expect |
|---|---|
| health path | 200 |
| `POST /mcp` with no `Authorization` | 401 |
| `POST /mcp` with a wrong bearer | 401 |
| `POST /mcp` with a foreign `Host` | 421 (DNS-rebinding protection) |
| any other path | 404 |
| `initialize` | server presents its own name, not the upstream's |
| `tools/list` | exactly the allowlist length |
| one allowed call | success |
| one unlisted write tool | `isError`, and an audit line |
| a direct read outside the configured scope | `isError` |

Then repeat the authenticated subset through the real edge. Add the public hostname to `TransportSecuritySettings.allowed_hosts` or every proxied request returns `421` — this is the single most common first-cutover failure.

## Serving it durably

Hand the port to a supervisor as soon as the gate passes; do not keep the trial process running alongside it.

- A systemd **user** unit needs `PATH` to include the directory holding the CLI wrapper (a `#!/bin/sh` shim is not found from a minimal PATH), and needs `PYTHONPATH=` cleared.
- Killing trial instances that share the port produces `143`/`SIGTERM` exits and, if they were launched as watched background jobs, one stale notification each. Expect those; they are handover noise, not failures. Confirm the real state once (`systemctl --user is-active`, `ss -tlnp | grep <port>`, `MainPID`) instead of re-verifying per notification.

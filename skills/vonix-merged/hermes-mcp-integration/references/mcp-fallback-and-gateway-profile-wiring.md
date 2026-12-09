# MCP fallback + gateway profile wiring notes

Use this when wiring a custom MCP server into Hermes alongside an older/fallback MCP server, especially under a second `HERMES_HOME` public-bot profile.

## Hermes MCP config details that matter

- `mcp_servers.<name>.tools.include` filters which tools Hermes registers for the agent, but `hermes mcp test <name>` still connects to the MCP server and lists the server's full discovered surface. Validate both:
  - `hermes mcp list` should show `N selected` for the profile.
  - `hermes mcp test <name>` should show connection + raw server tool count.
- Hermes registry tool names are prefixed as `mcp__<server>__<tool>`, e.g. `mcp__mcpanel__get_server_info`. Any trust-gate `pre_tool_call` allowlist must include the prefixed names, not only the raw MCP names. Keeping raw names too is harmless for manual tests.
- For profile-specific verification, run commands with the target `HERMES_HOME`:
  - root/default: `hermes mcp list`, `hermes mcp test <name>`
  - scoped bot: `HERMES_HOME=/opt/<bot>/hermes_home hermes mcp list`

## Env interpolation gotchas

- Use plain `${VAR}` only. No bash defaults and no custom `name=url|${KEY}` mini-format unless the MCP server explicitly documents it.
- For pterodactyl-mux specifically, `PTERODACTYL_MUX_PANELS` is a JSON array string:

```yaml
env:
  PTERODACTYL_MUX_PANELS: '[{"name":"tgh","url":"https://panel.example.com","api_key_env":"PTERODACTYL_CLIENT_API_KEY"}]'
  PTERODACTYL_CLIENT_API_KEY: ${PTERODACTYL_CLIENT_API_KEY}
```

## FastMCP wrapper pitfall: lifespan replacement

If a wrapper imports an upstream FastMCP app and then replaces `upstream.mcp.settings.lifespan`, stdio may still use the old low-level server lifespan because FastMCP copied settings during construction. Patch both:

```python
from mcp.server.fastmcp.server import lifespan_wrapper

upstream.mcp.settings.lifespan = mux_lifespan
upstream.mcp._mcp_server.lifespan = lifespan_wrapper(upstream.mcp, mux_lifespan)
```

Without the low-level assignment, `hermes mcp test` can fail with `Connection closed` while direct imports look fine.

## FastMCP context parameter pitfall

For tools that require request context, annotate the injected context:

```python
from mcp.server.fastmcp import Context

@mcp.tool()
async def mux_info(ctx: Context) -> str:
    ...
```

A bare `ctx` parameter can be treated as a required user argument by Pydantic/FastMCP, causing tool calls to fail with `Field required` for `ctx` even though discovery succeeds.

## Verification checklist for paired primary+fallback MCPs

1. Isolated server self-test or SDK call for the primary MCP.
2. `hermes mcp test primary` in default profile.
3. `hermes mcp test fallback` in default profile.
4. Repeat both with scoped profile `HERMES_HOME=...`.
5. Direct SDK call to one read-only primary tool and one fallback introspection tool.
6. If a public-bot trust gate is active, verify prefixed allowed tools pass and write/destructive tools block.

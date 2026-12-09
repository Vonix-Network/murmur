# When to also load `hermes-mcp-integration`

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Whenever a Vonix task involves wiring an MCP server into Hermes — Pterodactyl, the future Velt Minecraft tools, or anything else — load the `hermes-mcp-integration` skill alongside this one. It carries the audit checklist, the env-interpolation pitfalls (`${VAR:-default}` is NOT supported; unmatched `${VAR}` passes through verbatim as a truthy string and silently enables conditional tool registration), and the worked Pterodactyl walkthrough that documents exactly what landed at `/opt/pterodactyl-mcp/` for thegamehosting.com.

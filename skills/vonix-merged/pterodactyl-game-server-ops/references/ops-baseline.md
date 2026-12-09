# Ops baseline

Verify current signed/runtime MCP tools and role/trust scope before choosing a route. Confirm panel lane, server name, server ID, MC/loader/Java identity, target environment, current state, and fresh player count. Read-only by default.

Before mutation require explicit authority, actual backup/read-back when data may change, a rollback path, and post-state evidence. `running` is not readiness. If a required effector or identity proof is unavailable, return `BLOCKED:effector` or stop on identity ambiguity.

Prefer `server-manager-operations-baseline` and `server-manager-evidence-pack` for the detailed operational/evidence contract; their signed runtime manifest overrides historical maps.

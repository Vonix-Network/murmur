# Model context and idle reset reference

## Validated Nyx field map

Target: `/opt/veltsupport/hermes_home/config.yaml`

- `model.context_length`: explicit model/user context ceiling in integer tokens.
- `gateway.default_reset_policy.mode`: `idle` for inactivity-based expiration.
- `gateway.default_reset_policy.idle_minutes`: timeout in minutes.
- `gateway.reset_by_platform.discord`: platform-specific policy; it outranks the default.
- `gateway.reset_by_type.group`: group-session policy; it is consulted after platform policy and before default.

## Precedence

Hermes resolves reset policy as platform override > session-type override > default. A Discord group therefore uses `reset_by_platform.discord` when present; updating only the default is insufficient when an older override remains.

## Safe mutation pattern

1. Parse the current YAML and identify the existing model, gateway, plugin, and trust-gate structures.
2. Copy the config to a task-specific mode-0600 backup.
3. Change only the requested keys via a temporary file and atomic replacement.
4. Restore service ownership/mode (`veltsupport` and `0600` for Nyx) before restart.
5. Assert exact values from a fresh parse, then restart with `nyxctl restart`.
6. Require `nyxctl verify`, `nyxctl status`, service active/running, MCP HTTP 200, and a fresh PID/start timestamp.

## Distinction

Idle reset creates a new conversation boundary after inactivity. Context compression only summarizes an existing conversation and must not be used as a substitute for the requested session expiry behavior.

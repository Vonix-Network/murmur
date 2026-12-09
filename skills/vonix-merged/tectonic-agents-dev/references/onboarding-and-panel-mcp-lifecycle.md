# Tectonic onboarding, signup gating, and Panel-MCP lifecycle

## Onboarding must have one source of truth

The platform-admin onboarding editor and customer first-run wizard must share the same supported step IDs. Do not let the admin UI advertise steps the customer flow cannot execute. If plan selection, payment, or deployment are not wired to real endpoints/effects, remove those IDs from configurable defaults rather than presenting fake completion.

Use the existing `tenants.onboarding_step` state (or an equivalent tenant-scoped record) to resume after reload/login and to distinguish required, in-progress, skipped, and completed states. Customer-facing onboarding config/progress endpoints must be authenticated and tenant-scoped; admin mutation remains platform-admin-only.

Completion requirements:
- persist organization profile through the real account endpoint;
- keep bot tokens write-only and send them only to the encrypted connection endpoint;
- persist optional server details and agent enabled/trust choices through real APIs;
- surface partial failures honestly—never catch-and-null per-agent saves and then show success;
- when `onboarding_required=false` or the tenant is complete, route to the console without trapping the user;
- use production builds with mocks disabled and rerun Rust + dashboard gates.

## Signup gate keys

The public config may expose only explicitly safe, non-secret values. If the admin UI edits `coming_soon_label` or `coming_soon_date`, those exact keys must also be in the control-plane settings allowlist with focused tests. Keep unknown keys rejected; do not broaden the allowlist generically.

## Panel-MCP lifecycle

`tecton-panel-mcp-stdio` is a FastMCP **stdio child process**, launched by each tenant Hermes runtime from `tenant-runtime/templates/config.yaml` with that tenant's `TECTON_AGENT_TOKEN` and control-plane URL. It is not a conventional long-running systemd daemon: starting the stdio entrypoint without an MCP client on stdin can exit or restart-loop uselessly.

Production artifacts should therefore:
- install/stage the executable at the path referenced by the tenant template;
- let the tenant Hermes runtime own child-process lifecycle;
- avoid a global bearer environment file;
- avoid `systemctl enable --now tecton-panel-mcp` instructions for the stdio entrypoint;
- keep Docker Compose non-daemon posture (`restart: "no"`, stdin attached, non-default sidecar profile) when present;
- verify package entrypoint + tenant config + initialize/list-tools behavior instead of merely checking a unit file exists.

Do not replace this with a shared HTTP daemon without a separately approved architecture change: per-tenant credentials, ownership checks, trust, metering, URL guard, and audit boundaries must remain intact.

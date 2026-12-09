# Active-session MCP tool-scope verification

Use this reference when an MCP server appears healthy in a standalone test but the current Hermes conversation still cannot perform the required operation.

## Four distinct states

Track these separately:

1. **Source/tool catalog** — the server implementation contains the tool.
2. **Standalone registration** — `hermes -p <profile> mcp test <server>` initializes and lists the tool.
3. **Active-session exposure** — the current profile/platform tool surface exposes the canonical namespace and operation.
4. **Target effector readiness** — the exact operation is authorized for the target, with required scope, roots, credentials, and route evidence.

A pass at an earlier state never proves a later state. In particular, a local/config-derived capability report can list upload or power tools while the active session exposes only read-only tools.

## Production artifact rule

For a production Minecraft update, require an exact target read-only call before effect preparation, then verify the specific mutation route:

- Client API upload: exact `PTERODACTYL_ALLOWED_SERVER_IDS` plus `PTERODACTYL_LOCAL_UPLOAD_ROOTS`, followed by a dry-run upload.
- SFTP: exact host/user/key/known-hosts/remote-root fields, strict host-key verification, and target-root read-back. Paramiko installation or a successful `sftp_transfer_status` probe is not write proof.
- Power/backup/write tools: active-session exposure plus target-scoped capability evidence and a fresh no-op/dry-run where supported.

If the current session lacks the required effector, report `BLOCKED:effector`; do not substitute a stale transcript, a source-present tool, a different profile, or a model claim. A separately verified direct route may be used only under its own owner authority and evidence gates.

## Fresh activation closure

After changing profile configuration:

1. preserve a rollback copy and record the sanitized delta;
2. run fresh standalone `initialize`/`list-tools` or `mcp test`;
3. verify active-session exposure in a fresh session or fresh gateway process;
4. call the exact target read-only operation;
5. only then prepare a dry-run mutation.

Do not claim gateway activation from a config read-back. Gateway reload/restart is a separate owner-authorized effect.

## Failure-safe examples

- Default owner-facing profile exposes reads; a Venix profile discovers mutators: **registered elsewhere, not active here**.
- Capabilities report says upload is available but local roots are absent: **scope/config failure**, not upload readiness.
- Upload root is configured for Isle of Berk while the target is Linggango: **candidate mismatch**, fail closed.
- A large-pack SFTP root listing passes but no exact write/read-back has run: **read-only route proven only**.

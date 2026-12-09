# Pterodactyl MCP file/backup transfer tools

Class pattern for extending `/opt/pterodactyl-mcp/pterodactyl_mcp_server.py` when live ops are blocked by missing file effectors.

## Minimum tool set

| Tool | Purpose | Default |
|---|---|---|
| `get_server_file_manifest` | Compact JSON inventory (token-efficient) | read-only |
| `read_server_file` | Bounded stream via signed download URL | read-only, default 64 KiB, max 256 KiB |
| `write_server_file` | Small inline base64 write via signed upload | `dry_run=True` |
| `upload_server_file` / `upload_server_files` | Local file(s) under upload-root allowlist | `dry_run=True` |
| `delete_server_file` | Single file delete (never directory) | `dry_run=True` |
| `create_server_backup` / `list_server_backups` / `restore_server_backup` | Backup lifecycle | create/restore `dry_run=True` |
| `sftp_transfer_status` | Host SFTP readiness without values | status-only until fully gated |

## Fail-closed gates

1. **Server allowlist** — `PTERODACTYL_ALLOWED_SERVER_IDS` (`*` allow-all when unset; empty string deny-all).
2. **Local upload roots** — `PTERODACTYL_LOCAL_UPLOAD_ROOTS` required for any local-path upload; resolve + `relative_to` check.
3. **Path validation** — absolute panel paths only; reject `..`, empty segments, trailing `/` on non-root dirs/files.
4. **Signed URLs** — accept only `https` host URLs; never return signed URLs in tool output; redact bearer/token query fragments from errors.
5. **`${VAR}` placeholders** — treat unexpanded `${...}` env values as unset (Hermes interpolator can pass them through).
6. **Batch uploads** — on first failure return `partial_failure=true` with completed + failed names; do not continue blindly.
7. **Post-upload verify** — re-list remote entry and compare `size`/`bytes` when not dry-run.
8. **Restore body** — Pterodactyl restore expects JSON body; send `{"truncate": false}` unless owner explicitly wants truncate.

## Profile wiring (Kinetic example)

```yaml
pterodactyl2:
  env:
    PTERODACTYL_PANEL_URL: https://kineticpanel.net
    PTERODACTYL_CLIENT_API_KEY: ${PTERODACTYL_KINETIC_API_KEY}
    PTERODACTYL_LOCAL_UPLOAD_ROOTS: /root/staging/<pack>,/tmp
    PTERODACTYL_ALLOWED_SERVER_IDS: <exact-server-uuid>
  tools:
    include:
      - list_servers
      - get_server_info
      - get_server_utilization
      - send_power_action
      - send_console_command
      - list_server_files
      - get_server_file_manifest
      - read_server_file
      - write_server_file
      - delete_server_file
      - upload_server_file
      - upload_server_files
      - create_server_backup
      - restore_server_backup
      - list_server_backups
      - sftp_transfer_status
      - get_server_databases
```

Adding tools in source without updating `tools.include` leaves them invisible to the agent even when `mcp test` can discover them on a raw server.

## SFTP lane

Keep transfer **status-only** until all of these are true:

- `paramiko` installed in the MCP venv
- `PTERODACTYL_SFTP_HOST`, `USER`, `PRIVATE_KEY_FILE`, `KNOWN_HOSTS_FILE`, `REMOTE_ROOT` set
- known-hosts verification enabled (no blind accept-new in production tools)

Signed-URL Client API upload is the default deploy path; SFTP is optional bulk/large-artifact overflow.

## Verification sequence

```bash
/opt/pterodactyl-mcp/.venv/bin/python -m py_compile /opt/pterodactyl-mcp/pterodactyl_mcp_server.py
hermes -p venix mcp test pterodactyl2
# dry-run only:
# upload_server_files(..., dry_run=true)
# create_server_backup(..., dry_run=true)
# sftp_transfer_status()
```

Never treat dry-run JSON as deployment evidence. Real deploy still needs backup create, upload with verify, restart authority, and boot-log gates.

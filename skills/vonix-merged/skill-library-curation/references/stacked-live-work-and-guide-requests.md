# Stacked live work and later guide requests

Use when the owner authorizes a live mutation (config, start, announce) and later in the same thread asks to save a skill, write a guide, or “do that on top.”

## Rule

The later request **stacks**. It does not replace the unfinished authorized live job.

1. Finish the original mutation.
2. Collect boot/read-back proof.
3. Send any requested announcement and verify channel history.
4. Only then write or update the guide.

## Stop / fail closed

- Do not drop a requested Discord announcement because a guide write started.
- Do not treat `{"ok":true}` from Venary send as delivery; read the channel back by exact title.
- Do not wait for a gateway restart or an unregistered MCP write tool when a secret-safe local helper already exists.

## Related

- `pterodactyl-game-server-ops` owns the VG SQLite → panel MySQL procedure (`references/vg-panel-mysql-switch.md`). That skill is user-owned; adopt it before autonomous patches.
- `discord-rich-messaging` owns announcement sequencing.

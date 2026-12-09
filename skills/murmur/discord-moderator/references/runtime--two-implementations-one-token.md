<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Runtime — two implementations, one token

**Read `systemctl cat` before answering which bot is live.** Two implementations
exist and both are on disk:

| | Node (legacy, inside venary) | Rust (current target) |
|---|---|---|
| Code | `/var/www/VenaryService/server/modules/discord/` (19 files, ~11k lines) | `crates/bot/` in the webapp repo |
| Service | `venary.service` (also the site's :3199 MCP backend) | `vonix-bot.service` |
| Data | `venary_prod` `discord_*` tables | `vonix_bot` database (same 41 tables) |
| Gate | `VENARY_DISCORD_MODE=enabled` | its own unit |

One Discord token cannot hold two gateway sessions — the newer connect invalidates
the older. Whichever presents the socket last wins, and the loser looks like a bot
that randomly disconnected.

### Cutting over without stopping the site

`venary.service` is not just the bot — it is the :3199 MCP backend and the backend
for five subdomains, so stopping it to free the token takes those down. Instead:

1. Set `VENARY_DISCORD_MODE=disabled` in `/etc/venary.env` and confirm the read
   site in `server/index.js` actually gates the bot before trusting it — a code
   fact, not a promise.
2. `systemctl restart venary.service` so it releases the socket; poll until :3199
   binds again (~20s).
3. Confirm the Node bot is genuinely gone: count `Discord bot online` lines in the
   journal since the restart and require **0**. A bot that merely stopped logging
   is not a bot that stopped connecting.
4. Start the Rust unit, then prove READY from the journal — not from `is-active`.

Reversible with `VENARY_DISCORD_MODE=enabled` plus a venary restart. Never present
`active` on both units as coexistence.

**A probe must never be able to abort a cutover halfway.** A readiness check
written as a pipe into `xargs` exits non-zero when grep finds nothing, and under
`set -e` that killed a cutover *after* disabling the old bot and *before* starting
the new one — a window with no bot at all. Wrap every probe as `$(… || true)` with
a `${VAR:-0}` default.

### Before instrumenting any event, find which service owns the gateway

Adding a handler for a Discord event is the moment this mistake is made: `events.js`
looks like the obvious home for `guildMemberAdd` wiring because it already has the
listener, so the edit lands in Node while the Rust unit is the one holding the socket.
The change is syntactically valid, imports the helper it needs, passes `node --check`,
and does literally nothing — because that process never sees the event.

- **Resolve ownership first, from live state, not from the file you are reading:**
  `systemctl list-units --all | grep -iE 'bot|venary'` plus `grep -c registerListener`.
  A `vonix-bot.service` in `active (running)` means the Rust unit is the handler and
  `events.js` is dead code — anything added there is inert.
- **The event name existing in a tree is not evidence the tree runs it.** Grep the
  Rust side too (`grep -rn 'MemberAdd\|MemberRemove' crates/bot/src/`): if the event is
  already handled there, the task is to extend that handler, not to add a parallel one.
- **Revert a wrong-service edit fully and say so.** Restore from the timestamped backup
  and prove it with `grep -c '<marker>' <file>` returning 0. Leaving the inert edit in
  place doubles the surface area for the next person.

### `active` is not `working`

Measured: a fresh deploy reported `active` while the process had already panicked
and been restarted by systemd. Three checks, all needed:

- `systemctl show <unit> -p NRestarts --value` — non-zero on a young unit is a
  crash loop, not churn.
- `journalctl -u <unit> | grep -c panic` since start.
- `ps -o etime= -p <MainPID>` — uptime shorter than the elapsed time since deploy
  means it restarted.

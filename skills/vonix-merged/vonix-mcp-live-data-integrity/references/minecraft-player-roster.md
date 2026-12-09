# Minecraft player-roster fidelity reference

## Known symptom

A Venix/Velt response can report a live count above the number of names shown, for example `14 online` with `12 listed`. If the returned list length lands exactly on 12, inspect the MCP adapter for an explicit boundary before investigating the bot, Discord, or the game server.

## Proven source path

- `/var/www/VenaryService/server/modules/velt-mcp/tools/mc-servers.js`
  - `vonix_mc_players(args)` calls `smartPing()`.
  - It reads `ping.players.list` and returns `players.online`, `players.max`, and `players.sample`.
- `/var/www/VenaryService/server/services/minecraft/pinger.js`
  - native SLP and API fallbacks normalize upstream responses into `players.list`.
  - this layer may receive a partial upstream sample; it is not proof that every online player was enumerated.

## Candidate repair shape

Keep the existing transformation:

```js
const sample = (ping.players?.list || [])
  .map(p => (p && p.name) ? String(p.name) : null)
  .filter(Boolean);
```

Do not add an undocumented `.slice()` or silently rewrite `players.online`. If Discord/message-size limits require a bounded presentation, add an explicit pagination or summary contract with a declared completeness field as a separate design.

## Focused harness pattern

Load the actual handler while stubbing only its dependencies. Feed a 14-name `smartPing()` result and assert:

- `players.online` remains 14;
- `players.sample.length` is 14;
- first/last names and order are preserved;
- null or nameless entries remain filtered;
- the handler does not contain the former hard cap.

This is a deterministic candidate gate, not live production proof.

## Activation and verification

Before editing, create a timestamped backup outside the source tree and record candidate/base hashes. After editing:

1. `node --check server/modules/velt-mcp/tools/mc-servers.js`
2. compare the candidate to the backup and confirm one scoped hunk;
3. run the focused harness;
4. check `systemctl is-active venary` and the main PID/start identity if no restart was authorized;
5. only after separate effect authority, restart the service and query the real MCP/admin path.

The live server’s own SLP/API sample may remain partial. The correct post-fix wording is “all names returned by the upstream sample are preserved,” not “the full roster is guaranteed.”

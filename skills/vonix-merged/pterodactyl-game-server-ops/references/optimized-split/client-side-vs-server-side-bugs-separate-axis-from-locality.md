# Client-side vs. server-side bugs (separate axis from locality)

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

Player-reported bugs can be client-side (modpack/client config) or server-side (server mod/config). Determine which before reaching for ops tools:

- **Client-side indicators:** input handling, GUI auto-open on hover, keybinds, render glitches, FPS, client-only mods (Iris/Sodium, Inventory Profiles Next, etc.), config under `<client-pack>/config/` only.
- **Server-side indicators:** lag/TPS, world corruption, entity dupes, server crashes, permission denials, plugin/datapack errors, anything in server `latest.log`.

If client-side, the fix is a documented config toggle or a client-mod removal — your job is to relay it as an announcement (per-server channel + role ping), not to mutate the server. Don't burn an ops window restarting a server for a client-side bug.

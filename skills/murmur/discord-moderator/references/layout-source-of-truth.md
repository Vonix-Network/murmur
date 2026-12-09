<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Layout (source of truth)

| Path | Role |
|---|---|
| `server/services/discord-bot.js` | Gateway client, command registration, module load |
| `server/modules/discord/automod.js` | Pattern automod + **honeypot trap** + `/honeypot` |
| `server/modules/discord/moderation.js` | Case actions including **softban** |
| `server/modules/discord/leveling.js` | XP / voice XP |
| `server/config` (`../config` from services) | `Config.get('discord.botToken')`, `guildId` — **values never printed** |
| `discord_settings` (Postgres) | JSON blobs keyed by feature (`honeypot`, `xp_settings`, …) |

Secrets live in env / `data/config.json`. Never `cat`/`grep -A`/`read_file` raw
config. Structural presence checks only. Full secret policy: `vonix-network`.

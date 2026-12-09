<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Safe Discord API verification (no token leak)

```js
// node, process.chdir('/var/www/VenaryService')
const Config = require('./server/config');
await Config.load?.();
const token = Config.get('discord.botToken');
const guildId = Config.get('discord.guildId');
// ONLY log booleans / public names:
// token_present, channel name/type/guild_id, command name list
// Authorization: 'Bot ' + token stays in-process — never console.log(token)
```

Post-change: `systemctl is-active venary` + `journalctl -u venary` for
`SyntaxError` / restart loops. Confirm guild command list includes expected
names after ready.

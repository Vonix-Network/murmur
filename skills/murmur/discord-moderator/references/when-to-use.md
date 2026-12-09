<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## When to use

Load when work touches Venary Discord modules: automod, honeypot traps, softban,
moderation cases, leveling hooks, tempvoice, tickets as **Venary bot** code,
guild slash-command registration, or `discord_settings` rows for the live bot.
Also load it for **guild activity questions** — "who was in my voice channel",
"who joined while I was away", "can the bot's logs tell me" — because the answer
comes from this bot's logging/leveling/tempvoice state, not from a message log.

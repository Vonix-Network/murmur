<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Step 2 — current occupancy (live, read-only)

Run `scripts/voice_occupancy_probe.py <guild_id>`. It opens a short-lived gateway
connection with `guilds` + `voice_states` intents, waits for `GUILD_CREATE` to settle,
prints occupied channels with member ids/names/bot flags, and closes. No messages, no
voice join, no writes. Use it to answer "is anyone in there right now" and to confirm
a room is still alive before describing it as closed.

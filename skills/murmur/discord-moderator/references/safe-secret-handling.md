<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Safe secret handling

Use `Config.get('discord.botToken')` only in process memory. Do not put the token in argv, temporary JSON, logs, tool output, or the final report. Output only counts, public channel names/IDs when necessary, and status/reason fields.

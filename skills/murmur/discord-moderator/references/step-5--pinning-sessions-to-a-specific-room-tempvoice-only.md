<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Step 5 — pinning sessions to a specific room (TempVoice only)

For a join-to-create room, `discord_tempvoice_channels` holds one row per live room
(`channel_id`, `guild_id`, `owner_user_id`, `name`, `created_at`, `panel_message_id`),
and `data/logs/combined-<date>.log` has `tempvoice_created`,
`tempvoice_room_interface_sent`, and `tempvoice_reconcile_done` with timestamps and
ids. `discord_tempvoice_acl` / `discord_tempvoice_operators` are empty for a room
whose owner never invited or promoted anyone — treat that as "private room, no
co-owners", not as missing instrumentation.

The room's own text channel contains only the control panel embed from the bot; it is
**not** a transcript of who spoke in voice. Never imply voice content was recorded.

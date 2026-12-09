<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## TempVoice category and join-to-create setup

For an owner request to create a TempVoice category/voice channel, configure the feature rather than creating inert Discord objects:

1. Resolve the exact configured guild through the live Venary bot. Read the live TempVoice settings row (`discord_settings.key='tempvoice'`) and guild channel inventory; check category/voice-name collisions and verify the bot has `ManageChannels` and `MoveMembers` before creating anything.
2. If existing creator IDs do not resolve inside the configured guild, treat them as stale references. Preserve the complete existing settings object, but replace the stale creator list with the new creator channel; do not carry cross-guild IDs forward.
3. Save a mode-0600 rollback copy of the complete settings row before the external write. Create the category, then create its creator voice channel under that category (for a generic request, `🔊 Temp Voice` and `➕ Join to Create` are clear defaults). Atomically update only `category_id` and `creator_channel_ids`, using the read preimage as a compare-and-swap condition; preserve name template, limit, bitrate, interface, and other unrelated settings.
4. Read the Discord channels back by exact ID and confirm type and parent relationship; independently read the settings row back and confirm exact IDs and preserved fields. After service activation, require fresh startup evidence for TempVoice registration/reconciliation. Report channel IDs, settings result, activation identity, and whether any disposable-user room test was actually performed.
5. Do not move a real member into the creator channel merely to test configuration. A test that creates a personal room requires a disposable member or separately authorized test identity and a cleanup/read-back plan.

A fresh standalone Node probe that initializes Venary's production logger can fail before the requested operation if today's `data/logs/{error,security}-YYYY-MM-DD.log` files are root-owned. Check ownership/mode before running under the service account; preserve only confirmed empty stale files in a restricted backup, correct ownership to the service account, then retry. Do not read log contents or broaden file permissions.

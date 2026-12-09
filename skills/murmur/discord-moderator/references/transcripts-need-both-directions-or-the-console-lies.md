<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Transcripts need both directions, or the console lies

A ticket console that only shows what the *old* system captured looks alive while
being stale: the member sees their message in Discord, staff see nothing, and the
thread silently stops at the cutover.

- **Write inbound Discord messages into the same message table the console reads.**
  Resolve the ticket by `channel_id` — not by the channel NAME, which breaks on
  rename and misfiles staff-created channels.
- **Label the direction** (`source: 'discord'` vs `'staff'`) so the console can
  distinguish the member from staff without guessing from the author string.
- **Idempotent on the Discord message id** (`ON CONFLICT (discord_message_id) DO
  NOTHING`) so a reconnect replay or a backfill cannot duplicate a conversation.
- Record the attachment COUNT rather than URLs — the files stay on Discord, and the
  console only needs to say that some existed.
- This is a separate acceptance gate from reply delivery: verify both by posting a
  reply (console→Discord) and by having a real member message arrive
  (Discord→console). Self-posting as the bot will be filtered as a bot message and
  proves neither.

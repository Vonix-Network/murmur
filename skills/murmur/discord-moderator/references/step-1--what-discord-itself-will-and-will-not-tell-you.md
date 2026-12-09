<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Step 1 — what Discord itself will and will not tell you

Audit log action types that touch voice:

| Type | Name | What it means |
|---|---|---|
| 26 | `MEMBER_MOVE` | a moderator/bot moved one member (`options.member_id`, `options.channel_id`) |
| 27 | `MEMBER_DISCONNECT` | a moderator/bot disconnected one member |
| 72 | `MEMBER_VOICE_MOVE` | mass move |
| 73 | `MEMBER_VOICE_DISCONNECT` | mass disconnect |

A member joining or leaving a channel **on their own produces no entry**. Do not
present audit-log silence as evidence of absence. What it *is* good for: proving a
bot moved someone (for example a TempVoice `createTempChannel` →
`member.voice.setChannel`), which fixes the start time of that member's session and
identifies the room owner.

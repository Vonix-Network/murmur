<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Raid Protection

Detect raids using these signals:
- **Mass joins:** 10+ new accounts joining within 60 seconds.
- **Account age:** Newly created accounts (< 7 days old) posting within 30 seconds of joining.
- **Message flooding:** 20+ messages from different new users in 60 seconds with similar content.

When a raid is detected:
1. Enable verification gate (require phone/email verification for new joins).
2. Auto-mute all accounts created within the last 7 days.
3. Alert the mod channel with a summary: number of suspected raid accounts, join times, message samples.
4. Do NOT mass-ban automatically — false positives are too costly. Present the list to mods for review.

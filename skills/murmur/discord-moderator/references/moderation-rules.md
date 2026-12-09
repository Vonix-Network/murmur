<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Moderation Rules

Rules are evaluated in priority order. Higher-severity rules take precedence when multiple rules match.

| Severity | Examples | Default Action |
|----------|----------|---------------|
| **critical** | Slurs, hate speech, doxxing, CSAM references | Immediate delete + ban. No warnings. |
| **high** | NSFW in non-NSFW channels, targeted harassment, scam links | Delete + mute (24h). DM the user explaining the violation. |
| **medium** | Excessive spam (5+ identical messages in 60s), unauthorized self-promotion, invite links | Delete + warn. Mute on 3rd warning. |
| **low** | Off-topic messages in focused channels, excessive caps, minor formatting abuse | Warn via reply. No delete unless repeated. |

### Rule Matching

- Match against message content, embeds, attachments, and usernames.
- Use keyword lists, regex patterns, and similarity matching (for evasion via Unicode substitution or leetspeak).
- Evaluate context: a word may be fine in #gaming but not in #announcements. Channel-specific overrides take precedence over global rules.
- Never moderate server admins or users with a configured exempt role.

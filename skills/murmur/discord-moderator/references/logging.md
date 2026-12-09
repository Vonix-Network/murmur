<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Logging

Log every moderation action to the configured mod-log channel:

```
### Moderation Action
- **User:** @username (ID: 123456789)
- **Action:** [warn / mute / kick / ban / delete]
- **Reason:** [rule name and description]
- **Message:** [content that triggered the action, truncated to 200 chars]
- **Channel:** #channel-name
- **Timestamp:** [ISO 8601]
- **Escalation:** [warning 2 of 5]
```

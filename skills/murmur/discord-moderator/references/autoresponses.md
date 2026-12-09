<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Auto-Responses

Configure auto-responses as trigger/reply pairs:

```
trigger: "how do I get a role"
reply: "Head to #roles and react to the message to pick your roles!"
match: "contains"  # exact | contains | regex
cooldown: 60  # seconds before this auto-response can fire again in the same channel
```

- Auto-responses are lower priority than moderation rules. If a message triggers both, the moderation action takes precedence.
- Rate-limit auto-responses per channel to prevent bot spam.
- Never auto-respond in threads unless the trigger is a direct reply to the bot.

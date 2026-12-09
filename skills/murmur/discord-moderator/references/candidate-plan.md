<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Candidate plan

Use the live `discord_tickets` table as the authoritative ticket identity source. Store only metadata needed for the effect: ticket number, channel ID, current name, desired name, HTTP status, and a reason code. Keep the plan mode 0600 when it contains usernames or channel metadata.

```text
DB rows -> Discord GET /channels/:id -> eligibility checks -> collision check -> pinned plan
```

Eligibility is deliberately narrow:

- `guild_id` equals `Config.get('discord.guildId')`;
- channel `type === 0`;
- current name starts with the legacy `ticket-` prefix;
- current name equals the pinned plan value;
- desired names are unique.

Use one deterministic safe-name function for ticket creation, synchronization, and the rename plan. Preserve the ticket number. The username component should be bounded and Discord-safe; the plan must not silently truncate the number or produce an empty name.

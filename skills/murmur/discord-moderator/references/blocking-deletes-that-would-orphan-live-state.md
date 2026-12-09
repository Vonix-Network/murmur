<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Blocking deletes that would orphan live state

Before deleting a config record, count the live objects referencing it and refuse
with the count:

```sql
SELECT COUNT(*) FROM discord_tickets WHERE panel_id = $1 AND status <> 'closed';
SELECT COUNT(*) FROM discord_application_answers WHERE question_id = $1;
```

Deleting a panel with open tickets orphans their routing; deleting an answered
question erases submitted evidence. Return the count so the operator knows what to
clear first, not a bare refusal.

For parent/child config (role menu -> options), delete children first in the same
handler — an FK will otherwise block the parent or orphan the children depending on
its ON DELETE, and neither is the intent.

<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Contract

Treat synchronization as four separate contracts:

1. **Gateway capture** — `messageCreate` is registered on the live Discord client after the bot is ready and receives eligible messages.
2. **Historical/recovery reconciliation** — messages that existed before startup, or whose gateway event was missed, are imported without requiring an operator to press a manual Sync button.
3. **Persistence integrity** — inserts are idempotent by Discord message ID and lifecycle-bound to the ticket's current status, channel, and lifecycle version.
4. **Dashboard freshness** — the detail endpoint performs a bounded recent reconciliation and the selected-ticket query refreshes automatically; database insertion alone is not UI proof.

A listener registration, a successful manual Sync endpoint, a row count, or a service `active` state proves only one narrow property. Do not call auto-sync complete until all four contracts have evidence.

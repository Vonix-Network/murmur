<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Backend shape

1. Add a migration for `discord_ticket_webhooks` keyed by `ticket_id`, with unique `channel_id`/`webhook_id` and an encrypted token column.
2. Add a durable per-ticket operation lease table. Use separate operation values for `delivery` and `webhook`; acquire with an atomic `INSERT ... ON CONFLICT ... WHERE lease_until < now RETURNING`, release only with the owner token, and give leases a bounded expiry.
3. Put the entire webhook inspect → create/reuse → encrypted upsert path under the webhook lease. The upsert itself must be fenced by `owner_token` and an unexpired lease in both the insert and conflict-update paths. A stale owner must not overwrite a recovered winner.
4. After a winner is stored, remove only surplus same-name webhooks owned by the configured bot. If a stale owner created a webhook but lost its lease, check for the stored winner and active successor lease before deleting; defer cleanup while another owner is active.
5. Put the complete outbound delivery lifecycle under the delivery lease. In the reservation transaction, lock the ticket row on PostgreSQL, convert expired `pending` rows to `unknown`, reject fresh pending rows, and reject any existing unknown admin row.
6. Persist `unknown` for ambiguous network outcomes. Do not mark an ambiguous send `failed`, and do not allow another server request to send until reconciliation proves the outcome.
7. Reconcile unknown rows against owned-webhook messages using webhook ID, exact content, author name when present, and a bounded timestamp window. Resolve from both `messageCreate` and historical/recent Sync. Update the original row with the Discord message ID; do not insert a second copy.
8. Emit persisted row transitions to an authorized admin Socket.IO room only. Join the room only after checking the existing `discord.read` permission. The dashboard should invalidate the selected ticket and list on the event, while retaining polling/reconciliation as a recovery path.

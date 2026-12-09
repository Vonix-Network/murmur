<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Ticket webhook identity and live admin delivery

For Venary ticket conversations, treat gateway capture, historical reconciliation, admin delivery identity, webhook credential storage, realtime dashboard freshness, and production deployment as separate contracts. A `messageCreate` listener, an active service, or a successful HTTP response is not proof that an admin reply was delivered with the correct identity.

- Provision or reuse one bot-owned webhook per numbered ticket channel under a database-backed per-ticket `webhook` lease. Store only an AES-256-GCM encrypted token; never expose the token through API, Socket.IO, diagnostics, or raw Discord library errors.
- Use the authenticated admin's sanitized display name and profile avatar for `WebhookClient.send`; resolve a trusted HTTPS avatar URL and fall back to the Vonix logo. The admin path must fail closed when webhook creation/execution is unavailable rather than sending as the default bot.
- Fence the webhook insert/update itself with the current unexpired lease owner. Process-local maps are only an optimization: they do not protect a second process or a restart. After storing the winner, clean up only surplus same-name webhooks owned by this bot; stale-owner cleanup must preserve a stored winner or active successor lease.
- Put the complete outbound lifecycle under a durable `delivery` lease. Convert expired pending reservations to an explicit `unknown` state, block new server-side sends while an unknown admin delivery exists, and never turn an ambiguous network result into an ordinary retryable failure.
- Reconcile unknown rows from both live `messageCreate` and Sync/backfill by owned webhook ID, exact content, author when present, and a bounded timestamp window. Update the original ledger row with the Discord message ID instead of inserting a duplicate.
- Fan out persisted ticket-row transitions only to an authorized `discord.read` Socket.IO room. Let the dashboard invalidate the relevant ticket/list immediately while retaining bounded polling/reconciliation for recovery.

Use `references/ticket-webhook-identity-and-live-reconciliation.md` for the schema, lease, fencing, correlation, test, and verification recipe. Keep exact candidate review separate from migration/service restart authority: a dirty working tree must be enumerated and backed up, and owner approval is required for the exact pinned production delta.

For owner-authorized deployment followed by a complete Discord/Venary feature inventory and exact SOL gap advisory, use `references/ticket-webhook-deployment-and-sol-advisory.md`. It covers isolated static builds, database/static rollback proof, REST-only Discord permission/webhook verification, no-synthetic-message boundaries, and the implemented/partial/missing/runtime-unverified review matrix.

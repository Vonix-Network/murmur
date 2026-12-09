<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Safe implementation pattern

- On bot readiness, run a full backfill for active/non-closed tickets. Record per-ticket scanned and inserted counts and surface ticket-level failures.
- Keep a bounded recent reconciliation loop for active tickets. Fetch the latest message window rather than using only a `last stored ID` cursor: a cursor can permanently skip an older event if a newer event was stored first. Use `ON CONFLICT`/equivalent idempotency to make overlap safe.
- If a startup pass partially fails, keep bootstrap incomplete and retry failed tickets. Do not report success because the outer loop returned or because most tickets passed.
- Coalesce concurrent recent-sync requests per ticket and cache briefly so dashboard polling cannot multiply Discord API traffic linearly with viewer count.
- Pass `expectedStatus`, `expectedChannelId`, and `expectedLifecycleVersion` into the persistence boundary. A message read before close/reopen must not be inserted after the ticket lifecycle has changed.
- Exclude only the configured bot's own outbound messages and the stored opening-message ID. Do not discard every `author.bot` message: third-party bot/webhook messages can be part of the ticket conversation.
- Preserve attachment-only messages and give embed/sticker/system-only messages a bounded visible metadata marker instead of silently dropping them.
- Keep the original opening request as a separate ticket snapshot; do not use the opening snapshot as proof that conversation synchronization works.

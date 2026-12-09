<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Common false-completion cases

- `messageCreate` exists, but only future messages are captured; pre-existing channel history remains manual-only.
- The database receives the event, but React Query never refetches, so the operator sees stale conversation data.
- A full-history sync skips all bot authors and silently loses third-party bot/webhook messages.
- A `last stored ID` cursor misses a hole after out-of-order event handling.
- Per-ticket errors are caught and logged while the top-level bootstrap still reports success.
- A service restart is healthy, but the active process loaded a different source/artifact than the reviewed candidate.
- A public test post is sent into a real ticket without explicit disposable-channel authority.

<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## A ported module that nothing calls is not ported

Compiling, unit-tested module code is not a delivered feature. This port shipped
`tempvoice`, `honeypot`, and voice XP as files that built and passed their own
tests while **nothing in dispatch invoked them** — so the owner's honeypot channel
was configured and inert, rooms were created but never deleted, and voice minutes
awarded nothing. Every one of those read as "the bot does not do X" rather than as
a missing wire.

- **Grep the dispatch path for each module's entry point** before calling a
  feature ported: if `handle_message` / `handle_voice` / the interaction router
  never names it, the code is dead regardless of its test count.
- **A feature gated on a settings row also needs the row READ.** The settings can
exist in production (`honeypot.channel_ids`, `xp_settings.voice_enabled`) with no
consumer, and the owner sees a configured-but-silent feature.
- **Accrual features need a ticker, not an event.** Voice XP cannot be earned on
  `VOICE_STATE_UPDATE` alone — a member sitting in a channel emits no events, so
  credit whole elapsed minutes on a ~60s ticker, advancing a stored join time by
  the credited amount so partial minutes are neither lost nor double-counted.
- Before reporting a port complete, enumerate the incumbent's admin routes
  (`grep -oE '/discord[a-z/-]*'` over its bundle) and name which ones the new
  surface covers. Silence about the uncovered ones is how a console ships with a
  quarter of the old feature set.
- **An existing handler with no route is the same defect at the HTTP layer.** The
  messenger store implemented `open_thread`, an axum handler for it existed, and
  nothing registered a path — so the feature could list and reply to conversations
  but never start one. Audit the router against the handler list, not the reverse:
  enumerate `async fn` names in the crate and confirm each appears inside a
  `.route(...)` before calling the surface complete.
- **Register one path once, with both methods on it.** Three separate
  `.route("/api/messenger/threads", …)` calls had accumulated from repeated
  patches; duplicates are rejected or shadowed, and the symptom looks like one
  method randomly missing. Grep the path literal and require exactly one match.

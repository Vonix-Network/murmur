<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Never discard a write result — `let _ =` is how a feature silently does nothing

This port produced three bugs with the identical shape: a write was attempted, failed,
and the error was dropped, so the surrounding logic "succeeded" while having persisted
nothing. The owner then reports a Discord-vs-dashboard disagreement that looks like a
rendering problem.

- **Staff reply appeared in Discord, vanished from the console.** The insert bound
  `ticket_id = 0` against a FK to `discord_tickets.id`, wrapped in `let _ =`. Resolve
  the real id from the row you already fetched, and log the failure.
- **TempVoice rooms were never tracked**, because the tracking insert used invented
  column names inside `let _ =`. Untracked rooms are also why deletion never fired:
  the cleaner had nothing to find.
- **The transcript never recorded inbound messages** because there was no write at
  all (see below).

Rules:

- **A best-effort write still logs at error level.** Reserve silent tolerance for
  genuinely cosmetic side effects (a typing indicator, a log embed). Anything a user
  or operator will later look for must surface its failure.
- **Audit every `let _ =` and `.ok()` on a write** before calling a feature done;
  `grep -n 'let _ = ' crates/bot/src/**` is a two-second check that this class needs.
- **`unwrap_or_default()` on a query is `let _ =` wearing a different hat.** It turns
  a failed query into an empty result, which is indistinguishable from "there is no
  data" — exactly how one broken presence query reported zero players while the
  table was full. Match the `Result` and log the error; reserve the default for a
  genuinely optional lookup.
- **Prefer FK-derived ids over constants.** A literal `0`, `''`, or `-1` in an
  INSERT for a referenced column is almost always a decode of "I did not resolve
  this", and the FK will reject it at runtime with a message that does not name
  your bug.

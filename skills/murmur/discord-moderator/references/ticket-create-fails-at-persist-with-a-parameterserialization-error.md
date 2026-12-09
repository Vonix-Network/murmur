<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Ticket create fails at persist with a parameter-serialization error

`error serializing parameter N` on the ticket INSERT is a **type mismatch on a
bound parameter**, not a payload problem: `discord_tickets.button_idx` is `INT4`
and binding an `i64` refuses. The channel was already created by then, so the
failure path deletes it — the symptom the owner reports is a ticket that
"started then disappeared" with no row to show for it.

- Bind every integer parameter at its column's real width (`as i32` for
  `integer`, `i64` for `bigint`), the same rule as reads.
- Keep the channel-after-row ordering described above, and surface the insert
  error verbatim; a create that fails after the channel exists must be
  distinguishable from one that never started.

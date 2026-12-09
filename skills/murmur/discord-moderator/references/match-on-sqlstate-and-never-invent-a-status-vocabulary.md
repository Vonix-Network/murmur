<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Match on SQLSTATE, and never invent a status vocabulary

- **Duplicate detection must compare `SqlState::UNIQUE_VIOLATION` (23505), not the
  error string.** The driver reports a bare "db error" with the code attached, so
  substring matching missed every duplicate and returned 500 for what should be 409.
- **A status column has a live vocabulary — read it before writing one.** An invented
  `accepted`/`rejected` pair sat beside the bot's real
  `approved`/`denied`/`waitlisted`/`withdrawn` with its own transition map. Writing an
  out-of-vocabulary value leaves a row no query or view understands, and nothing
  errors at write time. `SELECT DISTINCT status FROM <t>` first, and mirror the
  incumbent's allowed transitions so the console cannot move a decided row back to
  open.

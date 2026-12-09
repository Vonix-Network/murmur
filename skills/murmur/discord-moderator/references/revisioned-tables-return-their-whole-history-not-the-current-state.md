<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Revisioned tables return their whole history, not the current state

`discord_application_questions` is versioned: every publish writes a new
`revision_id` and prior rows are kept. An unfiltered `SELECT` returned **109
questions for a 9-question form** — thirteen revisions flattened together, every
historical wording of the same question appearing as a duplicate, newest mixed with
oldest because only `sort_order` was ordered on.

- **Join to the owner's active pointer:**
  `WHERE q.revision_id IS NULL OR q.revision_id = a.active_revision_id`. `NULL` is
  legitimate on legacy rows; exclude only superseded revisions.
- **A write must attach to the active revision too.** An insert that omits
  `revision_id` lands outside the served set — the editor saves a question, the count
  rises, and the form members see never changes.
- **Tell the operator which revision they are editing.** The revision id in the panel
  header is what distinguishes "my edit did nothing" from "I edited a superseded
  draft".
- **Any table with a `revision_id` column is this shape.** Check
  `information_schema` for `%revision%` before writing a list query against a config
  table that has one.

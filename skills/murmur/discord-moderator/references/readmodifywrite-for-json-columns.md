<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Read-modify-write for JSON columns

`discord_ticket_panels.buttons` and the application `form` blobs are TEXT holding
JSON. The editor shows a subset of the keys; a full-replace update blanks every key
it did not send, and the column is nullable so nothing errors.

- Send only the changed field and let SQL do the merge:
  `SET name = COALESCE($2, name), buttons = COALESCE($11, buttons), …`.
- Treat an absent JSON field as "leave alone" and a present, wrong-typed one as a
  400 — `Some(v) if v.is_array() => Some(v.to_string()), Some(_) => return 400`.
  Writing a non-array into a column the bot parses as an array bricks the feature.
- Surface a stored value that will not parse as a distinct flag
  (`buttons_malformed`) rather than rendering an empty list. "Malformed" and
  "empty" look identical to an operator and have completely different fixes.
- Same rule for `discord_settings`: allowlist the writable keys server-side, reject
  anything else, and preserve keys the editor does not understand.

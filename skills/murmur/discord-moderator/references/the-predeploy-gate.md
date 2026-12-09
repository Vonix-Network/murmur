<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## The pre-deploy gate

`scripts/check-bot-types.py` (in this skill) holds a table of
`(table, column, rust_target)` and fails when a declared read does not match the
column's real type. Run it against the live database before deploying.

Extend the table whenever a new query is added — the check is only as good as its
list, and the point is to make the fifth occurrence impossible rather than to
have caught the first four.

Two verdict tables exist deliberately: `STRICT` (what actually decodes) and a
looser `COMPAT`. Report from `STRICT`. A `bigint` column CAN be narrowed to `i32`
in some paths, but an `integer` column can never be widened to `i64` — the
asymmetry is the whole bug.

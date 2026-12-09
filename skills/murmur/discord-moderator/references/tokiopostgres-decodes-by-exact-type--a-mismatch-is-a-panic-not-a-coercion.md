<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Tokio-postgres decodes by EXACT type — a mismatch is a panic, not a coercion

This single class cost four production crashes in one port. Reading an `INT4`
column as `i64`, or an `INTEGER` 0/1 column as `bool`, panics with
`error retrieving column N: error deserializing column N` — and inside a handler
that kills the whole process, so the surface looks intermittently dead rather than
broken.

For `error serializing parameter N`, inspect the actual SQL placeholder and schema:
tokio-postgres reports the bound-parameter index zero-based in this failure class, so
`N` maps to SQL `$N+1`. Do not guess from the Rust variable name or "repair" the
number by changing unrelated bindings; read `information_schema.columns`, align the
Rust value to the column's exact SQL width, and run the real INSERT path's tests.
PostgreSQL does not silently coerce every Rust `ToSql` type to the target integer
width.

The live Venary schema is not what the column names suggest. Verified shapes:

| Column | SQL type | Must read as |
|---|---|---|
| `discord_levels.xp` | bigint | `i64` |
| `discord_levels.level` | integer | `i32`, then widen |
| `discord_starboard_config.enabled` | integer | `i32 != 0` |
| `discord_custom_commands.is_embed` | integer | `i32 != 0` |
| `discord_event_messages.enabled` / `dm_user` | integer | `i32 != 0` |
| `discord_scheduled_messages.is_embed` | integer | `i32 != 0` |
| `discord_cases.case_no` | bigint | `i64` |
| `discord_cases.revoked` | integer | `i32` |
| `discord_level_channel_overrides.multiplier` | **real** | `f32`, then widen to f64 |
| `COUNT(*)` | bigint | `i64` |
| `SUM(int4_col)` | **numeric** | cast `::bigint` in SQL |
| `timestamptz` | binary | select `to_char(…,…)::text` |

Rules that follow:

- **Almost nothing in this schema is `boolean`.** Treat every `*_enabled`,
  `*_allowed`, `is_*`, `dm_user` column as `integer` until `information_schema`
  says otherwise.
- **`real` is `f32`, and the width matters.** `multiplier` read as `f64` panics
  the same way `int4`-as-`i64` does. Cast after decode (`v as f64`), never before.
- **`SUM()` over an integer column returns `numeric`**, which no integer type can
  decode. Cast in the SQL, not in Rust.
- **`timestamptz` has no native decode without a cargo feature.** Select it as
  text. A hand-rolled `FromSql` for it panics on the binary wire format.
- Run `scripts/check-bot-types.py` before every deploy — it compares each declared
  read against the column's real type and fails on a mismatch, turning this class
  from a crash into a gate.

### Column NAMES are just as invented-prone as types

A wrong column name fails at **runtime**, not compile time, and the caller usually
translates it into a misleading domain error. Measured in this port: a panel query
selected `color` (the real column is `button_color`), the driver returned
`column "color" does not exist`, and the handler reported it to the user as
**`panel_not_found`** — sending everyone to look for a missing row that was never
missing. Same session: `discord_tickets` has `opened_at` (not `created_at`) and
`closed_reason` (not `close_reason`); `discord_tempvoice_channels` has
`guild_id` + `owner_user_id` (not `owner_id` / `creator_channel_id`).

- **Never write a column name from the field name you want.** Dump the real shape
  first: `SELECT column_name || ':' || data_type FROM information_schema.columns
  WHERE table_name='<t>' ORDER BY ordinal_position`.
- **Do not let a driver error become a domain error.** `column X does not exist`
  is a schema defect; rendering it as `not_found` / `panel_not_found` / `missing`
  hides the cause and costs a whole debug cycle aimed at the wrong layer. Map
  `Db(err)` to a distinct code from `Ok(None)`.
- The same rule applies to `INSERT`/`UPDATE` column lists: a bogus name there
  fails silently into a generic `db error`, and the surrounding logic then
  "succeeds" while having written nothing — a tracked room that was never tracked.
- Run `scripts/check-bot-schema.py` alongside the type checker; it parses the SQL
  literals in the crate and fails on any column the live schema does not have.

Detail and the dispatch-panic wrapper: `references/rust-port-type-fidelity.md`.

### Isolate handler panics from the gateway

Every crash above was a panic inside a handler taking down the socket. Run dispatch
under `catch_unwind` over the future (`AssertUnwindSafe`) and log the event class,
so one malformed event costs one event and the bot stays up. Log each interaction
*before* handling — otherwise an unhandled click shows only "This interaction
failed" in Discord with no trace on our side to say whether it arrived.

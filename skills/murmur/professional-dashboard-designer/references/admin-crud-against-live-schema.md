# Admin CRUD over an existing live database schema

Use when the console must manage records that an existing production service already owns
— bot configuration, ticket panels, application forms, moderation cases, scheduled jobs —
and the database is the contract you do not get to redesign.

## Read the schema before writing a single query

Every expensive bug in this class came from querying the schema as imagined rather than the
schema as it exists. Dump the whole thing once, with types and nullability:

```bash
psql -At -F '|' -c "SELECT table_name||':'||string_agg(
  column_name||' '||data_type||CASE WHEN is_nullable='YES' THEN '?' ELSE '' END,
  ', ' ORDER BY ordinal_position)
FROM information_schema.columns WHERE table_schema='public'
  AND table_name IN ('t1','t2','t3') GROUP BY table_name ORDER BY table_name"
```

Then check constraints and unique keys on the tables you will write:

```bash
psql -At -c "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint
  WHERE conrelid='my_table'::regclass"
```

A foreign key you did not know about turns an insert into a silent no-op the moment the
error is swallowed.

## The five type traps that cause almost every defect

| Column type | Read as | What happens if you get it wrong |
|---|---|---|
| `integer` used as a boolean | `i32`, compare to 0 | `bool` deserialization **panics** |
| `real` (float4) | `f32`, widen if needed | reading as `f64` **panics** |
| `integer` / `int4` | `i32` | reading as `i64` **panics** |
| `bigint` | `i64` | — |
| nullable | `Option<T>` | non-optional read panics on a null row |

These are panics, not errors, inside tokio-postgres — and a panic inside a request handler
or an XP-award path means the operation silently does nothing while returning success. When
a feature "reports success but changes nothing", suspect a type mismatch before anything
else.

## Never swallow a write error

`let _ = conn.execute(...)` around an insert is how a feature ships broken for a week:
the row never appears and there is no log line. Handle it:

```rust
if let Err(e) = c.execute("INSERT …", &[…]).await {
    eprintln!("[feature] write failed: {e}");
    return msg_err(StatusCode::INTERNAL_SERVER_ERROR, "write_failed").into_response();
}
```

Same for query errors: `unwrap_or_default()` on a `query()` is indistinguishable from "no
rows exist". If a chart or list goes mysteriously empty, the first move is to log the error
instead of defaulting it.

## Distinguish SQLSTATE, not message text

Duplicate-name detection by string matching (`msg.contains("duplicate")`) silently fails —
the driver reports a bare `db error`. Match the code:

```rust
if e.code() == Some(&tokio_postgres::error::SqlState::UNIQUE_VIOLATION) {
    return msg_err(StatusCode::CONFLICT, "name_taken").into_response();
}
```

## Read-modify-write, never full replace

An editor that sends only the fields on screen and writes them as a full record blanks
every field it does not show. Use `COALESCE` per column so an absent field keeps its stored
value:

```sql
UPDATE t SET name = COALESCE($2, name), enabled = COALESCE($3::int, enabled) WHERE id = $1
```

This is what makes per-field saving safe in a master-detail editor.

## Revisioned tables are not flat tables

A table with `revision_id` plus an `active_revision_id` on its parent holds **every
historical revision**. An unfiltered query returns 13 revisions of a 9-question form as if
they were 109 live questions, with old wordings appearing as duplicates. Always filter:

```sql
WHERE q.revision_id IS NULL OR q.revision_id = a.active_revision_id
```

And when inserting a child row, attach it to the active revision — otherwise the new row is
invisible to the service that serves the form. Say which revision the editor is editing in
the UI.

## Use the incumbent's vocabulary, not an invented one

If the existing service has a status set and a transition map, mirror both. Inventing
`accepted`/`rejected` where the schema and the bot use
`approved`/`denied`/`waitlisted`/`withdrawn` writes rows no view or query understands:

```bash
# find the real vocabulary and the legal moves before designing the buttons
grep -nE "STATUSES|transitionStatus|approved|denied" service/handlers.js | head -20
```

Enforce the same transition map server-side and return **409 Conflict** for a refused move
— returning 200 makes the client treat a rejected decision as applied.

## Route mutations through the existing service code path

When a moderation action, form submission or notification already exists in the bot/service,
call that function rather than reimplementing the HTTP calls. A console ban and an automod ban
must produce identical cases, identical side effects and identical notifications, or the audit
trail diverges. Build the collaborators the webapp lacks from the same credential file the
service uses — one token, one source of truth.

Report the effect status honestly: distinguish *applied* from *case row written but the remote
effect was refused*. Collapsing those to a boolean `ok` is how a failed ban reports success.

## Guards worth writing on every write endpoint

- **CSRF** on every mutating handler, via the file's shared helper (inline `fetch` gets 403)
- **Range checks** on values with destructive edges: a `0` threshold starboards every
  message, a `0` interval expires submissions on creation, a `0` XP multiplier silently
  blacklists a channel
- **Idempotent upserts** (`ON CONFLICT … DO UPDATE`) for settings-style writes so re-saving
  is safe
- **Foreign-key resolution** — look up the parent id; do not pass a placeholder like `0`
- **Allow-list enumerated values** (log categories, action names) so a typo cannot create a
  row no code path reads
- **Refuse deletion while referenced** (a ticket panel with open tickets) and report why

## Verify each write path individually, including its refusal

Test the success case *and* the guard, per endpoint: unauthorized 401, CSRF-less 403,
invalid input 400, duplicate 409, illegal transition 409, in-use refusal. Then read the row
back out of the database to prove persistence — a 200 is not a persisted write. A write that
succeeds in the remote system but never lands locally is the signature of a swallowed FK
violation.

## Discovering the capability gap against an incumbent

Before designing an editor, enumerate what the old admin actually exposes:

```bash
grep -nE "^\s*router\.(get|post|put|patch|delete)" service/admin.js \
  | sed -E "s/.*router\.([a-z]+)\(.([^,]*).*/\1 \2/"
```

Group by first path segment and compare counts per area against your console's routes. That
produces a real denominator (*28 write endpoints missing across 9 areas*) instead of an
impression. Report it as a table and work the largest gaps first — and note where the new
console is genuinely ahead (audit logging, presence analytics) so the comparison is fair.

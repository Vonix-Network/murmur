# Upstream schema and credential migration

Moving an existing user table into a new auth store without forcing password resets.
Load this when an import/replace of a live user table is in scope.

## Read the upstream hashing code before designing the import

Copy the exact algorithm and cost from source, not from documentation. Guessing bcrypt
when upstream used argon2 (or the reverse) means every imported user needs a reset, which
is the one outcome migration exists to avoid. The import/create calls show the library
and the cost factor directly.

Match the upstream cost so a hash written by either system is interchangeable in both
directions while both run.

Normalize the prefix family at verify time. bcrypt output has appeared as `$2a$`, `$2b$`,
and `$2y$` across library versions; a strict prefix check rejects valid legacy hashes.
Rewrite the variant to the one your library accepts, then verify — never treat an
unrecognized prefix as a pass. Prove this with a generated hash in the exact upstream
format, not just with a hash your own code produced.

## Copy the login QUERY, not just the hash

Read the upstream sign-in lookup and match its identifier semantics exactly. A typical
upstream is:

```sql
SELECT * FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)
```

If the new app resolves username only, every user who habitually typed their email gets
`401` against a perfectly valid password. Hash compatibility protects the credential;
query compatibility protects the lookup — and only one of the two fails loudly in a test.

```rust
"SELECT id, username, email, password, display_name, banned, ban_reason,
        imported, role
 FROM accounts WHERE username = ?1 OR lower(email) = ?1 LIMIT 1"
```

Test all three: username, email, and upper-case email.

## Match the username validator to the live data

Grep the source table for rows the new validator would reject **before** shipping it:

```sql
SELECT username FROM users WHERE username !~ '^[a-z0-9_-]+$' LIMIT 15;
```

Real datasets carry spaces (`Ghost Boy`), trailing dots, and full email addresses in the
username column. An `[A-Za-z0-9_-]` rule silently locks those people out of their own
accounts. Loosen the validator to the observed data — a length bound plus a refusal of
control characters is enough, since the username is a label and not a security boundary —
and keep any strict rule for new registrations only.

## Never hardcode a role on the login return path

```rust
// wrong: silently demotes every imported administrator
Ok(Account { role: "user".into(), imported: imported != 0 })
```

The account row stays correct, so the database looks right and the admin panel is simply
gone. SELECT the role column and pass it through. Assert it with a test that logs in an
imported admin and checks the returned role.

## Keep the import idempotent

Store the upstream id alongside the new id so re-running updates the row (the upstream
hash may have rotated) rather than minting a duplicate. Upsert on `upstream_id OR
username`, and re-run it in a test asserting the account count did not change.

Keep an `imported` flag on the account — it is the honest way to tell the UI where a row
came from, and it costs one column.

## Prove the import by keyed diff, not by COUNT(*)

Equal row counts hide a swap, a collapsed lowercase collision, or a rotated hash.

```python
up, new = load('../up.tsv'), load('../new.tsv')   # {username: (hash, role)}
assert not set(up) - set(new), "missing from new"
assert not set(new) - set(up), "extra in new"
assert not [k for k in up if k in new and up[k][0] != new[k][0]], "hash mismatch"
assert not [k for k in up if k in new and up[k][1] != new[k][1]], "role mismatch"
```

If you sort `field|field` lines before diffing, a separator that changes collation
produces phantom diffs. Compare in code, keyed on the identity. Also check the source
for case-collisions (`GROUP BY lower(username) HAVING COUNT(*) > 1`) before normalizing.

## Refuse over-length passwords

bcrypt truncates at 72 bytes, so a 90-byte password silently ignores its tail. Reject it
as `password_too_long` and say why in the UI.

## Adding a column to a live auth schema

`CREATE TABLE IF NOT EXISTS sessions (...)` with the new columns included is a **no-op on
any database that already has the table**. It skips entirely — no error, no migration, no
column. The deployed instance keeps the old shape and the next write fails with a generic
storage error (`store_unavailable`) that looks like a database outage rather than a missing
column.

This bites hardest on auth, where the table is created on first boot and then never
recreated: adding `csrf`, `ip`, `last_seen_ts`, or an import-provenance column to an
existing store silently does nothing.

```rust
fn column_exists(conn: &Connection, table: &str, column: &str) -> bool {
    conn.prepare(&format!("PRAGMA table_info({table})"))
        .and_then(|mut st| Ok(st.query_map([], |r| r.get::<_, String>(1))?
            .filter_map(Result::ok).any(|c| c == column)))
        .unwrap_or(false)
}

fn add_column(conn: &Connection, table: &str, column: &str, decl: &str) {
    if !column_exists(conn, table, column) {
        let _ = conn.execute_batch(&format!("ALTER TABLE {table} ADD COLUMN {column} {decl}"));
    }
}
```

Call it once at open time for every column added after v1. Two verification rules:

- **Prove the migration ran on the real file**, not on a fresh test DB — a test that
  creates the store from scratch always has the new columns and passes while production
  fails: `PRAGMA table_info(sessions)` against the live path must list every expected
  column.
- **Give added columns a default.** `TEXT NOT NULL DEFAULT ''` and
  `INTEGER NOT NULL DEFAULT 0` migrate existing rows without a backfill pass; a `NOT NULL`
  column with no default fails the `ALTER TABLE` against a non-empty table.

## Moving a SQLite file to a live host

Stop the service and remove `-wal`/`-shm` before copying. A running SQLite process will
checkpoint its WAL over your transferred file — the bytes land, the `sha256sum` and size
can even match at the moment of the copy, and the rows are then silently replaced by the
live process's state. Verify by querying row counts through the service after restart, not
by comparing file hashes.

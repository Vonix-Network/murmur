# Venary migration runner — pitfalls

Path: `server/db/index.js → _runMigrations()`

## How it works
- Reads `server/db/migrations/NNN_*.sql` in sorted order.
- Splits each file on `/;\s*$/m` and runs statements one at a time.
- Swallows errors matching `/already exists|duplicate column/i`.
- Marks the migration applied in `schema_migrations` AFTER the file finishes.

## Pitfall: partial application on syntax error
A real SQL error (anything that doesn't match the "already exists" regex) WILL
re-throw and crash boot. But because each statement runs in its own implicit
transaction (postgres adapter `.run` is not wrapped per-migration), earlier
statements in the same file have already committed when a later one fails.

The migration row is NOT inserted on failure — but you can't just "fix the SQL
and restart" because:
- The partial tables (CREATE TABLE IF NOT EXISTS) survive on disk.
- After a successful retry, `schema_migrations` row gets inserted.
- If you previously did a manual `DROP TABLE` to clean up between attempts,
  you'll see `relation "..." does not exist` at runtime because the migration
  row is recorded but the tables aren't there.

**Recovery recipe** (when migration N partially applied):
1. Fix the SQL in `migrations/NNN_*.sql`.
2. `DROP TABLE IF EXISTS <every_table_the_migration_creates> CASCADE;` as
   `sudo -u postgres psql -d venary_beta -c "..."`.
3. `DELETE FROM schema_migrations WHERE id = 'NNN_filename.sql';` to force re-run.
4. `systemctl restart venary` — runner re-applies cleanly.

## Pitfall: Postgres reserved words as column names
Postgres reserved words that bit us so far:
- `grant` — needed `grant_type` instead. Error surface: `syntax error at or near "grant"` during boot.

If you ever genuinely need a reserved word as an identifier, double-quote it
in EVERY query (`"grant"`), but renaming is cheaper and less error-prone.
Check the [Postgres reserved-words list](https://www.postgresql.org/docs/current/sql-keywords-appendix.html)
before naming a column with a verb/role-sounding noun: `user`, `role`, `grant`,
`order`, `group`, `check`, `default`, `desc`, `asc`, `column`, `table`.

## Convention
- Idempotent SQL (`CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`,
  `ON CONFLICT DO NOTHING`) — already enforced by the existing migrations.
- One concern per file. Don't bundle unrelated DDL.
- Number prefix is sortable (`NNN_`), 3 digits minimum.
- Header comment block matching the style of `011_discord_panel.sql`.
- Test locally by deleting the `schema_migrations` row and restarting — should
  be a no-op for `IF NOT EXISTS` statements.

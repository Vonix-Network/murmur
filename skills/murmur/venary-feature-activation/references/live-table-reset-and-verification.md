# Destructive live-table reset ("reset the X leaderboard")

Use when the owner asks to reset, clear, or wipe live data behind a Vonix web
surface (leaderboard, ladder, feed, catalog). The instruction names a surface;
the effect is a production database deletion.

## Order of operations

1. **Resolve the surface to the live data source before touching data.** Read the
   route that serves it (`grep -rn '<feature>' server/modules/<module>/index.js`)
   and the page/component that renders it. A page delivered as a built static
   artifact (Astro `dist`, admin bundle) can still fetch live API data at request
   time — never conclude "reset = rebuild the static output" from the artifact
   alone, and never rebuild a page to change data the API owns.
2. **Inventory the table's consumers.** `grep -rn '<table>' server/ public/js/
   admin-mui/src` and count hits per file. A table read by one module is a
   bounded effect; a table read by entitlement, billing, or ranking paths is not.
   State explicitly what you are *not* touching (accounts, rank grants,
   donation ranks, related player tables) so the report is auditable.
3. **Snapshot the exact table, data-only, insert format** — but read
   `/etc/venary.env` structurally; print key names and never cell values:

   ```bash
   set -a; . /etc/venary.env; set +a; export PGPASSWORD="$DB_PASSWORD"
   TS=$(date -u +%Y%m%dT%H%M%SZ); D=/var/backups/venary; mkdir -p "$D"
   F="$D/<table>_pre-reset_$TS.sql"
   pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" \
     -t public.<table> --data-only --column-inserts -f "$F"
   sha256sum "$F"; grep -c '^INSERT INTO' "$F"
   ```

4. **Prove the snapshot by row-count parity.** `grep -c '^INSERT INTO'` must
   equal the pre-reset `SELECT count(*)`. Record path, bytes, sha256, and both
   counts. A `pg_dump` exit 0 with no parity check is not a backup.
5. **Delete and read back the DELETE result.** `DELETE FROM <table>;` (or a
   scoped `WHERE`) must report the row count you recorded, then
   `SELECT count(*)` must be 0.
6. **Read back through every layer the user actually sees**, not just the DB:
   - database row count;
   - internal API on loopback (`http://127.0.0.1:3199/...`);
   - public edge API (`https://api.vonix.network/...`);
   - a real browser load of the public URL, confirming an empty state renders
     instead of a broken layout.
7. **Report rollback and residual.** Give the restore command verbatim
   (`psql -f <dump>`). Then state whether the reset is durable: if the writer is
   a push ingest sending **cumulative** counters, the pre-reset totals return as
   soon as the bridge runs again, and a durable reset needs baseline/season
   semantics rather than a delete.

## Pitfalls

- **Cumulative-counter ingest makes a delete temporary.** Check the ingest route
  and `max(last_synced_at)` per source before promising a durable reset; report
  the caveat instead of implying the ladder restarts from zero forever.
- **Scope prod-host greps.** Search `server/modules`, `public/js`, `admin-mui/src`
  rather than a whole-repo grep under `/var/www` — with `node_modules` in the
  tree a foreground grep can exceed the command timeout.
- **Record per-source counts, not just the total.** Per-world/per-owner before-and-
  after numbers are what make the reset auditable and the rollback verifiable.
- **Owner authority for the surface is the authority for the delete**, but the
  snapshot always comes first; do not treat "reset it" as licence to skip it.

# Database migrations

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Migrations live in `server/db/migrations/NNN_*.sql` and **run automatically on boot** via `server/db/index.js` (tracked in `schema_migrations` table). There is **no** `npm run migrate` CLI — `package.json` references a `server/db/migrate.js` that doesn't exist. The correct workflow:
1. Drop `NNN_<name>.sql` into `server/db/migrations/`.
2. `systemctl restart venary`.
3. Verify in Postgres:
   ```sh
   sudo -u postgres psql -d venary_beta -tAc "SELECT id FROM schema_migrations WHERE id LIKE 'NNN%';"
   ```

Postgres syntax (this stack uses Postgres, not SQLite, despite `better-sqlite3` being in deps): use `ADD COLUMN IF NOT EXISTS`, `BIGSERIAL`, `REFERENCES`. The active DB name is `venary_beta` (not `venary` — that DB doesn't exist).

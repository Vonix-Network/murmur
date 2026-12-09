# Migrations

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

- Live in `server/db/migrations/NNN_*.sql`, run by `server/db/index.js` on every service boot. Tracked in table `schema_migrations` (id = filename).
- **`npm run migrate` is broken** in `package.json` (points at a non-existent `server/db/migrate.js`). Don't waste time on it — just `systemctl restart venary` and the boot path applies new migrations.
- After restart, verify with: `sudo -u postgres psql -d venary_beta -tAc "SELECT id FROM schema_migrations WHERE id LIKE 'NNN%';"` and an `information_schema.columns` check for the new column/table.
- Migrations use Postgres dialect. Use `ADD COLUMN IF NOT EXISTS`, `BIGSERIAL`, `TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)`, etc. Don't introduce SQLite-isms.
- Numbering: next free `NNN_` prefix wins; check `ls server/db/migrations/ | tail` before naming.

# Migration Portability Probe

Enumerate **every** migration that fails on a target database engine in ONE pass,
instead of fixing one failure per app-boot. Boot-cycling reveals one broken
migration at a time; this probe reveals the whole set in seconds.

## When to run it

- Before claiming an app "installs clean" on a fresh DB on engine X.
- After someone says "SQLite works" about an app whose newest migrations are
  Postgres-only.
- As a pre-flight gate for any fresh-install or CI path.

## The probe

Standalone Node script; it does not start the app. It replays the runner's own
statement-splitting and SQLite rewrites, then reports each file that fails.

```js
// probe.js — run from the project root
const fs = require('fs'), path = require('path');
const SQLite = require('./server/db/adapters/sqlite');   // adapt to the app
const dir = 'server/db/migrations';

(async () => {
  const db = new SQLite('/tmp/scratch-mig.db');            // scratch, never the real DB
  await db.init(fs.readFileSync('server/db/schema.sql', 'utf-8'));
  await db.run(`CREATE TABLE IF NOT EXISTS schema_migrations (
      id TEXT PRIMARY KEY, applied_at TEXT DEFAULT (CURRENT_TIMESTAMP))`);

  const files = fs.readdirSync(dir).filter(f => /^\d+.*\.sql$/.test(f)).sort();
  let ok = 0; const bad = [];
  for (const f of files) {
    const stmts = fs.readFileSync(path.join(dir, f), 'utf-8')
      .replace(/--.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, '')
      .split(';').map(s => s.trim()).filter(Boolean);
    try {
      for (const stmt of stmts) {
        // mirror the runner's SQLite rewrites exactly
        const s = stmt.replace(/\bBIGSERIAL\b/gi, 'INTEGER')
          .replace(/ALTER TABLE\s+([A-Za-z_][A-Za-z0-9_]*)\s+ADD COLUMN IF NOT EXISTS\b/gi,
                   'ALTER TABLE $1 ADD COLUMN')
          .replace(/(DROP\s+TABLE(?:\s+IF\s+EXISTS)?\s+[A-Za-z_][A-Za-z0-9_]*)\s+CASCADE\b/gi, '$1');
        try { await db.run(s); }
        catch (e) {
          const m = String(e.message).toLowerCase();
          if (m.includes('duplicate column') || m.includes('already exists')
              || m.includes('duplicate key name')) continue;   // idempotent replay
          throw e;
        }
      }
      ok++;
    } catch (e) { bad.push(`${f} :: ${e.message}`); }
  }
  console.log(`migrations OK: ${ok}/${files.length}`);
  if (bad.length) { console.log('\nFAILURES:'); bad.forEach(b => console.log('  ' + b)); }
  process.exit(0);
})();
```

Run with the app's pinned Node, not the system Node:

```bash
. "$NVM_DIR/nvm.sh"; nvm use <app-node-major>
node probe.js
```

Delete the scratch DB between runs so each pass starts empty:

```bash
rm -f /tmp/scratch-mig.db /tmp/scratch-mig.db-shm /tmp/scratch-mig.db-wal
```

## Reading the result

A failure line names the migration and the engine complaint:

```
018_velt_mcp.sql :: near "EXTENSION": syntax error
019_velt_wiki_fts_and_ptero_mapping.sql :: near "USING": syntax error
020_vonix_su_integration.sql :: unrecognized token: ":"
040_discord_member_snapshots.sql :: near "'1970-01-01 00:00:00+00'": syntax error
057_pterodactyl_multi_panel.sql :: near "DEFAULT": syntax error
```

Map each to its Postgres-only construct and decide policy:

| Symptom | Postgres-only feature |
|---|---|
| `near "EXTENSION"` | `CREATE EXTENSION IF NOT EXISTS pgcrypto` |
| `near "USING"` / `to_tsvector` | GIN index / full-text search |
| `unrecognized token ":"` | `::jsonb` / `::text[]` casts |
| `+00` literal | `TIMESTAMPTZ` tz-suffixed default |
| `JSONB`, `TEXT[]`, `ARRAY[]::TEXT[]`, `NOW()` | Postgres types/functions |
| `near "CASCADE"` | `DROP TABLE ... CASCADE` (SQLite has no such clause) |

## The decision (do not skip it)

Two honest options. Pick with the user, do not silently pick one:

1. **Target Postgres (usually correct).** If prod is Postgres, the fresh install
   should be Postgres too. Fix the runner, add a compose/service for Postgres, and
   document SQLite as "dev-only, partial" — truthfully.
2. **Make SQLite first-class.** Port each failing migration (or write
   engine-specific variants). Real work, risk of subtle behavior drift, only worth
   it if the app genuinely needs a zero-dependency dev/CI path.

Do NOT "fix" it by making SQLite silently skip those migrations — the tables
simply would not exist and the failure resurfaces later and worse.

## Runner-level fixes that generalize

These belong in the app's migration runner so replay is idempotent on both engines:

```js
// 1. Swallow expected existence errors per statement (both engines).
function isAlreadyExists(err) {
  const code = err && (err.code || err.errno);
  if (code === '42701' || code === '42P07' || code === '42P06') return true; // PG
  const m = String((err && err.message) || '').toLowerCase();
  return m.includes('duplicate column') || m.includes('already exists')
      || m.includes('duplicate key name');
}
// ... wrap each statement: try { await tx.run(s) } catch (e) { if (!isAlreadyExists(e)) throw e; }

// 2. Strip the Postgres-only CASCADE keyword for SQLite.
stmt.replace(/(DROP\s+TABLE(?:\s+IF\s+EXISTS)?\s+[A-Za-z_][A-Za-z0-9_]*)\s+CASCADE\b/gi, '$1')
```

Re-throw anything that is NOT an existence error — a real migration failure must
still stop the run rather than be swallowed as if it were a replay.

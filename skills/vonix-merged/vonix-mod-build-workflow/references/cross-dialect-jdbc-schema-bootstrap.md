# Cross-dialect schema bootstrap — MariaDB vs MySQL vs SQLite vs PostgreSQL

Lessons from the VonixGuardian 1.1.1 → 1.1.2 hotfix wave (2026-06-30).
When a mod ships a config like `database.type = sqlite | mysql | postgresql`
and supplies its own DDL on first boot, **two SQL forms that "look portable"
silently break on stock MySQL**:

1. `CREATE INDEX IF NOT EXISTS <name> ON <table>(<cols>)` — SQLite,
   PostgreSQL, and **MariaDB** accept this. **Stock MySQL 8.0** does NOT.
2. `INSERT INTO <t>(c1, c2) SELECT ?, ? WHERE NOT EXISTS (SELECT 1 ...)` —
   MySQL refuses a `SELECT` with `WHERE` but no `FROM`.

Both forms tested fine in dev (against SQLite + MariaDB) and shipped in
VonixGuardian 1.1.0/1.1.1. The dialect mismatch surfaced only when
**BMC5 (kineticpanel, MySQL 8.0.46) was the first server in the fleet to
actually connect** — every other Vonix MC panel (TheGameHosting wings
us03/us23/us24/us26/us33) is **MariaDB 10.11**, which silently accepts
both forms.

## How to detect which backend you're talking to

You usually know from config, but to verify at runtime:

```sql
SELECT VERSION();
-- MariaDB:    10.11.13-MariaDB-0ubuntu0.24.04.12
-- MySQL 8.0:  8.0.46-0ubuntu0.22.04.3
-- SQLite:    (not exposed; use sqlite_version() instead)
-- Postgres:  PostgreSQL 16.4 on x86_64-pc-linux-gnu, ...
```

A faster TCP banner probe (no driver needed):

```python
import socket
def probe(host, port=3306):
    s = socket.create_connection((host, port), timeout=4)
    data = s.recv(200)
    s.close()
    return bytes([b for b in data if 32 <= b < 127]).decode(errors='ignore')

# MariaDB banner contains "MariaDB"; MySQL banner does not.
```

## The portable bootstrap pattern (Java / JDBC)

### CREATE INDEX

```java
public enum Dialect { SQLITE, MYSQL, POSTGRES }
// (Treat MariaDB as MYSQL for compatibility; the trap is only stock MySQL.)

private static final int MYSQL_ERR_DUP_KEYNAME = 1061;  // ER_DUP_KEYNAME

public static List<String> indexDdlFor(Dialect d) {
    // SQLite + Postgres + MariaDB all accept IF NOT EXISTS on indexes.
    // Stock MySQL does not — for that dialect we drop the IF NOT EXISTS
    // and catch error 1061 for idempotency.
    String prefix = (d == Dialect.MYSQL)
        ? "CREATE INDEX "
        : "CREATE INDEX IF NOT EXISTS ";
    return List.of(
        prefix + "vg_actions_pos ON vg_actions(world_id, x, z, y, ts)",
        // ...
    );
}

public static void createIndexesIdempotent(Connection c, Dialect d, List<String> ddl)
        throws SQLException {
    try (Statement st = c.createStatement()) {
        for (String stmt : ddl) {
            try {
                st.execute(stmt);
            } catch (SQLException e) {
                if (d == Dialect.MYSQL && e.getErrorCode() == MYSQL_ERR_DUP_KEYNAME) {
                    continue;  // already exists — idempotent no-op
                }
                throw e;
            }
        }
    }
}
```

**Why error 1061 and not `information_schema.statistics`?** The
information_schema check requires an extra round-trip per index, takes
implicit locks on `information_schema`, and is racy under concurrent DDL.
The error-code idiom is what MySQL itself documents for idempotent index
creation.

### INSERT IF NOT EXISTS

```java
// BAD — works on SQLite + MariaDB + Postgres; rejected by MySQL because
// SELECT lacks FROM.
"INSERT INTO vg_schema_version(version, applied_at) "
+ "SELECT ?, ? WHERE NOT EXISTS (SELECT 1 FROM vg_schema_version WHERE version = ?)"

// GOOD — derived table gives the SELECT a FROM. Portable across all four.
"INSERT INTO vg_schema_version(version, applied_at) "
+ "SELECT v, a FROM (SELECT ? AS v, ? AS a) AS src "
+ "WHERE NOT EXISTS (SELECT 1 FROM vg_schema_version WHERE version = ?)"
```

The derived-table form is verbose but portable. Alternative is `INSERT
IGNORE` (MySQL/MariaDB) vs `INSERT OR IGNORE` (SQLite) vs `ON CONFLICT DO
NOTHING` (Postgres) — three dialects, three syntaxes — and you still need
a `UNIQUE` constraint on the conflict column. The derived-table form is
single-statement portable, no schema constraint required.

### Other common gotchas

| Pattern | Works on | Fails on |
|---|---|---|
| `AUTO_INCREMENT` | MySQL, MariaDB | SQLite (`AUTOINCREMENT`), Postgres (`BIGSERIAL` / `IDENTITY`) |
| `TEXT` with length | MySQL, MariaDB | SQLite (ignored but warned), Postgres (`TEXT` doesn't take length) |
| `TINYINT` | MySQL, MariaDB, SQLite | Postgres (`SMALLINT`) |
| `CHAR(36)` for UUIDs | All four | (none — portable) |
| Backticks for identifiers | MySQL, MariaDB, SQLite | Postgres (use `"double quotes"`) |
| `LIMIT N OFFSET M` | All four | (none — portable) |
| `RETURNING ...` clause | Postgres, MariaDB 10.5+ | MySQL, SQLite (use `last_insert_rowid()` / `LAST_INSERT_ID()`) |

## Test discipline

If you support N dialects, your CI MUST run integration tests against
each. SQLite-only test coverage is **not** sufficient — it gave VG 1.1.1
a 380/380 green that still crashed BMC5 on first boot.

Minimal smoke that catches both pitfalls above:

1. Boot against a fresh DB.
2. Boot a second time (idempotency check — `CREATE INDEX IF NOT EXISTS`
   trap fires on the second boot, not the first; `stampVersion` trap
   fires when the row already exists).
3. Assert no `SQLSyntaxErrorException` in the log.
4. Assert the expected tables and indexes exist via `information_schema`
   (MySQL/MariaDB/Postgres) or `sqlite_master` (SQLite).

## Backend matrix observed in the Vonix fleet

| Panel | Wings host | DB engine | Sample server |
|---|---|---|---|
| panel1 (TheGameHosting servercheap) | us03..us33 | MariaDB 10.11.13 | FTB Architects, Linggango, Sunlit, Otherworld, SB4 |
| panel2 (kineticpanel) | eu-pl-b4-a10-ov | MySQL 8.0.46 | BMC5 |

Future Vonix server provisioning: check the MySQL banner before declaring
"MariaDB silently accepted everything" as a test result. The two engines
diverge on dialect strictness, JSON functions, window-function quirks,
and several other surfaces beyond what's documented here.

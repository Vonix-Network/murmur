# MariaDB vs stock MySQL — Vonix mod dialect matrix

When a Vonix mod ships a JDBC schema layer, the following statements
behave differently on the two MySQL-compatible backends we deploy to.
Getting this wrong = a hotfix cycle per divergent statement.

## Fleet backend inventory (as of 2026-06-30)

| Panel | Host | Server engine | Notes |
|---|---|---|---|
| thegamehosting.com (panel1) | 108.181.101.219:3306 | MariaDB 10.11.13-0ubuntu0.24.04.12 | Runs 6 of 7 fleet MC servers |
| kineticpanel.net (panel2) | 148.113.217.63:3306 | MySQL 8.0.46-0ubuntu0.22.04.3 | Runs BMC5 only |

Detected with a 10-line stdlib socket probe (banner read before auth):

```python
import socket
def probe(host, port=3306):
    with socket.create_connection((host, port), timeout=4) as s:
        data = s.recv(200)
    return bytes(b for b in data if 32 <= b < 127).decode(errors='ignore')
```

Always run this probe on the fleet BEFORE building a mod with a
schema layer. Never assume homogeneity from a dev environment.

## Dialect divergences we've hit

### `CREATE INDEX IF NOT EXISTS`

| Backend | Accepted? |
|---|---|
| SQLite 3.8+ | ✓ |
| MariaDB 10.x | ✓ (silent extension) |
| PostgreSQL 9.5+ | ✓ |
| **stock MySQL 8.0** | ✗ SQLSyntaxError |

**Fix pattern** (VG v1.1.2 canonical): branch on dialect, emit bare
`CREATE INDEX` on MySQL, swallow error code 1061 (`ER_DUP_KEYNAME`):

```java
private static final int MYSQL_ERR_DUP_KEYNAME = 1061;

for (String ddl : indexDdl) {
    try {
        st.execute(ddl);
    } catch (SQLException e) {
        if (dialect == Dialect.MYSQL
                && e.getErrorCode() == MYSQL_ERR_DUP_KEYNAME) {
            continue; // idempotent no-op
        }
        throw e;
    }
}
```

### `INSERT INTO ... SELECT ?, ? WHERE NOT EXISTS (...)`

| Backend | Accepted? |
|---|---|
| SQLite | ✓ |
| MariaDB 10.x | ✓ |
| PostgreSQL | ✓ |
| **stock MySQL 8.0** | ✗ requires FROM clause |

**Fix pattern**: use a derived table so all four dialects accept:

```sql
INSERT INTO vg_schema_version(version, applied_at)
SELECT v, a FROM (SELECT ? AS v, ? AS a) AS src
WHERE NOT EXISTS (SELECT 1 FROM vg_schema_version WHERE version = ?)
```

## The panel-provisioned MySQL ACL trap

Default `connections_from='172.%'` on a panel-created DB means only
the Docker bridge subnet can connect. Game containers NAT out via the
wings public IP (not the bridge), so the DB rejects the connection
with `Communications link failure` — even though the driver loaded and
the credentials are right. `connections_from` is IMMUTABLE via the
panel API; the fix is delete + recreate with the wings public IP.

Wings public IPs (as of 2026-06-30, `dig +short <host>`):
- us03.thegamehosting.com → 108.181.97.74 (Stone Block 4)
- us10.thegamehosting.com → 108.181.101.20 (Isle of Berk)
- us23.thegamehosting.com → 108.181.148.35 (Otherworld)
- us24.thegamehosting.com → 108.181.148.38 (FTB Architects)
- us26.thegamehosting.com → 108.181.148.40 (Sunlit Cobblemon)
- us33.thegamehosting.com → 108.181.159.84 (Linggango)
- eu-pl-b4-a10-ov.kineticpanel.net → 137.74.4.114 (BMC5)

Recipe:

```python
# Delete
mcp_pterodactyl_delete_database(server_id=SID, db_id=OLD_ID)
# Recreate with wings-IP ACL
mcp_pterodactyl_create_database(
    server_id=SID,
    database=DB_NAME,       # panel auto-prefixes: s5140_ → s5140_s5140_
    remote=WINGS_PUBLIC_IP  # NOT 172.%, NOT 127.0.0.1, NOT %
)
# Preserve queue tuning + theme + salt from prior config.json
mcp_pterodactyl_write_file(
    server_id=SID,
    file="/config/vonixguardian/config.json",
    content=json.dumps(new_cfg, indent=2)
)
```

## Deploy ordering — one server first, always

Even with the dialect fix landed, prove it on ONE zero-player server
before fanout. Every attempt to skip this step on 2026-06-30 caused
either a rollback or extended maintenance window:

1. **Wave 1**: patch on ONE empty server (SB4 was the pilot).
2. **Wave 2**: verify boot log matches full success path (`Booting` +
   `HikariPool Start completed` + `online` + `command tree registered`).
3. **Wave 3**: only THEN announce-restart the rest in parallel.

If step 2 fails, fix on the pilot and re-verify before touching more
servers.

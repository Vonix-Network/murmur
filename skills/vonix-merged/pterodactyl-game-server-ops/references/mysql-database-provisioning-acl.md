# Provisioning per-server MySQL databases on Pterodactyl — the `connections_from` trap

When the user asks for "local-only" MySQL databases on a Pterodactyl game server (typical Vonix ask: per-server DB for Vonix Guardian, CoreProtect, LuckPerms-MySQL, Plan, ledger-mods, etc.), the `connections_from` ACL is the *only* thing standing between "private" and "open to the internet" — the panel-generated password is auto-rotatable and not the security boundary. Get this field wrong and you either (a) expose the DB or (b) lock it so hard the game container itself can't connect.

## The trap: `127.0.0.1` does NOT mean "this server"

When a database is created via `mcp_pterodactyl_create_database` (or `mcp_pterodactyl2_*`) with `remote="127.0.0.1"`, MySQL records the user's allowed host as `127.0.0.1` — meaning **only the MySQL daemon's own loopback can authenticate**. The Pterodactyl wings node runs each game server in a separate Docker container; from inside that container, `127.0.0.1` is the container itself, not the host. So the JDBC connection from VG / CoreProtect / etc. will be rejected with MySQL error 1045 (`Access denied for user 'uXXXX_yyy'@'<container-ip>'`) and the mod will either crash, fall back to SQLite, or spam errors.

**Symptom in the wild:** TCP port 3306 reachable on the panel's public IP, but authenticating with the correct credentials from anywhere except the MySQL host itself returns 1045. That's the ACL doing its job — but it's *too* tight for game containers.

## ACL options (pick before creating, not after — `connections_from` is set at create time and cannot be edited via the API)

| Option | `remote` value | Reachable from | Use when |
|---|---|---|---|
| **A. Docker bridge subnet** | `172.18.0.%` or `172.17.0.%` (whichever wings uses on that node) | All containers on the same wings node | **Default recommendation** for game-server mods that talk to MySQL on the same box. Truly private. |
| **B. Wings public IP** | `108.181.101.219` / `148.113.217.63` (per panel) | Any container that NATs out through the public iface, then back in | Acceptable fallback when the bridge subnet is unknown; traffic technically leaves the box and re-enters. |
| **C. Wildcard** | `%` | Internet | NEVER for game-server private DBs. |
| **D. Pure loopback** | `127.0.0.1` | The MySQL daemon only | NEVER — even VG itself can't connect from inside its container. |

## Pre-flight checklist (run BEFORE creating databases)

1. **Confirm the intended consumer.** "Vonix Guardian needs a DB" means the mod inside a game container will connect — that's a Docker network connection, not loopback.
2. **Ask the user (or check) the wings bridge subnet** on each panel host: `docker network inspect <bridge-name>` reads the `IPAM.Config.Subnet`. Most Pterodactyl installs use `172.18.0.0/16` (custom `pterodactyl_nw` bridge) — confirm before assuming.
3. **Plan ACL per panel.** Old panel and new panel may have different bridge subnets; do not assume parity.
4. **Verify the consumer config schema** (e.g. `/config/vonixguardian/config.json` for VG) so you know what JDBC URL / user / password fields look like.

## Verification protocol (after create, before restart)

External-auth-rejection test from servercheap proves the ACL is gating by host (not just relying on password obscurity):

```python
# from /tmp/mysqlchk/probe.py (pattern, recreate when needed — not committed to repo)
import pymysql
for host, user, pw, db in targets:
    try:
        pymysql.connect(host=host, port=3306, user=user, password=pw, database=db, connect_timeout=5).close()
        print(f"[!!!] {host}/{db}: EXTERNAL AUTH SUCCEEDED — PUBLIC EXPOSURE")
    except pymysql.err.OperationalError as e:
        # 1130 "Host '<ip>' is not allowed" or 1045 "Access denied for user '<u>'@'<ip>'"
        # → ACL is doing its job. Confirm the IP in the error message matches the external prober.
        print(f"[OK] rejected: {e.args}")
```

A 1045 response that names the prober's external IP **with the correct password** is proof the ACL is gating by host — if `%` were allowed, the correct password would have just worked.

## Existing-DB sanity (catches double-create + stale state)

Before creating, always:

```
mcp_pterodactyl_list_databases(server_id=...)
```

…on every target server. Empty `data: []` = clean to provision. If anything exists, surface it to the user before touching.

## Anti-pattern: greenlighting the deploy before ACL is right

If you've already created databases with `connections_from=127.0.0.1` and then realized the container can't reach them, the fix is **delete + recreate** — there is no panel API to edit `connections_from` in place. Sequence:

1. Read each consumer config first (capture per-server customizations like queue tuning, theme, salt).
2. `delete_database` per server.
3. `create_database` with the correct subnet/IP.
4. Write the new credentials into the consumer config.
5. Announced restart per `server-restart-maintenance` rules.

## Audit-history caveat for SQLite → MySQL migrations

Mods like VG that ship with `type: sqlite` default leave their SQLite file (e.g. `vonixguardian.db` at server root) intact when you switch `database.type` to `mysql`. The mod starts fresh on the new DB; pre-migration block/chat/session logs become inaccessible to in-game lookups. **Surface this to the user before flipping configs** — it's a data-availability decision, not a deploy mechanic.

## VG-specific config schema (for the `database` block swap)

```json
{
  "database": {
    "type": "mysql",
    "file": null,
    "jdbcUrl": "jdbc:mysql://<host>:3306/<db>?useSSL=false&autoReconnect=true&characterEncoding=utf8",
    "user": "uXXXX_yyyyyyyyyy",
    "password": "<panel-generated>"
  },
  …rest of config preserved verbatim per server…
}
```

Per-server customizations observed across the fleet (preserve when rewriting):
- `queue.maxSize` / `flushIntervalMs` / `batchSize` vary between high-throughput servers (Sunlit, Otherworld, Linggango, SB4, Berk) at 500000/2000/5000 and lower-throughput servers (FTB Exodus, BMC5) at 50000/5000/1000.
- `actions.logItems/Interactions/WorldEvents` flipped per server.
- `theme`, `privacy.salt` — leave alone.

## Verified ACL recovery recipe (TheGameHosting + KineticPanel, 2026-06-30)

When game containers can't reach a panel-provisioned MySQL DB ("Failed to initialize pool: Could not create connection to database server. Attempted reconnect 3 times. Giving up."), the diagnosis is almost always `connections_from=172.%` on a panel where the game container dials MySQL via the **panel's public IP** (not the docker bridge). On TheGameHosting US nodes, traffic egresses the wings node and arrives at the shared MySQL host (`108.181.101.219` for panel1, `148.113.217.63` for panel2) from the **wings public IP**, NOT 172.x — so the 172.% ACL rejects.

**Option B from the table above (wings public IP) is the verified fix.** This is the FULL operational recipe — `connections_from` is immutable on existing DBs, so it's delete + recreate.

### Step 0: Identify each server's wings public egress IP

```bash
# Panel1 (servercheap → thegamehosting.com): one IP per US wings node
for h in us03 us23 us24 us26 us33; do
  ip=$(dig +short ${h}.thegamehosting.com | head -1)
  echo "$h.thegamehosting.com -> $ip"
done

# Panel2 (kineticpanel): the BMC5 wings hostname is in its file-download signed URL
dig +short eu-pl-b4-a10-ov.kineticpanel.net | head -1
```

Verified IPs as of 2026-06-30 (re-dig at deploy time — these can change):
- us03 = `108.181.97.74` (Stone Block 4)
- us23 = `108.181.148.35` (Otherworld)
- us24 = `108.181.148.38` (FTB Architects)
- us26 = `108.181.148.40` (Sunlit Cobblemon)
- us33 = `108.181.159.84` (Linggango)
- eu-pl-b4-a10-ov = `137.74.4.114` (BMC5)

### Step 1: READ the current config first

```python
mcp_pterodactyl_read_file(server_id=<sid>, file="/config/vonixguardian/config.json")
```

Capture:
- `queue.*` (varies per server, see VG schema notes above).
- `actions.*` (logItems/logInteractions/logWorldEvents flipped per server).
- `privacy.salt` (preserve verbatim — server's audit hash chain depends on it).
- `theme`, `permissions`, `lookup`, `purge` (rarely touched but preserve verbatim).

### Step 2: LIST the existing DB to capture its id + name

```python
mcp_pterodactyl_list_databases(server_id=<sid>)
# capture: id (for delete), name (to recreate with same name — preserves audit-history continuity)
```

### Step 3: DELETE + CREATE in sequence

```python
mcp_pterodactyl_delete_database(server_id=<sid>, db_id=<id-from-list>)
mcp_pterodactyl_create_database(
    server_id=<sid>,
    database=<original-name>,            # e.g. "s5492_vonix_guardian"
    remote=<wings-public-IP-from-dig>,   # e.g. "108.181.97.74"
)
# response: new id, new username, new password, plus connections_from echoed back.
# VERIFY connections_from matches what you set — if it doesn't, the panel silently changed it.
```

**Pitfall: panel name auto-prefixing.** TheGameHosting's panel auto-prefixes the supplied `database` parameter with the server prefix. If you pass `"s5492_vonix_guardian"`, the actual created DB name comes back as `"s5492_s5492_vonix_guardian"`. The new JDBC URL MUST use the auto-prefixed name from the response, not the name you supplied. Always read the create response's `attributes.name` and use exactly that in the new `jdbcUrl`.

### Step 4: WRITE the new config.json

Build the new JSON preserving every key from Step 1, with only the `database` block rewritten:

```json
{
  "database": {
    "type": "mysql",
    "file": null,
    "jdbcUrl": "jdbc:mysql://<panel-mysql-host>:3306/<NEW-AUTO-PREFIXED-NAME>?useSSL=false&allowPublicKeyRetrieval=true&autoReconnect=true&characterEncoding=utf8&useUnicode=true&serverTimezone=UTC",
    "user": "<NEW-USERNAME-from-create-response>",
    "password": "<NEW-PASSWORD-from-create-response>"
  },
  // ... everything else preserved verbatim from Step 1 ...
}
```

```python
mcp_pterodactyl_write_file(
    server_id=<sid>,
    file="/config/vonixguardian/config.json",
    content=<new-json-string>,
)
```

### Step 5: save-all flush, then restart

```python
mcp_pterodactyl_send_console_command(server_id=<sid>, command="save-all flush")
# wait ~5-8 seconds for vanilla worlds, ~10-15 for heavy modpacks (Cobblemon, Otherworld)
mcp_pterodactyl_send_power_action(server_id=<sid>, action="restart")
```

### Step 6: VERIFY via signed-URL log read

After ~60-120s, fetch the log and grep for VG's specific success cascade:

```
Booting VonixGuardian (db=mysql, theme=<X>, queue.max=<N>)
VonixGuardian-MySQL - Starting...
VonixGuardian-MySQL - Added connection com.mysql.cj.jdbc.ConnectionImpl@<hash>
VonixGuardian-MySQL - Start completed.
VonixGuardian online.
/vg command tree registered (deferred from RegisterCommandsEvent)
VonixGuardian bootstrap complete.
```

All seven lines must appear — if `Booting (db=mysql, ...)` lands but `Start completed.` doesn't, you'll see the `Failed to initialize pool` Hikari error a few lines later, and the ACL is still wrong (or the wings public IP changed, or the egress is going through a different IP than dig reported).

### Worked example: Stone Block 4 → VG 1.1.1 + MySQL, 2026-06-30 21:42:53

This is the canonical test target that proved the recipe before fleet rollout. Per the fleet-rollout-discipline rule, this empty-server smoke test must precede any fanout to populated servers.

```
0 players → no countdown needed.

1. Read /config/vonixguardian/config.json — captured queue.maxSize=500000,
   logItems=false, logInteractions=false, logWorldEvents=false, theme=aqua.
2. List DBs → id=5QqdJEZP, name=s5492_vonix_guardian, connections_from=172.%
3. Delete DB → {success: true}
4. Create DB(database="s5492_vonix_guardian", remote="108.181.97.74")
   → response: name="s5492_s5492_vonix_guardian" (panel auto-prefix),
     user="u5492_XQlnxbKj6t", password=<REDACTED-FLAGGED>,
     connections_from="108.181.97.74" ✓
5. Write new config.json with jdbcUrl pointing at s5492_s5492_vonix_guardian.
6. save-all flush, wait 6s, restart.
7. Log at 21:42:52.383: Booting VonixGuardian (db=mysql, theme=aqua, queue.max=500000)
   Log at 21:42:52.694: VonixGuardian-MySQL - Added connection ...
   Log at 21:42:53.178: VonixGuardian online. ✓
```

### Rollback / fallback options

If the wings public IP ACL doesn't work (rare — wings node has multiple egress IPs, or the panel routes through a proxy that NATs to a different source):

- **Try `%` ACL (Option C in the table above)** — accept the open-to-internet exposure, rely on auto-rotated password. Same delete-create-rewrite-restart sequence with `remote="%"`.
- **Switch the server to `database.type=sqlite`** — VG ships with sqlite as the default backend and the JIJ'd driver is in v1.1.1+. Edit config.json `database.type` to `sqlite`, set `file: "vonixguardian.db"`, null out jdbcUrl/user/password. No DB recreate needed.

Both are listed in `connections_from` table options C and (implicitly) D — pick based on how much the user cares about MySQL backend specifically vs. just "VG audit working".

# Switch VonixGuardian to panel MySQL

Use this when the owner says: switch VG from a SQLite file to the Pterodactyl panel database, then start/verify.

Load this file only. Do **not** load `mysql-database-provisioning-acl.md` unless this file says STOP.

## Hard rules

- MUST confirm exact server id + panel + name before any write.
- MUST keep every other VG config field unchanged. Only change `database`.
- MUST NOT print passwords, JDBC URLs, signed URLs, or API keys.
- MUST NOT create a second database if one already exists.
- MUST NOT use `remote=127.0.0.1`. That blocks the game container.
- MUST NOT invent host/user/db names. Read them from the panel API.
- MUST read the password from `GET /servers/<sid>/databases?include=password,host`, field `data[].attributes.relationships.password.attributes.password`. The **create** response on this panel fork returns no password at all, so a create whose response you did not keep a query for leaves an unusable database.
- MUST write `/config/vonixguardian/config.json` byte-exact and verify by fetching it over a *different* transport (SFTP `get` + byte compare). `POST /files/write` can persist the whole request body, leaving the file wrapped in `{"content": "…"}` — and reading that same file back through the same route returns the same envelope, so a self-consistent read-back proves nothing.
- MUST timestamp-check the boot log before reading gates from it. A downloaded `latest.log` from the previous boot satisfies `Done (` and `VonixGuardian online.` and will report a mix of PASS and FAIL from two different boots.
- SQLite history is left behind. Surface that once, then continue if the owner already authorized the switch.
- `running` is not ready. Require VG MySQL boot lines.

## One command

`switch_vg_to_panel_mysql.py` ships with this skill. Resolve its path from the profile that actually owns the skills directory rather than assuming a root deployment — the bundled fleet tools are root-deployment-bound and `pterolib.discover_panels()` reads only `~/.hermes/config.yaml`, so from a non-root profile the script may exit with a config-path error while that profile's `.env` holds perfectly good panel keys.

```text
python3 <skill_dir>/scripts/switch_vg_to_panel_mysql.py --server-id <8-char-id> --apply
```

IF the owner also authorized start, THEN add `--start`.

Done when stdout shows `STATUS PASS` and `CFG_TYPE mysql`.

Dry-run first if the request is ambiguous:

```text
python3 <skill_dir>/scripts/switch_vg_to_panel_mysql.py --server-id <id>
```

If the script cannot reach the panel from this profile, use the manual path below when the profile `.env` is known-good — reading `KEY=VALUE` in Python and calling the client API directly is a complete implementation of every step.

## Manual path (only if the script fails)

1. Resolve identity with `pterolib.discover_panels()` + `list_servers()`.
   Done when name + 8-char id match the owner request.
2. Read `/config/vonixguardian/config.json`.
   Done when `database.type` is known.
3. Copy that file to `/config/vonixguardian/config.json.bak-pre-mysql-<UTC>`.
   Done when write returns ok.
4. List panel databases with `include=password,host`. The credential is in a **relationship**, not the attribute map:

```text
GET /servers/<sid>/databases?include=password,host
  data[].attributes.host.address      -> db host      (NOT relationships.host)
  data[].attributes.host.port         -> 3306
  data[].attributes.name              -> real name, e.g. s8291_vonix_guardian
  data[].attributes.username          -> e.g. u8291_xxxxxxxxxxxx
  data[].attributes.connections_from  -> the remote/ACL you sent
  data[].attributes.relationships.password.attributes.password  -> the password
```

   A plain `GET /databases` (no include) exposes no `password` key at all, and `GET /databases/<id>` is `405` on this fork — the list route with both includes is the only read path.
   - IF count is 1: reuse it. Do not rotate unless password is missing.
   - IF count is 0: create `vonix_guardian` with `remote=<node public egress IP>`. Use the **response** name, not the name you sent. The create response carries name/username/host but **no password**; immediately re-query the list with `include=password,host` before proceeding, or you must delete the empty database and recreate it — safe only while VG is still on SQLite and nothing has ever connected.
   - IF count >= 2: STOP.

   Discover the egress IP by resolving the node hostname (`getent hosts us20.thegamehosting.com`) or from the default allocation IP in `attributes.relationships.allocations`; they matched on US20. Do not copy another node's ACL.
5. Write the same JSON back with only this `database` change:

```text
type = mysql
file = null
jdbcUrl = jdbc:mysql://<host>:<port>/<exact-name>
user = <panel username>
password = <panel password>
hikari = unchanged
```

   **Keep the JDBC URL credential-free.** VonixGuardian sets username and password on the Hikari config separately (`hc.setUsername(cfg.user())` / `hc.setPassword(cfg.password())` in `MysqlDao`), so the URL needs only host, port, and database. An older server's config may show `jdbc:mysql://user:password@host:port/db` — copying that shape fails whenever the generated password contains `@`, `:`, `/`, or `+`, because the URL parser splits on the first `@` and truncates the credential mid-password. The panel generates such passwords routinely (e.g. ending `…@.D`).

   Write the file over SFTP `put` (byte-exact), not `POST /files/write`.

6. Read the file back **over SFTP** and byte-compare against what you wrote.
   Done when the bytes are identical, `type=mysql`, `user` matches, `password` matches exactly, and `theme`/`actions`/`queue` are unchanged. A length check alone passes a password that was silently truncated at an `@` in the URL.
7. IF owner authorized start: send power `start` or `restart`.
8. After `Done (`, require all of:
   - `Booting VonixGuardian ... (db=mysql, ...)`
   - `VonixGuardian-MySQL - Start completed.`
   - `VonixGuardian online.`
   - `VonixGuardian bootstrap complete.`
9. IF any of those are missing, or you see `Failed to initialize pool`: STOP. Do not announce.

**Confirm the gate came from the boot you just started.** The grep target is a *downloaded* file, so a fetch issued before the restart lands the previous boot's log — which already contains `Done (`, `VonixGuardian online.`, and `bootstrap complete.`, and will show `db=sqlite` from the old boot beside a `db=mysql` expectation. Check that the log's first line timestamp is after your start command, and match the VG lines to that same boot (line-number order: `Done (` → `Booting VonixGuardian` → `VonixGuardian-MySQL - Start completed.`). Contradictory gate results across one log mean two boots are interleaved, not that VG half-initialised.

## ACL cheat sheet

| remote value | Use? |
|---|---|
| existing DB `connections_from` already set | YES — reuse it |
| wings public IP of this node | YES — create only if no DB exists |
| `172.18.0.%` / `172.17.0.%` | only if a previous create on this node proved it |
| `127.0.0.1` | NEVER |
| `%` | NEVER unless owner explicitly accepts public MySQL |

TGH known-good host: `108.181.101.219:3306` (shared panel MySQL host, reachable from multiple nodes). ACL is per-node and must be rediscovered each time — Linggango on US33 used `108.181.159.84` while a US20 server needed `108.181.91.184`. Re-check live values; never carry one node's ACL to another and never hard-code either into the config.

## Report

```text
Server: <name> <id> <panel>
Pre: type=<sqlite|mysql> state=<offline|running>
DB: count=<n> reused=<yes|no> created=<yes|no>
Config: backup=<remote path> type=mysql readback=<pass|fail>
Boot: db=mysql <pass|fail|not-started>
Announce: <sent message id | not-requested | blocked>
```

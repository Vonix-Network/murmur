# Postgres inspection without touching `/etc/venary.env`

The repo's `AGENTS.md` forbids reading any file containing secret values — that includes `/etc/venary.env`, `data/config.json` if populated, and any `*.env`. Reading them with `cat`/`grep`/file-read tools puts the secret on the transcript. Don't do it.

## TL;DR: peer auth as `postgres`, always

**Operator-stated standing rule (2026-06-19):** for all manual Postgres access on `servercheap`, use `sudo -u postgres psql -d <dbname>` (peer auth). Do not attempt to authenticate as the app's DB role (`venary_beta` / `tradurai` / etc.) using passwords sourced from `/etc/venary.env`. Reasons concretely seen in practice:

1. **Shell-quoting failures cascade silently.** `sudo bash -c '... PGPASSWORD=*** psql ...'` passes through three layers of variable expansion. A single misplaced quote yields `password authentication failed` and the failure looks identical to a real wrong password.
2. **Auth rate-limiting stacks.** Two or three bad-password attempts in close succession trip short-term auth_delay throttling that affects subsequent correct-password attempts too. You end up unable to verify your own writes for 30-60s.
3. **Stale credential drift.** `DATABASE_URL` was rotated out of `/etc/venary.env`; the file's source-of-truth shape is not stable across rotations.

Peer auth as the `postgres` Unix user has full access to every Venary DB and bypasses all three. It does not touch `/etc/venary.env`. There is no scenario where the app-role psql path is preferable for a human/agent invocation.

Instead:

## 1. Discover the live database name without reading the env file

```bash
sudo -u postgres psql -tAc "SELECT datname FROM pg_stat_activity \
  WHERE application_name LIKE '%node%' OR usename NOT IN ('postgres') GROUP BY datname;"
```

Returns the actual DBs the node services are connected to (e.g. `venary_beta`, `tradurai`). Works because Postgres exposes connected-DB metadata to the postgres superuser without revealing the credential the client used.

**Important fact about this host:** Venary connects to **`venary_beta`**, not `venary`. Easy to assume wrong.

## 2. Read-only inspection

```bash
sudo -u postgres psql -d <dbname> -tAc "<query>"
```

Examples:
- Check a migration ran: `SELECT id FROM schema_migrations WHERE id LIKE '015%';`
- Check a column exists: `SELECT column_name FROM information_schema.columns WHERE table_name='discord_tickets' AND column_name='intake_answers';`
- List tables: `\dt` via `psql -d <db>` interactively, or `SELECT tablename FROM pg_tables WHERE schemaname='public';`

## 3. NEVER do these (they leak secrets to the transcript)

- `cat /etc/venary.env`, `head`, `tail`, `grep`, `read_file` on env files / `*.pem` / `*.key`.
- `PGPASSWORD=*** psql …` — the value lands in argv and shell history.
- `psql 'postgresql://user:pass@…'` — connection string has the password.
- Echoing `process.env.X` for a secret-bearing key in any helper script.
- Reading `data/config.json` if it still has secret keys populated.

## 4. If you absolutely need to verify the app sees a value

Have the app log a redacted indicator (`X is set: true/false`) rather than retrieving the value. Or use Postgres's own metadata (`pg_stat_activity`, `pg_user`) which never leaks the password.

## 5. Sudo and service control

`sudo -u postgres psql …` is fine — it doesn't touch secrets. `systemctl restart venary` is fine. `systemctl show venary -p Environment` will leak the `EnvironmentFile`-loaded vars; **do not run it** with `-p Environment`. `-p ExecStart,WorkingDirectory` is safe.

## 6. Tables created as `postgres` superuser don't auto-grant to the app role

**This bit me on VeltBot deploy (2026-06-27).** Subagent ran `sudo -u postgres psql -d venary_beta -f 002_velt_bot_tables.sql` to create 6 new `velt_bot_*` tables. Verification with `sudo -u postgres psql …` showed everything fine. Then the app process connecting as `venary_beta` (the app role) hit `permission denied for table velt_bot_kb_embeddings` on the first INSERT.

Postgres tables inherit the OWNER, not a default ACL. A table created by `postgres` is owned by `postgres`; the app role has zero rights on it until explicitly granted. This is correct Postgres behavior — but easy to miss because `sudo -u postgres` verification is the same role that owns the new objects.

**The fix after creating any new table in `venary_beta`:**

```bash
sudo -u postgres psql -d venary_beta -c "
GRANT SELECT, INSERT, UPDATE, DELETE
  ON velt_bot_conversations, velt_bot_messages, velt_bot_kb_embeddings,
     velt_bot_rate_limits, velt_bot_audit, velt_bot_config
  TO venary_beta;
GRANT USAGE, SELECT
  ON SEQUENCE velt_bot_conversations_id_seq, velt_bot_messages_id_seq,
              velt_bot_kb_embeddings_id_seq, velt_bot_audit_id_seq
  TO venary_beta;
GRANT EXECUTE ON FUNCTION velt_bot_cleanup_rate_limits() TO venary_beta;
"
```

Three things to remember:
1. **Tables** need `SELECT, INSERT, UPDATE, DELETE` for a CRUD app role.
2. **Sequences** (from `BIGSERIAL` / `SERIAL`) need their own `USAGE, SELECT` grant — otherwise `INSERT` succeeds at row level then fails on the `nextval()`.
3. **Functions** (triggers, helpers) need `EXECUTE`.

**Smell test:** any migration that introduces `CREATE TABLE` / `CREATE SEQUENCE` / `CREATE FUNCTION` in this DB MUST end with matching `GRANT` statements for `venary_beta`. Make it part of the migration file itself so it doesn't drift.

**Even better — set default privileges once per DB role:**

```sql
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO venary_beta;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO venary_beta;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO venary_beta;
```

After this, future `CREATE TABLE` (or seq/fn) by `postgres` automatically grants the app role. One-time setup that prevents the whole class of failure. Run it once per DB on `venary_beta` and any other app DB on this host.

**Verification — confirm the grant landed:**

```bash
sudo -u postgres psql -d venary_beta -tAc "
SELECT grantee, privilege_type
FROM information_schema.table_privileges
WHERE table_name='<new_table>' AND grantee='venary_beta';
"
# Expect 4 rows (SELECT, INSERT, UPDATE, DELETE) for a CRUD app role.
```

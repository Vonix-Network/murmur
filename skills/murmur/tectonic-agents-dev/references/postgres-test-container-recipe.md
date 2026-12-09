# Secret-safe, loopback-only Postgres test-container recipe

Use this to prove migrations + RLS **live** on a throwaway PG16 without ever
exposing the DB or reading a password. Two STANDING OWNER RULES this enforces:
(1) never read/echo/SELECT a DB password; (2) any PG you start is loopback-only,
scram, strong random password.

## 1. Spin up loopback-only PG16 with a never-read random password

```bash
docker rm -f tecton-pgtest >/dev/null 2>&1
export PGTEST_PW="$(openssl rand -base64 24)"          # stays in the shell var only
docker run -d --name tecton-pgtest \
  -e POSTGRES_PASSWORD="$PGTEST_PW" -e POSTGRES_DB=postgres \
  -e POSTGRES_INITDB_ARGS="--auth-host=scram-sha-256" \
  -p 127.0.0.1:55432:5432 \                            # 127.0.0.1: — NOT 0.0.0.0
  postgres:16 >/dev/null 2>&1
sleep 4; for i in $(seq 1 15); do docker exec tecton-pgtest pg_isready -U postgres >/dev/null 2>&1 && break; sleep 1; done
```

**Prove it's loopback-only** (do this — the owner asked):
```bash
ss -ltn | grep 55432                                   # must show 127.0.0.1:55432, not 0.0.0.0
HOSTIP=$(hostname -I | awk '{print $1}')
timeout 3 bash -c "cat </dev/null >/dev/tcp/$HOSTIP/55432" 2>&1 || echo "refused on external IP (good)"
```

## 2. Create roles with random, never-read passwords

CRITICAL psql gotcha: **`-v` variable interpolation does NOT apply to `-c`** — it
only works for SQL read from **stdin or `-f` files**. So pipe the `CREATE ROLE`
via stdin, not `-c`:

```bash
export TADMIN_PW="$(openssl rand -base64 24)"; export TAPP_PW="$(openssl rand -base64 24)"
printf "CREATE ROLE tecton_admin LOGIN PASSWORD :'p' BYPASSRLS;" | \
  docker exec -i -e PGPASSWORD="$PGTEST_PW" tecton-pgtest psql -U postgres -d postgres -v p="$TADMIN_PW"
printf "CREATE ROLE tecton_app LOGIN PASSWORD :'p';" | \
  docker exec -i -e PGPASSWORD="$PGTEST_PW" tecton-pgtest psql -U postgres -d postgres -v p="$TAPP_PW"
# Verify roles by METADATA only — never select the password:
docker exec -e PGPASSWORD="$PGTEST_PW" tecton-pgtest psql -U postgres -d postgres -tAc \
  "SELECT rolname, rolbypassrls FROM pg_roles WHERE rolname LIKE 'tecton_%' ORDER BY rolname;"
```

`pgcrypto` needs superuser: `CREATE EXTENSION IF NOT EXISTS pgcrypto` as `postgres`
first, then `GRANT CREATE,CONNECT ON DATABASE postgres TO tecton_admin; GRANT ALL
ON SCHEMA public TO tecton_admin; GRANT USAGE ON SCHEMA public TO tecton_app;`
plus `ALTER DEFAULT PRIVILEGES FOR ROLE tecton_admin IN SCHEMA public GRANT
SELECT,INSERT,UPDATE,DELETE ON TABLES TO tecton_app;` (+ sequences).

## 3. Apply migrations as the admin role

```bash
docker cp control-plane/migrations tecton-pgtest:/migrations
for f in $(ls control-plane/migrations/*.sql | sort); do b=$(basename $f);
  docker exec -e PGPASSWORD="$TADMIN_PW" tecton-pgtest psql -U tecton_admin -d postgres \
    -v ON_ERROR_STOP=1 -f /migrations/$b >/dev/null 2>&1 || { echo "FAIL $b"; break; }; done
```

## 4. The live RLS attack test (the whole point)

Seed 2 tenants + a server each as admin. Then as the **non-privileged `tecton_app`**
role, per new tenant table, prove isolation:

```bash
# Tenant A writes + reads its own row:
docker exec -e PGPASSWORD="$TAPP_PW" tecton-pgtest psql -U tecton_app -d postgres -c \
 "SET app.current_tenant='<A>'; INSERT INTO server_status_history (...) VALUES (...); SELECT count(*) FROM server_status_history;"
# Tenant B cross-read → MUST be 0:
docker exec -e PGPASSWORD="$TAPP_PW" tecton-pgtest psql -U tecton_app -d postgres -c \
 "SET app.current_tenant='<B>'; SELECT count(*) FROM server_status_history;"
# Forged insert (B writes a row tagged tenant A) → MUST error:
#   ERROR: new row violates row-level security policy for table "..."
```

Pass = A sees its rows, B sees 0, forged insert blocked by `WITH CHECK`.

## 5. Tear down

```bash
docker rm -f tecton-pgtest >/dev/null 2>&1
```

## Gotchas seen

- `tenants` columns are `slug, display_name, tier, key_mode, trust` — NOT
  `name`/`plan`. Check `information_schema.columns` before seeding.
- `tenants.slug` has a `slug_grammar` CHECK — a 2-char slug like `ta`/`tb` is
  REJECTED (`violates check constraint "tenants_slug_grammar"`). Use ≥3-char
  slugs like `tenant-a`/`tenant-b`. And `tier` is an ENUM
  (`starter|community|operator|pro`) — an invalid value throws too. Failure
  chain seen this session: a silently-failed tenant seed (masked by `>/dev/null`)
  then surfaced as an FK error on the CHILD insert (`Key is not present in table
  "tenants"`). When that happens, re-run the seed with `-c` (not `>/dev/null`)
  and read the real error.
- Heredoc into `docker exec -i ... psql` sometimes swallows output; when in
  doubt use discrete `-c` calls and read `UPDATE 1` / `UPDATE 0` row counts.
- Reset/verification-token lifecycle is provable with the same rig: insert a
  hashed token, `UPDATE ... SET consumed_at=now() WHERE token_hash=$1 AND
  consumed_at IS NULL AND expires_at>now() RETURNING user_id` → `UPDATE 1` first
  time (valid), `UPDATE 0` second time (single-use) and for an expired token.

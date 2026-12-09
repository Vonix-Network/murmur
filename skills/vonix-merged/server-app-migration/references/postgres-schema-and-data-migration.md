# Moving a Postgres schema and its data into a new database

Use when an app is being split out (`venary_prod.discord_*` → `vonix_bot`), or when
a service port needs its own database instead of sharing the incumbent's. Goal:
identical column names, types, defaults, sequences and constraints, with every row
accounted for.

## Generate the schema; never retype it

Hand-writing DDL for 40 tables produces a schema that is *almost* right — one
`bigint` where the source had `text`, one missing default — and the port then fails
in a place that looks like a code bug.

```bash
ssh <host> 'sudo -u postgres pg_dump -d <src_db> --schema-only \
  -t "<prefix>_*" --no-owner --no-privileges' > raw.sql
```

Then make it portable and idempotent (drop the `\restrict`/`SET`/`COPY` preamble,
add `IF NOT EXISTS`):

- `CREATE TABLE public.` → `CREATE TABLE IF NOT EXISTS `
- `CREATE SEQUENCE public.` → `CREATE SEQUENCE IF NOT EXISTS `
- `CREATE INDEX public.` / `CREATE UNIQUE INDEX public.` → `IF NOT EXISTS`
- `ALTER SEQUENCE public.` → `ALTER SEQUENCE `; `OWNED BY public.` → `OWNED BY `
- `ALTER TABLE ONLY public.` → `ALTER TABLE ONLY `

**Keep the `ALTER TABLE ... ADD CONSTRAINT` statements whole.** A filter that drops
lines starting `ALTER TABLE` to "clean up ownership" also drops the primary keys,
unique constraints and foreign keys — leaving tables that accept duplicate rows and
break every `RETURNING`-based counter. Count them after generating
(`grep -c 'ADD CONSTRAINT'`) and expect a number in the hundreds, not zero.

Grep for `public.`-prefixed statements is not enough: `pg_dump` emits some
`CREATE INDEX` lines **without** the schema qualifier, so a rule that only rewrites
`CREATE INDEX public.` leaves those bare and they collide on re-apply
(`relation "idx_..." already exists`) while every other index looks guarded. Rewrite
with `^CREATE (UNIQUE )?INDEX (?!IF NOT EXISTS)` anchored on the statement, not on the
qualified form, and assert the guarded count equals the total statement count.

## `IF NOT EXISTS` does not guard a constraint

This is the trap that breaks a service that re-applies its schema on boot.
`CREATE TABLE IF NOT EXISTS` skips the table, but the following
`ALTER TABLE ... ADD CONSTRAINT` runs **unconditionally**, so the second apply dies
with `multiple primary keys for table "..." are not allowed` — and the whole
`batch_execute` aborts, which means a service that was fine on first start refuses
to start on its second.

The first apply succeeding is exactly what hides this: a fresh database has no
constraints to collide with. Apply the schema twice before trusting it.

Wrap each constraint in a guarded block:

```sql
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '<constraint_name>') THEN
    ALTER TABLE ONLY <table> ADD CONSTRAINT <constraint_name> ...;
  END IF;
END $$;
```

Automate the wrap by matching `^ALTER TABLE ONLY (\S+)$` followed by a line
containing `ADD CONSTRAINT`, collecting the statement up to its terminating `;`,
and extracting the name from `ADD CONSTRAINT (\S+)` — that last part is what makes
the `pg_constraint` lookup correct, and hand-writing names invites a typo that turns
the guard into a no-op.

Verify by applying three times to a scratch database and requiring zero errors each
time:

```bash
sudo -u postgres psql -q -c "CREATE DATABASE schema_probe OWNER <role>"
for i in 1 2 3; do sudo -u postgres psql -d schema_probe -q -v ON_ERROR_STOP=1 \
  -f schema.sql 2>&1 | grep -ci error; done
sudo -u postgres psql -q -c "DROP DATABASE schema_probe"
```

Do this per schema file, not just the big one: a second `presence.sql`-style file
loaded on the same boot is its own failure if it was not regenerated the same way.
**A `/tmp` copy of the schedule is not the file you edited** — `scp` the current
source over before testing, or you will "prove" the old version still fails.

## A foreign key can span only one database

Splitting a schema out means any FK pointing at a table that stays behind is now
invalid. `pg_dump` emits it and the apply fails with
`relation "public.users" does not exist`.

Do not delete the column — the caller still reads it. Replace the FK with a
documented note naming what used to enforce it and who enforces it now (usually the
caller, which only writes an id it just authenticated). Record whether the table had
rows at migration time: dropping a constraint on an empty table loses nothing, and
saying so is what makes the decision reviewable.

## Loading data: one transaction, deferred constraints

A per-table load **cannot work** and the failure is easy to misread as a data
problem:

- Truncating a parent while a child references it fails with
  `cannot truncate a table referenced in a foreign key constraint`.
- Loading a child before its parent fails with
  `violates foreign key constraint ... Key (id)=(N) is not present`.
- **A topological sort does not save you when the schema has a cycle.** Two tables
  that reference each other (a parent/latest-revision pair is the usual shape) admit
  no load order at all.

**Detect the cycle before designing the load, not after it fails.** One query finds
every FK edge; a cycle in that graph is the thing that rules out ordering:

```sql
SELECT conrelid::regclass::text AS child, confrelid::regclass::text AS parent
FROM pg_constraint WHERE contype = 'f' AND connamespace = 'public'::regnamespace
ORDER BY 1;
```

If you see `a -> b` and `b -> a`, stop trying to sequence the COPY statements — go
straight to deferred constraints. Discovering this by trial produces a misleading error
first (the FK violation names ONLY the child row, so it reads as corrupt source data;
confirm the row exists in the source database before believing that).

The fix is to stop trying to order the load and validate the *set* instead:

1. Make every `FOREIGN KEY` constraint `DEFERRABLE INITIALLY IMMEDIATE` in the
   generated schema. Do this to FK lines only — primary keys and uniques stay as-is.
2. Load in **one** transaction on **one** connection:

```sql
BEGIN;
SET CONSTRAINTS ALL DEFERRED;
TRUNCATE public."t1" CASCADE;   -- every table, alphabetically is fine
...
\copy public."t1" FROM '/work/t1.tsv'
...
COMMIT;
```

`SET CONSTRAINTS ALL DEFERRED` is a no-op on non-deferrable constraints, so the
schema change is what makes it work — verify
`SELECT count(*) FROM pg_constraint WHERE contype='f' AND condeferrable` returns the
full FK count before running the load.

If any `\copy` fails the transaction rolls back and the destination is left **empty**
rather than half-populated. A half-loaded ticket system is worse than an empty one.

## `\copy` writes as the postgres user

The work directory must be writable by `postgres`, not by root:

```bash
WORK=/tmp/migrate-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$WORK"
chown postgres:postgres "$WORK"
chmod 700 "$WORK"
```

A root-owned `0700` work dir makes every `\copy ... TO` fail with
`Permission denied` — and because the error goes to a per-table `.err` file while the
verification step only compares counts, the whole run reports **zero rows in every
table**. That reads as "the migration did nothing" rather than as a permissions
failure. Surface read errors on stdout, not only into a file.

## Realign sequences or the first insert collides

`COPY` writes explicit ids and never advances the sequence. After loading:

```sql
SELECT setval(pg_get_serial_sequence('public."t"','id'),
              COALESCE((SELECT MAX(id) FROM public."t"), 0) + 1, false)
```

Verify `last_value` is **greater** than `MAX(id)`, per table. A mismatch shows up
later as a duplicate-key error on the first real write after cutover.

## Verification that is not the migration's own report

A script that prints "all tables match" is checking itself. Independently:

```sql
-- counts per table, source vs destination
-- orphan checks against each FK
SELECT count(*) FROM child c WHERE NOT EXISTS (SELECT 1 FROM parent p WHERE p.id=c.parent_id);
-- sequence headroom
```

Report the counts with their names (the large tables are the reassuring ones —
hundreds of thousands of audit rows moving intact is the evidence) and state zero
orphans explicitly.

## Ship the script you actually edited

A scripted edit whose anchor string does not match changes nothing and reports
success. Shipping it then re-runs the *old* script and produces the previous
behaviour, which reads as "my fix didn't work".

After every scripted edit, assert the new marker exists before copying:

```bash
grep -c 'SET CONSTRAINTS ALL DEFERRED' script.sh   # must be >= 1
sha256sum script.sh                                 # compare both ends
```

And after `scp`, verify the hash on the far side matches. A silent no-op edit plus an
unchanged remote file is indistinguishable from a logic bug until you diff them.

## Reading a token out of another service's config

When the credential lives in a JSON config rather than an env file, do not print it
and do not put it on a command line:

```bash
TOKEN=$(python3 -c "import json;print(json.load(open('/path/config.json'))['section']['tokenKey'])")
export TOKEN   # or pass via a wrapper script that reads it into the environment
```

Then have the consuming program read it **from the environment**. `ps aux` exposes
argv, so a token passed as an argument is a token in the transcript. Print only its
length and a short prefix when you need to prove which one was loaded.

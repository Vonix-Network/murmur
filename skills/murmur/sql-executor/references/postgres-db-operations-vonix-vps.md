<!-- part of the murmur merged skill 'sql-executor' (cluster OC11); extracted verbatim from the merged body for on-demand loading -->

## Postgres DB Operations (Vonix VPS)

The Hermes `postgres-db-operations` skill (SKILL.md followed by its `references/duplicate-index-retirement.md`) is carried here verbatim; its title headings are replaced by the headings of this section and its subsections.

### When to Use

Load this skill for any `psql`/`pg_dump` work on the VPS Postgres instance: diagnosing queries that suddenly became 10–100× slower, reclaiming after ingest/refresh churn, or retiring stale/migration databases. One shared instance serves venary_prod and (historically) sibling databases; the instance is small (1.6 GB RAM box), so memory pressure is the default suspect before query plans.

### Safe retirement of stale databases (dump → verify → drop → archive)

Never drop a database on a count or a name alone. The gate below catches dump-path permission errors AND failed dumps before any destruction — a "dropped 0 of N" run is a SUCCESS when the gate worked.

1. **Enumerate with sizes**: `SELECT datname, pg_size_pretty(pg_database_size(datname)) FROM pg_database WHERE datistemplate=false`.
2. **Filter by an explicit prefix pattern; always skip protected names** (`venary_prod`, `postgres`, `template*`). Never drop by a bare list or a user-supplied name without the pattern check.
3. **Dump where the postgres OS user can write.** `pg_dump` runs as `postgres`; `/root` is 0700 so a dump target there fails `Permission denied` — which reads like a failed dump, not a staging mistake. Stage under `/var/backups/` (owned by postgres), archive to `/root` AFTER the drop.
4. **Verify the dump is real**: bytes > 1024 AND `pg_restore -l <dump> | grep -c 'TABLE DATA'` ≥ 1. A verify failure is a HALT — never force-drop.
5. **Distinguish empty vs failed**: query the target directly — `SELECT count(*) FROM pg_stat_user_tables` and `SELECT coalesce(sum(n_live_tup),0) FROM pg_stat_user_tables`. 0/0 = genuinely empty shell (droppable after the same verify); anything else with a failed dump = skip.
6. **Terminate backends then drop**: `SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='<db>'`, then `DROP DATABASE "<db>"`.
7. **Archive only after successful drop** (mode 600), then report: dropped count, remaining dbs, total size, disk, and the exact failures list. Read back the remaining list with `SELECT ... WHERE datname LIKE 'mig_%'`.

Why this order: the dump is the only copy; verifying it BEFORE dropping means a permission or disk failure costs a no-op, not a lost database. A failed first run that dropped nothing is the gate working — say so instead of "fixing" it by skipping verification.

### Sudden query latency (10–100× slower)

Order of checks, cheapest first:

1. `free -m` + `vmstat 1 5` — swap saturation is the usual cause on a small box, not query plans. If swap is near max, a trivial `SELECT count(*)` on a big table will take tens of seconds while the machine thrashes.
2. `pg_stat_activity`: stuck queries with `wait_event_type` NULL = CPU-bound; `Lock` = contention (nobody is waiting = not a lock problem).
3. **Dead tuples from ingest/refresh churn inflate reads**: `SELECT relname, n_dead_tup, n_live_tup FROM pg_stat_user_tables ORDER BY n_dead_tup DESC`; then `VACUUM (ANALYZE) <hot tables>` (a handful of tables, not the whole cluster). Measure again after.
4. Use a trivial `count(*)` on the largest materialized view as a before/after speed probe (40 s → 20 ms after vacuum on this box).
5. Rebuild materialized views ONLY via `REFRESH MATERIALIZED VIEW CONCURRENTLY` (needs a unique index) — `DROP` + `CREATE` leaves a window where every read 500s. If `CONCURRENTLY` fails (unpopulated/missing unique index), do a blocking refresh and log it, never keep a dropped view.

### Small-box memory rules

- `shared_buffers` ≈ 15% of RAM is normal; it is resident even when partly unused. Don't confuse it with a leak.
- Every database on the instance costs catalog cache in shared memory — retiring unused databases frees disk AND cache pressure, which shows up as page-cache hits for the live corpus.
- Multi-database leftovers from migrations are the usual bloat: same day, lots of transactions, nothing since. Confirm by `xact_commit` + `stats_reset` in `pg_stat_database` before treating them as disposable.

### An embedded schema re-applied at boot must be idempotent

When an application ships its schema in the binary (`include_str!`) and applies it
on every start, "mostly idempotent" means the second restart after deploy refuses
to start. `CREATE TABLE IF NOT EXISTS` guards tables only — it does **not** guard
the statements that follow:

| Statement | Guard needed |
|---|---|
| `CREATE TABLE` | `IF NOT EXISTS` |
| `CREATE INDEX` / `CREATE UNIQUE INDEX` | `IF NOT EXISTS` |
| `ALTER TABLE … ADD CONSTRAINT` | a `DO` block checking `pg_constraint` |

Constraints need the explicit block because there is no `IF NOT EXISTS` form:

```sql
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '<name>') THEN
    ALTER TABLE ONLY <table> ADD CONSTRAINT <name> PRIMARY KEY (id);
  END IF;
END $$;
```

A `pg_dump`-sourced schema carries `ADD CONSTRAINT` lines separately from their
`ALTER TABLE ONLY <table>` header, so a naive filter that strips headers leaves
orphaned `ADD …` fragments and a syntax error — filter whole statements, not lines.

Prove idempotency against a scratch database, not against production:

```bash
psql -d scratch -f schema.sql && psql -d scratch -f schema.sql && psql -d scratch -f schema.sql
```

Require zero errors in every pass. One pass proves it parses; three prove it can
be re-applied.

**Re-ship the file before re-testing it.** A `scp` that ran earlier in the session
leaves the target holding an OLD copy, and testing "the fixed schema" against it
reproduces the original failure exactly — which reads as the fix not working.
Compare hashes (`sha256sum` both sides) or re-copy immediately before the test, and
say which file you tested. This cost a full debug cycle: the local file was correct
and the host still held the pre-fix version.

### Ownership decides whether a query returns rows or nothing

Tables created by `postgres` and read by the application role return
`permission denied` — and a best-effort caller that swallows the error then returns
an EMPTY result set, which reads as "no data" rather than "no access". After
restoring or generating a schema, normalise ownership before believing any count:

```sql
ALTER TABLE <t> OWNER TO <app_role>;   -- per table, or a DO block over pg_tables
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO <app_role>;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO <app_role>;
```

Verify with `SELECT tableowner, count(*) FROM pg_tables WHERE schemaname='public' GROUP BY tableowner`
and require one row naming the app role.

#### Materialized views are NOT covered by `GRANT … ON ALL TABLES`

A materialized view is its own ACL object. `GRANT SELECT ON ALL TABLES IN SCHEMA public`
reaches tables and ordinary views but **skips `relkind='m'`**, so an app role granted
"everything" still cannot read the one precomputed card/materialized table the fast path
depends on. Grant it by name:

```sql
GRANT SELECT ON <matview> TO <app_role>;
SELECT has_table_privilege('<app_role>','<matview>','SELECT');   -- must be t
```

Enumerate what exists before trusting a blanket grant, because a missing matview grant is
invisible in the schema dump:

```sql
SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relkind='m' AND n.nspname='public';
```

#### The application wrapper usually collapses the real error — read the server log

A data tool that answers "could not reach the database" is reporting a class, not a cause.
Client wrappers commonly stringify only the outer error (`database error: {inner}` where the
driver's own Display is a bare `db error`), so the actionable message exists **only** in the
Postgres log:

```bash
grep -iE 'error|fatal|permission denied|syntax error' /var/log/postgresql/postgresql-*-main.log | tail
```

That log line names the role and the object — `nyx_reader@venary_prod ERROR: permission
denied for materialized view <name>`. Without it the source reads as correct, because every
statement and every parameter binding really is correct.

**Why this misleads for a long time:** the failure is data-shaped and looks intermittent.
Different code paths touch different relations, so single-word queries (which may resolve
from a plain FTS table) succeed while multi-word ones (which fall through to the card
matview) fail — inviting a hunt through query text that is entirely valid. When a tool's
success tracks the *query shape* rather than the data, check object privileges before
touching the SQL.

**Privileges are one cause of that symptom; query-text shape is the other.** `to_tsquery`
parses its argument as an OPERATOR EXPRESSION, not as prose: passing a bare multi-word string
is a syntax error rather than a phrase search.

```sql
SELECT to_tsquery('english', 'claws berk');    -- ERROR: syntax error in tsquery
SELECT to_tsquery('english', 'claws | berk');  -- OR terms  (what a query builder should emit)
SELECT websearch_to_tsquery('english', 'claws berk');  -- phrase-safe, accepts raw user text
```

The tell is that single-word queries work and multi-word ones fail on the same table and
the same role — identical to a missing grant. Separate them by running the failing statement
under the app's own role with both forms: if the OR-joined form returns rows, the bug is in
the query builder, not the ACL. Check the Postgres log for which of the two it actually said
(`syntax error in tsquery` vs `permission denied`) rather than inferring from the tool's
error string.

#### A shared SQL constant drifts when two call sites bind it differently

Declaring SQL as constants and reusing one across features is fine; binding it from two
places is where it breaks. A constant with a positional `$4` pack filter called once with
four bindings and once with three fails at runtime with
`expected 4 parameters but got 3` — and only on the call site nobody exercised.

- **Grep every use of a shared constant before editing it**, and read the bind array at
each site rather than assuming they match.
- Prefer binding an explicit empty value for a filter the caller does not scroll by
  (`&no_pack` as `""`) over adding a second near-identical constant; one query stays
  consistent and the cross-scope case is stated in the call.
- A tool that composes several statements fails entirely if any one of them misbinds, so a
  partial-parameter bug reads as "the whole tool is broken".

### Migrating tables that carry a foreign-key cycle

The Venary `discord_*` schema contains a cycle (`discord_applications` ↔
`discord_application_revisions`), so **no load order satisfies every constraint**
— a topological sort cannot exist. Per-table loading also fails on the first child
table, because `TRUNCATE` refuses while a parent still references it.

The working shape is one transaction with deferred constraints:

1. Make every FK `DEFERRABLE INITIALLY IMMEDIATE` in the schema.
2. `BEGIN; SET CONSTRAINTS ALL DEFERRED;` then `TRUNCATE … CASCADE` every table
   and `\copy … FROM` every file, then `COMMIT`.
3. Integrity is validated **as a set** at commit, which is the check that matters:
   are the referenced rows present by the time the transaction ends.

A cross-database foreign key cannot exist. `pg_dump` will emit
`REFERENCES public.<table>` for a parent that lives in another database; keep the
column and its index, drop the constraint, and say in a comment that the caller
enforces it.

**Sequences must be moved ahead of `max(id)` after a bulk load** or the next insert
collides:

```sql
SELECT setval(pg_get_serial_sequence('<table>','<col>'),
              COALESCE((SELECT MAX(<col>) FROM <table>), 0) + 1, false);
```

**The COPY target directory must be writable by the `postgres` user.** A
root-owned `mkdir` work dir makes every `\copy` fail `Permission denied` while the
script reports zero rows copied — which reads as "nothing to migrate" rather than
a permissions problem. `chown postgres` the work dir, or stage under
`/var/backups/` which already is.

### Derive the migration table set from the CONSUMERS, not from a name prefix

A migration scoped to a name pattern (`discord_*`, `mc_*`) silently leaves out
every table the new app reads that does not share the prefix. The failure mode is
not an error — it is an **empty panel**: the table does not exist, the best-effort
caller swallows the error, and the UI renders zero with no indication anything is
missing. Measured: a bot migration copied 41 `discord_*` tables and left
`donation_ranks` / `donations` / `user_ranks` behind, so the supporters surface
showed no ladder and zero totals while every other panel populated correctly.

- **Enumerate the table set by reading the new code's queries**, then diff that
  against what exists in the target. The prefix is a summary someone wrote down,
  not the contract.
- **A missing table looks exactly like an empty table** to a swallowed-error
  caller. `SELECT count(*)` against a non-existent relation returns
  `ERROR: relation … does not exist` only if the caller surfaces it; make every
  migration verification query the target's `information_schema` first.
- Cross-database FKs on those late-added tables need the same treatment as the
  original set — keep the column, drop the constraint, document it in the schema
  file, and re-apply the file to prove it is still idempotent.

### A row-count match does not prove a value migration

When the source service keeps running during and after the bulk copy, rows
migrate once and then **drift**. Counts match (`771 = 771`) while mutable columns
differ, because the old service wrote to both sides unevenly — a player earned XP
on the old side after the copy and it never reached the new one.

- After any cutover, re-sync **values**, not just rows, with an upsert on the
  primary key (`ON CONFLICT … DO UPDATE SET`), never a truncate — the target may
  already hold newer writes of its own.
- Verify with an aggregate comparison that includes a value sum and a max
  (`COUNT(*), SUM(xp), MAX(level)`), not `COUNT(*)` alone. The count is what hides
  the drift.
- Do this as its own step after the source goes quiet; running it while both sides
  are live just moves the drift around.

### Rotating a shared role password

A role password is not one service's secret. `venary` backs `venary.service`,
`vonix-bot`, and `vonix-webapp` (databases `venary_prod` and `vonix_bot`), so the
rotation is a multi-consumer cutover with a rollback, not a single `ALTER ROLE`.

1. **Enumerate consumers from the units, not from a grep of `/etc`.**
   `systemctl show -p EnvironmentFiles <unit>` gives the real env files; a broad
   `grep -r` over `/etc /opt /var/www` hangs long enough to look like a dead host.
   Confirm the role name from the connection strings (`user=…`), because the
   database name is often not the role name — `vonix_bot` is a database owned by
   `venary`, and there is no `vonix_bot` role at all.
2. **Back up every env file** to a mode-700 dir before touching any of them.
3. **`ALTER ROLE`, then prove the role hash actually changed:**

   ```sql
   select rolpassword from pg_authid where rolname='venary';
   ```

   Read it before and after and require the value to differ. The command's exit
   status is not evidence — see the stdin trap below.
4. **Prove the NEW credential authenticates before rewriting anything:**
   `PGPASSWORD="$NEW" psql -h 127.0.0.1 -U <role> -d <db> -Atc 'select 1'`.
   Only then rewrite the env files, requiring exactly one occurrence per file.
5. **Restart every consumer, verify active, and only then declare success.**
   On failure restore the backed-up env files AND the old password together, or
   the services come up holding a credential the server rejects.
6. **Verify the old password is dead** by connecting with it and expecting
   `password authentication failed`. Then report connection counts from
   `pg_stat_activity` per database.

#### The trailing `</dev/null` discards a piped statement

```bash
printf "ALTER ROLE x PASSWORD '%s';\n" "$NEW" | sudo -u postgres psql -q   # correct
printf "ALTER ROLE x PASSWORD '%s';\n" "$NEW" | sudo -u postgres psql -q </dev/null  # SQL never read
```

The redirect is applied after the pipe, so psql reads empty stdin and exits **0**.
Anything guarded by `&&` then runs and prints a success line, the env files get the
new password, and every service dies on `password authentication failed` while the
log says the alter succeeded. Never report a mutation from an exit code alone, and
never add a stdin redirect to a command whose input is a pipe.

#### A root-owned temp file is unreadable by `postgres`

`mktemp` in `/root` then `sudo -u postgres psql -f $F` fails `Permission denied` —
the same ownership trap as a dump target. Either pipe the statement in with no
redirect, or stage the file where `postgres` can read it. When a `-f` invocation
reports permission denied, the role password is unchanged, so nothing is half-applied.

#### A service that failed five times stays failed after the fix

systemd's default `StartLimitBurst=5` means the unit enters `failed` and does NOT
retry when you restore the config. `systemctl reset-failed <unit>` then `start`.
Without it, "I fixed the env file and it's still down" reads as the fix being wrong.

Apply this to every shared secret: find all consumers first, verify the server-side
change independently, prove the new credential connects, and keep a paired rollback.

### Verify by read-back

After any DDL, read the state back with direct psql queries (remaining count, protected DB still present, total size, archive listing) — never report from exit codes alone.

For owner-authorized redundant-index retirement, follow `references/duplicate-index-retirement.md`, carried verbatim as "Duplicate PostgreSQL index retirement" below: pin exact definitions, baseline the real application path, use sequential concurrent drops, and verify catalog state, rows, payloads, and latency after each effect.

#### Capturing a value into a shell variable: `-Atc` still prints the command tag

`-t` suppresses headers and row padding, not the `INSERT 0 1` / `UPDATE 1` / `DELETE 1`
tag. So the obvious one-liner silently poisons the variable:

```bash
ID=$(psql -Atc "INSERT INTO t (...) VALUES (...) RETURNING id;")   # -> "7\nINSERT 0 1"
psql -Atc "SELECT * FROM t WHERE id=$ID;"                          # syntax error at "INSERT"
```

The follow-on failure names `INSERT`, not the capture, so it reads as a malformed query
rather than a dirty variable — and every later statement in the block fails the same way.

Use `-q` as well as `-At` for any command whose **output you consume**:

```bash
ID=$(psql -Atq -c "INSERT INTO t (...) VALUES (...) RETURNING id;" | tr -d '[:space:]')
```

- `-q` drops the command tag; the `tr -d '[:space:]'` guards against a trailing newline
  reaching the next query.
- Prefer `-c "... RETURNING ..."` over parsing anything else, and prefer `RETURNING` over a
  follow-up `SELECT MAX(id)` — the latter races any concurrent writer.
- When a block of psql calls starts failing on keywords you did not type, echo the variable
  (`echo "id=[$ID]"`) before editing the SQL. The bug is upstream of the query.

### Duplicate PostgreSQL index retirement

Use this procedure for an owner-authorized cleanup of redundant production indexes. It is a reversible R3 DDL operation, not a routine space-reclamation shortcut.

#### 1. Pin the target and the effect

Record the database, schema, table, exact candidate index names, retained indexes, owner authority, rollback definitions, stop conditions, and whether the operation is one drop or a sequence. Never select indexes by a display name, size, or user-supplied list alone.

Read the live catalog first:

```sql
SELECT n.nspname,
       c.relname AS index_name,
       pg_get_indexdef(c.oid) AS definition,
       pg_size_pretty(pg_relation_size(c.oid)) AS size,
       i.indisvalid,
       i.indisready
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN pg_index i ON i.indexrelid = c.oid
WHERE n.nspname = 'public'
  AND c.relname IN ('candidate_a', 'candidate_b', 'retained_index')
ORDER BY c.relname;

SELECT indexrelname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
WHERE relname = 'target_table'
ORDER BY indexrelname;
```

Compare access method, key expression or columns, operator classes, predicate, included columns, and uniqueness—not only the apparent size. Two definitions that differ only by index name are exact duplicates. A generated-column GIN index and an expression GIN index may be semantically similar but are not interchangeable to the planner; preserve the one the actual query path uses unless a fresh plan proves otherwise.

Record the exact `CREATE INDEX` definitions before any effect. If `pg_stat_statements` is unavailable, say that exact callers cannot be enumerated; do not turn the absence of that evidence into a claim of zero usage.

#### 2. Establish a real pre-effect gate

Identify the production query path from source and live routing. Baseline representative user requests against the real public or operator-approved endpoint, not a mock. For each query, capture at least five HTTP statuses, canonical JSON payload hashes, result totals, result cardinality, and timings. Require all baseline payload hashes to agree before the first drop.

Use canonical JSON for comparisons so key order does not create false differences:

```python
canonical = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
payload_hash = hashlib.sha256(canonical).hexdigest()
```

Also capture the exact table row count, candidate/retained `indisvalid` and `indisready` flags, and total index storage. Define a stop threshold before the effect (for example, any payload change, non-2xx response, invalid retained index, row-count change, or latency above a bounded multiple of the baseline median).

A successful `EXPLAIN` for a synthetic expression is supporting evidence, not application verification. Run it to understand the planner, but keep the endpoint payload and latency gate authoritative for the user path.

#### 3. Apply one concurrent drop at a time

Use one schema-qualified statement per session, outside an explicit transaction:

```bash
ssh host "sudo -u postgres psql -X -d database -v ON_ERROR_STOP=1 \
  -c 'DROP INDEX CONCURRENTLY IF EXISTS public.candidate_a;'"
```

Do not combine concurrent drops in one transaction or run them in parallel on the same table. After each statement, immediately inspect the catalog. The target must be absent, every retained index must be valid and ready, and the row count must be unchanged before proceeding.

#### 4. Verify after every effect

Repeat the endpoint samples and compare each canonical payload hash to the pre-effect baseline. Recheck HTTP status, totals, cardinality, median timing, retained index validity/readiness, row count, and index storage. Stop before the next drop on any failed gate; do not rely on the `DROP INDEX` exit code alone.

After the final drop, re-read all remaining definitions and run the representative query plan again. Report separately what was measured, what remained unenumerated, and what was not tested. Do not claim that an unchanged endpoint proves every historical caller is unaffected.

#### 5. Recover safely from an interrupted operation

A failed or interrupted concurrent drop leaves the effect state unknown until the catalog is read. Before any retry or next step, inspect `pg_class` and `pg_index`:

- If the target is present and valid/ready, stop and preserve it; the drop did not complete.
- If it is present but invalid or not ready, stop, remove that invalid relation with `DROP INDEX CONCURRENTLY`, then recreate it concurrently from the saved definition.
- If it is absent, recreate it concurrently from the saved definition before continuing, unless the owner explicitly authorizes leaving it absent and the full post-drop gate has passed.

Recreate with `CREATE INDEX CONCURRENTLY`, using the exact original name and definition. Never use a plain blocking `CREATE INDEX` as an automatic rollback on a live table. Verify `indisvalid`, `indisready`, endpoint behavior, and timing after recovery.

#### Pitfalls

- **Do not drop all similar-looking indexes from a size report.** A generated-column index can be the only usable index for one caller even when an expression index appears equivalent; compare the actual predicates and plans.
- **Do not infer safety from `idx_scan` alone.** A zero or low count may reflect a reset statistic window, while a high count does not identify the caller; pair it with source/query-path inspection and a bounded live endpoint gate.
- **Do not treat a 200 response as sufficient read-back.** A route can return a valid error envelope or an empty result set; compare canonical payload hashes and expected totals.
- **Do not call a failed concurrent DDL harmless.** Concurrent operations can leave an invalid catalog entry or complete before the wrapper reports an error; inspect the catalog before retrying.
- **Do not mix database cleanup with an unrelated application deploy.** Keep the SQL effect, application candidate, rollback handles, and acceptance records separately attributable.
```
```

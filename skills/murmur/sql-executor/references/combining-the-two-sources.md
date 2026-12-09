<!-- part of the murmur merged skill 'sql-executor' (cluster OC11); extracted verbatim from the merged body for on-demand loading -->

## Combining the two sources

- Read-only exploration, schema discovery, and one-off reads: follow "SQL Executor (ZeroClaw registry)" below.
- Anything touching `pg_database`, `pg_stat_activity`, `VACUUM`, migrations, ownership, roles, or indexes:
  follow "Postgres DB Operations (Vonix VPS)" below, which adds the read-back and gate rules those operations need.
- Both parts share the same read-only guard, heredoc execution, and confirm-before-mutate rules; the VPS
  paths add instance-level procedures on top of that contract.

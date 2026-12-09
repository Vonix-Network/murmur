<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Enumerate the real types before writing a decode

```sql
SELECT table_name || '|' || column_name || '|' || data_type
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;
```

Three categories matter:

| Category | SQL type | Rust target | Note |
|---|---|---|---|
| Counts | `bigint` | `i64` | `COUNT(*)` is always bigint |
| Flags | `integer` (0/1) | `i32`, compare `!= 0` | almost never real `boolean` |
| Sums | `numeric` | cast `::bigint` in SQL | `SUM(int4)` widens to numeric |
| Time | `timestamptz` | `to_char(...)::text` | binary format needs a cargo feature |

A `SELECT pg_typeof(SUM(col))` settles the aggregate question in one query
instead of a rebuild cycle.

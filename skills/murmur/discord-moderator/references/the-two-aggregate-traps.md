<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## The two aggregate traps

`SUM()` over an `integer` column returns `numeric`. No integer Rust type decodes
it, and the panic looks identical to an int4/i64 mismatch. Cast in the query:

```sql
SELECT COUNT(*), COALESCE(SUM(xp), 0)::bigint FROM discord_levels
```

`timestamptz` needs the `with-chrono-*` feature to decode natively. Without it, a
hand-rolled `FromSql` impl that parses the text form panics on the binary wire
format instead — the impl looks right and never runs on the bytes it receives.
Select text and skip the problem:

```sql
SELECT to_char(date_trunc('day', bucket_utc), 'YYYY-MM-DD"T"HH24:MI:SS') AS b
```

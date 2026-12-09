<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Schema audit before writing any query

Both directions bite, and both fail at runtime:

```sql
SELECT table_name || ':' || string_agg(column_name || ' ' || data_type
         || CASE WHEN is_nullable='YES' THEN '?' ELSE '' END, ', '
         ORDER BY ordinal_position)
FROM information_schema.columns
WHERE table_schema='public' AND table_name IN ('t1','t2')
GROUP BY table_name;
```

Read the output for three things at once: the real column NAMES, which are
`integer` 0/1 rather than `boolean`, and whether a `revision_id` or similar
versioning column exists. `scripts/check-bot-schema.py` and
`scripts/check-bot-types.py` automate the column and type halves of this.

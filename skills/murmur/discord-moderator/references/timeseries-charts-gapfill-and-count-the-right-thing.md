<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Time-series charts: gap-fill, and count the right thing

A per-server player chart built on sparse buckets is wrong in two independent ways,
and both look like "bad data".

**Count concurrency, not distinct visitors.** `COUNT(DISTINCT username)` inside a
30-minute bucket counts a player once whether they played two minutes or the whole
half hour, so a busy evening and a brief login look identical. Take the peak of the
per-minute counts:

```sql
SELECT server_id, b, MAX(cnt)
FROM (
  SELECT server_id,
         EXTRACT(EPOCH FROM date_bin(make_interval(mins => $3),
                                     minute_ts::timestamptz,
                                     '1970-01-01'::timestamptz))::bigint AS b,
         COUNT(DISTINCT username) AS cnt
  FROM mc_player_minutes
  WHERE minute_ts >= $1 AND minute_ts <= $2
  GROUP BY server_id, minute_ts
) per_minute
GROUP BY server_id, b ORDER BY server_id, b;
```

**Compute the bucket once, inside the subquery.** Re-deriving `b` from `minute_ts` in
the outer SELECT references a column that is out of scope after the inner
`GROUP BY server_id, minute_ts`, and the whole query fails.

**Gap-fill every bucket in the range.** Servers log different amounts, so returning
only buckets that have rows gives each line a different x-axis and the chart draws
diagonals across hours of downtime. Collect the union of timestamps, then emit one
point per bucket per server with `0` where absent:

```rust
let mut t = start;
while t <= end {
    pts.push((t, lookup.get(&t).copied().unwrap_or(0)));
    t += bucket_secs;
}
```

Validation: every series must report the SAME point count and no duplicate
`t` values. `pts=41` on all four servers with a plausible zero count is the
evidence; a per-series point count that differs is the bug.

# Time-series telemetry paths

Depth for the rules in SKILL.md §"Gap-fill with null" and §"check that writer and
reader share a store". Applies to any per-entity-per-minute table backing a chart:
players on servers, requests per tenant, agents per session.

## Bucket menus bounded by point count

A window plus a bucket size equals a point count, and a chart stops being readable
long before it stops being renderable. Bound the menu by points, not by taste.

```
points = window_seconds / (bucket_minutes * 60)
```

A ceiling of ~400 points is a good practical bound: 288 is four days of 5-minute
samples and fills a wide canvas at roughly a pixel per point.

| Window | Offered buckets | Points at the finest |
|---|---|---|
| 1h | 1m, 5m, 15m | 60 |
| 6h | 1m, 5m, 15m, 30m, 1h | 360 |
| 12h | 5m, 15m, 30m, 1h | 144 |
| 24h | 5m, 15m, 30m, 1h | 288 |
| 3d | 15m, 30m, 1h, 3h | 288 |
| 7d | 30m, 1h, 3h, 7h | 336 |
| 30d | 3h, 7h, 1d | 240 |

Notice what the bound excludes: 1-minute at 12h is 720 points and at 24h is 1,440;
1-hour at 30d is 720. Those are the exact mistakes a hand-written menu makes, so
write the invariant as a test rather than re-deriving it by eye:

```rust
for range in ALL_RANGES {
    for b in range.bucket_choices() {
        let points = range.seconds() / (b * 60);
        assert!(points <= 400, "{range:?} at {b}m gives {points} points");
    }
    assert!(range.bucket_choices().contains(&range.default_bucket_minutes()));
}
```

This test caught two real menu errors in one sitting.

### Server owns the contract

Publish `bucket_choices` and the resolved `bucket_minutes` in the series payload.
The client renders the ribbon from that list, so the UI cannot offer a size the
server will not honour, and it cannot drift when a window's menu changes.

Resolve unknown requests **down to the nearest supported size at or above the
request**, and never reject: a 1-minute request over 30 days is a UI mistake, not
worth breaking a chart over. Also treat `0` and negative as "use the default" —
`0 * anything` produces a zero-point axis and a division by zero downstream.

Return the resolved value so the client can re-sync its highlight to what actually
happened. A UI that keeps showing the requested size while the server served a
coarser one is a silent lie about resolution.

## Idempotent cross-store merge

When history lives in a legacy store and the reader has moved to a new one, copy
the missing span instead of re-pointing. Re-pointing loses history; copying keeps
it and lets the new process take over writes.

```sql
-- 1. Export only the missing span, CSV so no quoting games.
COPY (SELECT id, entity_id, minute_ts, member, uuid, user_id, source, created_at
      FROM per_minute
      WHERE minute_ts::timestamptz > '2026-01-01 00:00:00Z') TO STDOUT WITH (FORMAT csv);

-- 2. Stage into a temp table, then insert on the REAL constraint.
CREATE TEMP TABLE bf (LIKE per_minute);
\copy bf FROM '/tmp/backfill.csv' WITH (FORMAT csv)
INSERT INTO per_minute (id, entity_id, minute_ts, member, uuid, user_id, source, created_at)
SELECT id, entity_id, minute_ts, member, uuid, user_id, source, created_at FROM bf
ON CONFLICT (entity_id, minute_ts, member) DO NOTHING;
```

Three things that cost time:

- **A temp table does not survive across separate `psql` invocations.** Each `-c`
  is its own session, so `CREATE TEMP TABLE` in one and `\copy` in the next fails
  with `relation "bf" does not exist`. Put the whole sequence in one `-f` script.
- **Read the actual unique constraint before choosing the conflict target.**
  `ON CONFLICT (id)` against a hand-built hash id fails on the natural-key
  constraint and aborts the load with `duplicate key value violates unique
  constraint`. The error names the real one — use it.
- **`COPY ... TO STDOUT` is the transfer path.** Avoid interpolated quoting in
  shell heredocs; write the SQL to a file with `write_file` and run `psql -f`.
  Repeated shell-quoting failures look like SQL bugs and waste the most time.

### Prove the merge closed the gap

A row count is not continuity. Assert the absence of empty buckets over the span:

```sql
WITH hours AS (
  SELECT generate_series(date_trunc('hour', now() - interval '20 hours'),
                         date_trunc('hour', now()), interval '1 hour') AS h
)
SELECT COUNT(*) AS empty_hours FROM hours
WHERE NOT EXISTS (
  SELECT 1 FROM per_minute m
  WHERE date_trunc('hour', m.minute_ts::timestamptz) = hours.h
);
```

`empty_hours = 0` is the pass condition. Then confirm the newest row is seconds
old, which proves the **new** writer is running, not just that the copy landed.

## Fold and verify

Bucketing in SQL and filling gaps in language code is the usual split, and the
join between them is where keys silently miss.

- **`date_bin(interval, ts, origin)` anchors to the origin.** With the conventional
  `'1970-01-01'` origin, buckets land on absolute multiples, so the fill loop MUST
  start at `start - (start % bucket_seconds)`. Starting at "the first data point"
  drifts off-grid and every later lookup misses — which renders as absent data for
  hours that were recorded.
- **Snap the query window to the grid too.** `from = now - range` is an arbitrary
  instant; the buckets it produces then do not line up with a grid-snapped axis. Snap
  `now` down to the bucket before computing `from` and `to`.
- **`COUNT(DISTINCT entity)` then `MAX` per bucket** gives peak concurrency. Grouping
  by the raw minute and counting rows instead multiplies by the sample rate.
- **Verify the series you actually inspected.** Pull the aggregate across all series
  before drawing a conclusion:

```python
pts = {}
for s in payload['series']:
    for p in s['points']:
        if p['players'] is not None:
            pts[p['t']] = pts.get(p['t'], 0) + p['players']
print(len(pts), 'buckets with data',
      'first', min(pts), 'last', max(pts), 'peak', max(pts.values()))
```

If a single series looks truncated, check whether it is simply idle. An empty
server legitimately produces a flat run of `null` after its last session, and
reading that one series as the whole chart invents a bug that is not there.

# Charts in an admin console without a chart library

A dashboard needs one line plus a fill. That is ~60 lines of SVG DOM code; a
charting dependency for it becomes the largest asset on the page and still needs
the same data shaping. These are the rules that made the difference between a
chart that reads correctly and one that silently lies.

## Draw as SVG DOM nodes, never as an innerHTML string

```js
const NS = "http://www.w3.org/2000/svg";
const svgEl = (tag, attrs) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, String(v));
  return e;
};
```

`innerHTML` with an SVG string parses in the HTML namespace and the shapes do not
render. Same argument as elsewhere: series labels and any user-derived text are
data, so build nodes.

## Bucketing is a decision, not a default

Long ranges at fine granularity produce an unreadable axis. Bucket by range:

| Range | Bucket | Points |
|---|---|---|
| 24h | 1 hour | 24 |
| 7d | 1 day | 7 |
| 30d | 1 day | 30 |
| 90d+ | 1 day | 90-365 |

96 fifteen-minute points across 24h is technically more precise and practically
unreadable. Send the chosen bucket size in the payload (`bucket_minutes`) and
print it in the panel header, so the reader knows what a point means.

In Postgres, bucket server-side and label the buckets as text:

```sql
SELECT to_char(date_trunc('day', bucket_utc), 'YYYY-MM-DD"T"HH24:MI:SS') AS b,
       MAX(member_count)
FROM discord_member_snapshots
WHERE guild_id = $1 AND bucket_utc >= now() - ($2 || ' days')::interval
GROUP BY b ORDER BY b ASC
```

`to_char(… )::text` avoids the timestamptz binary-decode problem entirely (see
`venary-discord-bot` → type fidelity).

## Count DISTINCT entities, not rows

A per-player-per-minute table has 60 rows for one player present for an hour.
`COUNT(*)` per bucket reports **60 players**. Always:

```sql
COUNT(DISTINCT username) AS players
```

This is the single most likely way an activity chart overstates reality, and the
number looks plausible enough that nobody questions it.

## Aggregate on (entity, bucket), then fold into series in code

One query returning `(series_key, bucket, value)` sorted by `series_key, bucket`
beats N queries or a client-side group-by. Fold into per-series arrays while
preserving first-seen series order so the legend and colours are stable between
refreshes.

```sql
SELECT server_id,
       (EXTRACT(EPOCH FROM date_bin(make_interval(mins => $3),
           minute_ts::timestamptz, '1970-01-01'::timestamptz)))::bigint AS b,
       COUNT(DISTINCT username) AS players
FROM mc_player_minutes
WHERE minute_ts >= $1 AND minute_ts <= $2
GROUP BY server_id, b
ORDER BY server_id, b ASC
```

## Geometry

- **A flat series must not glue to the floor.** If `max === min`, pad the domain
  (`hi = lo + 1`) or the line renders on the baseline and reads as "no data".
- **Pad the y-domain ~12%** so the peak is not clipped by the plot edge.
- **Ceiling must be the next readable step above the peak, not the next power of
  ten.** Rounding a 11-player peak up to a 20 ceiling crushes every line into the
  bottom half and leaves the top half empty — the chart looks broken while drawing
  fine. Snap to a candidate ladder (`1,2,2.5,5,10,15,20,25,30,40,50,75,100…`) and
  pick the first step `>= peak * 1.12`. Verify by reading the tick array, not the
  picture: five ticks over 0-15 at an 11 peak is right; 0-20 is the defect.
- **Two peaks close together will collide their callouts.** Placing every peak
  pill at its own x with a fixed vertical offset produces overlapping labels and
  crossed leader lines, which reads as unreadable data. Lay pills out against a
  list of already-placed rects: nudge sideways first, step vertically only when
  sideways room is exhausted, and **drop the pill** when a nudge cannot clear a
  neighbour — a missing annotation beats an illegible pile. Cap the total count so
  dense data cannot cover the plot.
- **A counts-with-initials chip is not a legend; it reads as clipped text.** Two
  letters beside a number (`TE`, `LI`) look like a truncation bug. For "which
  items are in this set", render colour dots with a `title`, not initials.
- **Label first / middle / last on x only.** 31 date labels overlap into mush.
- **`preserveAspectRatio="none"` with a fixed `viewBox`** and
  `svg { width: 100%; height: auto }` makes the chart responsive without JS.
- **Give a thin chart a min-height on narrow screens** (`min-height: 190px` under
  the mobile breakpoint); at 390px an auto-height 250-unit viewBox collapses to a
  strip.
- **A shared x-axis needs the union of timestamps across series**, sorted, and one
  scale built from `stamps[0]..stamps[last]` — not each series' own length.
- Colour per series from a fixed palette array indexed by order, so the same
  server keeps the same colour across reloads and ranges.

## Coverage honesty

An analytics response must carry the window it actually covers, and the UI must
render that, not a bare trend line.

- Return `coverage_start`, `coverage_end`, and a `partial` flag comparing the
  oldest stored row against the requested range.
- Label it: `31 points · 2026-10-15 → 2026-11-14` or
  `12 points · stored history is shorter than the selected range`.
- A chart that draws a flat line across a window you have no data for is worse
  than an empty one, because it gets believed.

## An unconfigured source is an explicit state, not zeroes

When the analytics database is not reachable, return `503` with
`{"error": "..._not_configured"}` and have the UI print "Analytics not connected".
Rendering `0` for every metric is indistinguishable from a real community with no
members, and the owner will read it as a data-loss bug.

## Verify a chart by reading the DOM, not by looking at it

```js
JSON.stringify({
  svg: document.querySelectorAll('#chart svg').length,
  series: document.querySelectorAll('.legend-item').length,
  pathLen: Math.round(document.querySelector('#chart .line').getTotalLength()),
  status: document.getElementById('note').textContent
})
```

A non-zero `pathLen` proves a path with real geometry exists; a legend count equal
to the expected series count proves the data reached the renderer. Then OCR the
screenshot for the axis and header figures to confirm they are legible, and
assert `scrollWidth === clientWidth` at 390px.

## Empty and partial states need their own code path

`if (points.length < 2)` must render an explicit "Not enough history yet to draw a
trend." rather than an empty `<div>` — otherwise a genuinely sparse dataset and a
broken renderer look identical.

## One entity, one name, on every surface of the same view

Colour-only series encoding plus abbreviated labels is how one server ends up
named three ways in a single screen — `How to Train your Dragon` in the table,
`HTTY Dragon` in a peak pill, `Int. Boogaloo` beside `IntegratedBoogaloo` in the
legend. A reader cannot tell whether those are the same thing.

- Derive a single `shortName` per entity in the data model and render it in **every**
  label site (legend, peak callout, KPI chip, series rows). Keep the full name for
  the table and for `title` attributes.
- Make the legend carry a **colour swatch** per series. Peak callouts identify four
  points; they are not a key, and a reader with no swatch cannot map a line to a
  server at all. Colour-only encoding is also the first accessibility failure in a
  chart.
- Grep the rendered text for the entity name variants before calling it consistent;
  the duplication is invisible in a screenshot review and obvious in a string dump.

## Two panels quoting different numbers for the same quantity is a bug report

A hero card reading `12 players` above a chart reading `current load 10` will be
read as a defect, and it is worth treating as one until proven otherwise. The two
numbers usually come from different sources with different semantics — live
ping total vs last logged bucket, sum of per-server counts vs distinct players.

- **Reconcile or label — never leave two bare numbers.** Either make both read the
  same source, or name the difference in each label so the reader knows these are
  different measurements rather than a broken one.
- **Establish which is authoritative before changing either.** The live ping is
  truth for `now`; a bucketed series is truth for `over the window` and is
  legitimately stale by up to one bucket at the right edge.
- **Report the discrepancy to the owner as a finding with both sources named**, and
  do not silently pick one — the wrong choice hides a real data-flow defect.

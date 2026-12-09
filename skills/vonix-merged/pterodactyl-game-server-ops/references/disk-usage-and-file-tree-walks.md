# Disk usage accounting and file-tree walks

Use when asked *why* a server is using N GB, or when a tool must report per-directory
sizes. Pterodactyl's file API makes both jobs harder than they look, in ways that
produce confident wrong answers rather than errors.

## `disk_bytes` is the data directory only — backups live outside it

`GET /resources` → `attributes.resources.disk_bytes` is the number the panel shows and
the number to reconcile against. It **does not include backups**: Pterodactyl stores
backups outside the server's file root, so neither `disk_bytes` nor any walk of `/`
can see them.

Measured on a live modded server: `disk_bytes` 20.6 GiB, three backups totalling
**112 GiB**, all in `/api/client/servers/<id>/backups`. A "58 GB is missing" report was
entirely one backup, and the gap matched 94% of the newest backup's size.

So: **sum `/backups` before concluding anything about what is using space.**

```python
b = api(f'{base}/api/client/servers/{sid}/backups')['data']
total = sum(x['attributes'].get('bytes') or 0 for x in b)
```

Backup `bytes` is the stored size; report `count`, `total_size_bytes`, and the newest
`created_at`, and say plainly that backups are outside the file root and not part of a
walk total. A caller who is not told this will go hunting for directories that are not
in the tree.

## Reconcile against the panel, not against the number in the request

A quoted figure in a task ("it reports 62 GB") can be stale by the time the task is
worked. Read the live `disk_bytes` first and compare:

- walk total + backups ≈ `disk_bytes` → the accounting is sound, point at the largest
  child.
- `disk_bytes` far below the quoted figure → the premise is stale; report the live
  number and stop trying to explain a gap that no longer exists.
- walk total far below `disk_bytes` → you truncated something. Say so and give the
  shortfall as a **number**, not a caveat: `unaccounted_bytes = panel_disk − walked`.

## Directory sizes require a walk; the list API reports none

`GET /files/list?directory=<path>` returns `data[].attributes` with `name`, `size`,
`is_file`, `modified_at`. Directories report `size: 0` regardless of contents, so any
per-folder total is your own recursive sum.

- Treat a missing `is_file` as a directory: summing an unknown as a file inflates the
  total with a guess.
- Skip `.`, `..`, and empty names; a walk that accepts them climbs.
- A body without `data` is an error, not an empty directory.

## Rate limits are the real constraint, and they are silent

Both panels throttle per server. Measured: ~110 ms per listing serialized, `429
ThrottleRequestsException` above roughly 12 concurrent listings (518 of ~1,300 requests
refused), and `502 Bad Gateway` from the daemon bridge under sustained load.

**A refused listing drops a whole subtree, so the total reads low with no sign it is
wrong.** That failure is indistinguishable from a genuinely small directory tree.

- Retry only what is transient: `429`, `502`, `503`, `504`, and transport errors.
- **Never retry `401`, `403`, `404`, `500`** — those are answers, and retrying turns a
  clear error into a slow one.
- Bound the retry: a handful of attempts with doubling backoff measured in hundreds of
  milliseconds, not seconds. Worst-case added latency per listing must stay small
  relative to the whole walk's budget.

## Size the limits by measuring the tree first

A cap supplied in a task is a guess. Walk once, unbounded, per top-level child (a
thread pool over top-level directories is much faster than a serial walk), and read the
real cardinality.

Observed on one modded server: **~41,700 entries across 1,446 directories**. A proposed
5,000-entry cap stopped the walk at 8.7 GB against a true ~21 GB — it could not answer
the question it existed to answer while reporting success.

Also measure the depth curve, because depth caps are usually far too generous. Every
byte sat within **six** path levels (`world/DIM-1/region/r.x.z.mca` is four), and depths
5–6 together added 0.06 GiB while costing 827 extra requests. Raise the depth cap only
to clear the measured maximum, not to a round number.

## Enforce the time budget inside the loop, under the tightest hop

The budget is bounded by the **tightest hop in the request path, which is usually the
CDN edge, not nginx.** On this stack nginx runs `proxy_read_timeout 130s` while
Cloudflare fronts the same hostname and answers `524` at ~100 s. Sizing against the
nginx value is the natural mistake and it is wrong: a 100 s walk budget returned
truncated at exactly 100.1 s, one second from delivering nothing at all. Past the edge
limit the caller receives an HTML error page instead of JSON, so a JSON-parsing harness
reports a decode exception and never sees the report.

- Read the actual fronting layer (`curl -sI <url> | grep -i server` → `cloudflare`) before
  choosing a number, and budget under that, leaving room for the body to flush back.
- **Make the budget configurable, and clamp the override below the edge limit.** An env
  var an operator can set to 600 s is a self-inflicted `524`; clamp it (e.g. 10..95) so
  an override can only tighten.
- **Check the deadline inside the directory loop, not only between levels.** One level
  can hold a thousand-plus directories and blow the budget on its own. A walk checked
  only per-level ran 139 s against a 100 s budget and would have been killed by the
  proxy in production.
- Wrap the concurrent batch in a timeout for the *remaining* budget: a chunk of 12
  rate-limited listings with retries can outlive the deadline by itself.

### A whole-root walk cannot fit one request — offer a path scope instead

Do not keep raising the budget to make a full walk finish. The panels serialize at
~110 ms per listing, so ~1,450 directories is ~2.6 minutes of panel time: no budget that
survives the edge will cover it, and successful root walks of the same tree ranged
12.8–22.8 GB depending on where the budget landed.

The tool's answer is a **directory-scope parameter**, and it works: walking each
top-level child in its own request reconciled to **0.06%** of `disk_bytes`, while the
single whole-root call could not. So when a bounded operation cannot complete in one
request:

- expose a scope parameter (`path`) that lets the caller narrow the work;
- say so in the tool description rather than only in docs — "on a large server the walk
  may not finish; pass `path` to inspect one directory";
- report the shortfall for the whole-root call instead of implying it is complete.

A walk is also not idempotent in a running server: the world grows between reads, so a
small negative `unaccounted_bytes` (walk slightly exceeding a `disk_bytes` read taken
earlier) is normal and not a defect worth chasing.

## What a walk result must carry

`truncated: true` alone is not enough — it tells the reader the answer is wrong without
saying by how much. Report:

| Field | Meaning |
|---|---|
| `total_size_bytes` | recursive sum of files reached |
| `entries[]` | immediate children, each with its own recursive total, size-desc, name as tiebreak |
| `largest_files[]` | biggest individual files anywhere in the walk, full paths |
| `backups` | count / total / newest, explicitly outside the walk |
| `panel_disk_bytes` | the panel's own figure, `null` when unreadable — **never `0`** |
| `unaccounted_bytes` | `panel_disk − walked`; the honest size of what is missing |
| `directories_not_walked` | count, separating "never reached" from "panel refused" |

`panel_disk_bytes: null` and `unaccounted_bytes: null` when the resource read fails.
Rendering an unreadable figure as `0` turns "we could not check" into the claim "this
server uses no disk".

## Status codes mean different things

- `404` on `/crash-reports` or `/logs` is **absent** — a healthy server has no crash
  reports. Report `found: false`, not an error.
- `404` on a server id means **wrong panel** — the reply ``says the resource could not
  be found on the server``, which reads as a server problem to anyone who does not know
  the id belongs to the other panel.
- `500 DaemonConnectionException` on one directory is a panel/wings defect, not your
  call's failure: name the path in a note, count it, keep the rest.

## Proving a walk tool is read-only

Snapshot the upstream's own listing (`name`, `size`, `modified_at` for one directory)
before invoking the tool, invoke it, then re-read and require the tuples to be
identical. That proves the property at the layer that would change, rather than
asserting it from the source.

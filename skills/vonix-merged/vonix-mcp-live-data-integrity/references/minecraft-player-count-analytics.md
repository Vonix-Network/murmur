# Minecraft player-count analytics integrity

Use this reference when a Vonix admin/network player graph disagrees with a per-server graph or with the server's live reported count.

## Two different data contracts

- `uptime_history.players_online` is the authoritative server-reported slot count for a sampled server/minute. It is suitable for uptime/history charts.
- `mc_player_minutes` and SLP/API `players.list` are identity samples. They can be partial even when `players_online` is accurate. `COUNT(DISTINCT username)` is therefore a roster-size metric, not a player-count metric.
- A per-server public graph can be correct while an admin network aggregate is wrong if the two endpoints read different tables.

## Deterministic comparison

Run a read-only aggregate comparison for the same UTC window. First collapse duplicate uptime rows by `(server_id, minute)` with the maximum online value, then sum servers by minute. Separately compute the distinct roster count. Emit only scalar results: sampled minutes, authoritative peak, roster peak, number of undercounted minutes, and maximum gap. Never print player rows or credentials.

Interpretation:

- `authoritative_peak > roster_peak` and repeated `authoritative > roster` minutes prove roster undercounting;
- a reported count larger than the returned list proves the list is partial, not that the server count is wrong;
- a graph drop to zero needs a ping-history check: a single failed sample can create a false zero if the sampler has no retry policy.

## Candidate repair shape

1. Make admin aggregate and per-server history queries read `uptime_history`.
2. Collapse duplicate observations by server/minute with `MAX(CASE WHEN online = 1 THEN COALESCE(players_online, 0) ELSE 0 END)`, then sum the per-server values for the network series.
3. Preserve `players_online` as the displayed total while labelling a shorter identity list as partial.
4. Retry an offline result three times after the initial ping, stop on success, and guard the scheduled cycle against overlap with a `finally` cleanup.
5. Preserve UUIDs when names are absent through pinger normalization, persistence, MCP serialization, and public display. Never invent names or convert a partial list into a complete roster claim.

## Gates and evidence

Use an isolated candidate, not the live tree. Include focused tests for retry counts, UUID fallback, authoritative SQL selection, and partial-roster display. Run syntax checks, the backend suite, admin lint/build, and the public production build. Full typecheck residuals in untouched files must be reported rather than silently treated as candidate failures.

For production-bound correctness candidates, pin exact scoped-file hashes before review. Obtain a separate read-only verifier on the exact pin; record model/provider identity, fresh checks, verdict, and withheld activation effects. Candidate acceptance never authorizes deployment, restart, database mutation, or publication.

## Common pitfall

Do not use the dashboard screenshot's plausible peak/average as proof of correctness. Compare the exact endpoint's source table and a matched UTC window against live telemetry. A plausible graph can still be systematically low because a roster sample happens to track the trend.

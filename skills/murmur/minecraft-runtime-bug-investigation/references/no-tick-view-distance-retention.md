# No-tick view-distance retention

Use this reference when a Minecraft server appears to retain chunks after player movement or develops rapid memory growth with a no-tick view-distance feature.

## Evidence sequence

1. Pin the exact loaded JAR, source commit if available, Minecraft/loader/Java versions, server `view-distance`, `simulation-distance`, player count, dimensions, world root, heap flags, and workload.
2. Verify runtime activation from boot markers: record the no-tick mixin as applied or skipped and read the effective config after config generation/default expansion.
3. Inspect the implementation and mapped runtime classes together:
   - source add/remove hooks for player chunk positions;
   - the no-tick distance map and its source/managed/pending collections;
   - the ticket type, ticket level, and ticket value used for admission/removal;
   - the vanilla `DistanceManager` add/remove path;
   - `ChunkHolder` status mapping;
   - `ChunkMap.updateChunkScheduling`, `toDrop`, `pendingUnloads`, and unload completion.
4. Collect repeated snapshots at stationary player, after movement, after player removal, and after a quiet drain window. Use the same timestamped process/runtime identity for every snapshot.
5. Run a one-variable A/B with no-tick disabled. Do not simultaneously change async I/O, worldgen, lighting, autosave, heap size, world, or force-load workload.

## 1.18.2 interpretation

For the vanilla 1.18.2 ticket model used by many Forge ports:

- Ticket level `33` maps to `ChunkStatus.FULL`.
- The corresponding `ChunkHolder` full status is `BORDER`.
- `BORDER` chunks are accessible and can be sent to players, but are outside the normal random-ticking set.
- A ticket removal must drive the holder beyond `ChunkMap.MAX_CHUNK_DISTANCE`, add its position to `toDrop`, move it through `pendingUnloads`, and complete the unload callback before the holder and chunk become collectible.

Therefore, “no-tick chunks stay loaded” is expected while their tickets exist. The defect question is whether the ticket and holder counts converge after the source disappears.

## Counter matrix

| Observation | Classification | Next check |
|---|---|---|
| Managed no-tick positions match the configured player-radius envelope and fall after source removal | Expected retention / pressure | Compare post-GC heap and loaded chunk size against no-tick-disabled A/B |
| Managed positions stay high after the player leaves or moves, and pending removals do not drain | Unload-lifecycle defect candidate | Trace source removal, distance-map propagation, and exact `removeTicket` execution |
| Managed positions fall, but `ChunkMap` holders or loaded chunks remain high | Pending unload or competing-ticket candidate | Inspect `toDrop`, `pendingUnloads`, other ticket types, and save/unload futures |
| Pending action or deferred scheduler depth grows continuously | Backlog candidate | Measure producer rate, drain rate, oldest task age, and server-thread lag |
| Counts converge but post-GC heap/RSS remains high | Not a proven no-tick leak | Separate Java retention, allocation rate, direct/native memory, thread stacks, and allocator/RSS retention |
| No-tick-disabled A/B removes the rapid memory rise under the same workload | Reproduced no-tick contribution | Keep other retention families separate; do not claim permanent unload failure without lifecycle evidence |

## Footprint calculation

A Chebyshev-distance square has `(2 * view-distance + 1)^2` candidate positions per player per dimension. Calculate it with a tool, then report the exact value. This is an upper-envelope position count, not proof that every position is already a fully generated `LevelChunk`.

Multiply only after confirming the independent dimensions and players that hold sources. Do not infer the footprint from the client render-distance setting unless the server-side `view-distance` and runtime ticket path match.

## Backlog pitfall

A feature can have bounded distance maps and still retain memory through an unbounded incoming action queue or deferred ticket scheduler. A low removal budget can make correct removals appear stuck during severe lag. Record queue depth and oldest-task age over time; a single post-movement snapshot cannot distinguish a delayed drain from a permanent leak.

## Acceptance boundary

Static source/bytecode inspection can establish intentional full-chunk retention and identify an unbounded queue, but it cannot establish incident causality. Require a matched disposable A/B and runtime counters before creating a successor patch. Keep no-tick retention, save/I/O backlog, lighting backlog, worldgen waiters, and native/RSS pressure as separate candidate families. Never mutate a production world or third-party JAR during diagnosis.
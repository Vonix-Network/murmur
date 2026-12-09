# Minecraft Performance Pitfalls And Discipline

Use this reference before writing tick-hot code, before touching schedulers on Paper/Folia, before adding Mixins, or when the user reports lag / TPS drops / long GC / "watchdog: server thread stuck". It applies to mods and plugins equally; deviations are marked.

## Rule Zero

**Never allocate on the main tick loop unless you must, and never do I/O on it, period.** 20 TPS = 50 ms/tick budget shared with everything else. A single sync database call at 30 ms turns your plugin into the reason people rage-quit.

## Main-Thread Discipline

The main server thread runs the world tick. Only it may:

- read/write blocks, entities, block entities, inventories, scoreboards, teams
- fire Bukkit/Forge/Fabric events that mutate world state
- call `Player#sendMessage`, `World#playSound`, `World#spawnParticle` in vanilla-style paths (Paper made many of these thread-safe; do not assume)

Anything else — DB queries, HTTP, file I/O, JSON parsing over KB-scale, expensive computation, blocking waits — **must move off-thread** and marshal results back with the correct scheduler.

### Folia is not "flag it and go"

Folia splits the world into regions, each with its own thread. On Folia:

- `Bukkit.getScheduler()` throws or misbehaves. Use `GlobalRegionScheduler`, `RegionScheduler(location)`, `EntityScheduler(entity)`, or `AsyncScheduler`.
- An entity's owning thread can change as it crosses region boundaries — always route entity ops through `entity.getScheduler()`.
- Cross-region mutations (teleport across regions, move items between chunks in different regions) need explicit scheduling.
- `Bukkit.getOnlinePlayers()` iteration + per-player world mutation is a footgun; each player may be on a different region thread.

The Paper `folia-support` docs describe the detection idiom (`Class.forName("io.papermc.paper.threadedregions.RegionizedServer")`); use it once, cache the boolean, branch scheduler selection off it.

## Tick-Hot Path Rules

1. **No `new` in hot loops.** Reuse `BlockPos.MutableBlockPos`, `Vector3f`, arrays, lists. Object churn drives young-gen GC and shows up as TPS jitter, not as CPU time.
2. **No autoboxing.** `HashMap<Integer, ...>` becomes `Int2ObjectMap` (fastutil). Vanilla and Fabric API already ship fastutil; use it.
3. **No streams in hot loops.** `.stream().filter().collect()` allocates iterators, predicates, and collectors every tick. Use plain `for` loops.
4. **No `String.format` / `+` chains in hot loops.** Log gating: `if (LOGGER.isDebugEnabled())` before building the message.
5. **No `world.getBlockState(pos)` in a nested chunk loop without caching the `LevelChunk`.** Vanilla `getBlockState` re-derives the chunk every call.
6. **No `Entity#getBoundingBox()` allocations per tick.** `getBoundingBox()` returns a fresh AABB on some MC versions; cache it or use in-place variants.
7. **Chunk lookups are not free.** `world.getChunkAt(x, z)` may load/generate. Use `world.getChunkAtIfLoaded` / `isChunkLoaded` guards.
8. **Never iterate `world.getEntities()` unfiltered every tick.** Use `world.getNearbyEntities`, chunk-scoped iteration, or an event-driven tracked set.
9. **Never iterate `Bukkit.getOnlinePlayers()` when `world.getPlayers()` will do.** Per-world beats per-server on populated proxies.
10. **Persistent data containers are not free.** Reads deserialize NBT; cache in a `Map<UUID,State>` and write on change, not on read.

## Scheduler Cost Model

| Call | Cost | Notes |
|---|---|---|
| `runTask` (Bukkit) | cheap | main-thread post; batch instead of firing per-entity per tick |
| `runTaskLater(..., 1L)` | cheap | but 1000 of them stacked = 1000 wakes/tick |
| `runTaskTimer(..., 0L, 1L)` | expensive if handler is heavy | prefer one timer that iterates a set |
| `runTaskAsynchronously` | cheap to schedule, dangerous to touch world | use for DB/HTTP only; never touch entities/blocks inside |
| Folia `RegionScheduler#execute(location, ...)` | cheap | must be used for any location-bound mutation |
| Folia `EntityScheduler#execute(entity, ...)` | cheap | required for entity mutations even from another region |
| Folia `AsyncScheduler` | cheap | same rules as Bukkit async: no world mutation |
| Fabric `ServerTickEvents.END_SERVER_TICK` | cheap | but the handler runs every tick — profile before adding one |
| Forge/NeoForge `TickEvent.ServerTickEvent` | cheap | branch on `phase == END` and cache lookups |

## Networking Hot Paths

- **Do not send a packet per entity per tick.** Batch into one payload, or gate by `distanceSquared` + change detection.
- **Do not resend an unchanged state.** Track last-sent value per player and only send on delta.
- **Do not encode JSON payloads on the main thread for large data.** Encode async, send on the main thread if the platform requires it (Fabric's networking API is thread-aware; Bukkit's is not).
- **Do not use custom packets when a scoreboard/BossBar/actionbar update suffices.** Vanilla batches those.
- **Beware `PlayerConnection#send` in Bukkit reflection paths on 1.20.5+ Paper (Mojmap runtime).** The remap rules changed; test the actual runtime, not just the dev build.

## Storage And Persistence

- **SQLite/JDBC on the main thread is a bug.** Even 5 ms adds up.
- **Never `Connection.setAutoCommit(true)` and then loop inserts.** Batch + one commit.
- **Prepared statements are per-connection; keep a pool.** HikariCP is the default.
- **NBT round-trips are expensive.** Serialize once per session or on change; never per tick.
- **Region file writes are async in vanilla for a reason** — do not force them sync from a plugin.

## Mixin And Bytecode Cost

Mixin gives you precision but the injection point choice determines runtime cost.

- `@Inject(at = @At("HEAD"), cancellable = false)` — cheap; a method-entry callback. Prefer for observers.
- `@Inject(at = @At("RETURN"))` — cheap; adjust return value only if needed.
- `@Redirect` — replaces a call site every invocation; can hurt hot loops (e.g. redirecting `List#add` inside chunk loading).
- `@ModifyVariable` / `@ModifyArg` — moderate; runs every hit.
- `@Overwrite` — no runtime overhead but is a compatibility landmine and blocks other mods.
- **Refmap correctness matters.** A silent refmap miss makes the mixin no-op on the shipped jar even though dev works. Boot-test the remapped artifact and grep the log for `MixinTransformer` warnings.

Access Wideners (Fabric) and Access Transformers (Forge/NeoForge) are free at runtime but versioned per mapping; keep one canonical file per platform module and regenerate on mapping bumps.

## Profiling Toolkit

Never guess. Measure with these tools.

| Tool | Where it runs | What it shows | When to use |
|---|---|---|---|
| **spark** (mod/plugin) | Paper/Purpur/Folia/Fabric/Forge/NeoForge | flame graph of CPU + tick health + GC + heap + entities | first tool on any lag report; `/spark profiler --timeout 60` |
| **Paper `/timings`** | Paper up to some versions | per-handler tick cost | superseded by spark on modern Paper; still useful on legacy |
| **JFR** (`-XX:StartFlightRecording=...`) | JDK 17+ | low-overhead JVM profiling, allocation, GC, locks | production-safe deep dive when spark isn't enough |
| **async-profiler** | JDK 11+ | native + Java samples, wall + CPU | when spark's underlying profiler needs tuning; spark uses it internally |
| **`jstack` / thread dump** | any | stuck threads at moment of dump | server-thread watchdog fires; capture 3 dumps 5s apart |
| **GC log** (`-Xlog:gc*`) | JDK 11+ | pause distribution | intermittent freezes; look for humongous allocations |
| **`/spark heapsummary`** | mod/plugin | class instance counts | leak suspicion; compare before/after operation |
| **Fabric/Forge datagen** | dev | proves no runtime cost of generated resources | before shipping datagen-heavy mods |

Rule: **fix nothing without a profile.** A single spark run of 60 seconds under load tells you which of the above rules to apply.

## JVM Flags Worth Knowing

- Use **Aikar's flags** or an equivalent modern G1 tune as a starting point on Paper.
- On JDK 21+, **ZGC generational** (`-XX:+UseZGC -XX:+ZGenerational`) is often better than G1 for large heaps (>16G) with 1.20.5+ workloads; test per server.
- **Never set `-Xms != -Xmx`** on a Minecraft server. Growth pauses under load.
- Do not add `-XX:+AggressiveOpts` (removed) or copy 2015-era GC flag lists from wikis.

## Common Reported Symptoms → First Suspects

| Symptom | Suspect first |
|---|---|
| TPS drops when many players online | per-player tick handlers; `getOnlinePlayers()` loops; unfiltered entity iteration |
| Sawtooth TPS every N seconds | scheduled autosave, chunk save, or periodic timer holding main thread |
| Watchdog "server thread stuck" | sync DB/HTTP, sync file I/O, deadlock across schedulers, infinite loop in event handler |
| Long GC pauses | humongous allocations (huge arrays), string churn, unbounded caches |
| Chunk load spikes | plugins calling `world.getChunkAt` on unloaded chunks; async chunk load misuse |
| Folia-only crashes | wrong scheduler for the operation; entity/region ownership violation |
| "Everything is fast in dev, laggy in prod" | prod has 200 players and 40 plugins; profile prod, not dev |

## Verification Checklist Before Claiming Perf Is Fixed

- [ ] spark profile taken **before** and **after** the change on comparable load
- [ ] the target method/handler dropped in the "after" flame graph
- [ ] no new async→main handoff regressions
- [ ] no new allocation hotspots in `spark heapsummary`
- [ ] on Folia, no `IllegalStateException` about wrong region/thread in logs
- [ ] TPS at same population is ≥ baseline for a 10-minute window
- [ ] tick p99 (not just average) improved

Do not ship a perf fix backed only by "feels smoother now".

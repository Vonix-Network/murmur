# Structure-cache retention attribution

Use this reference when a Forge 1.18.2 memory-growth experiment involves `StructureManager`, a later rollback, and a crash or watchdog event.

## Incident identity first

1. Read the crash report's embedded runtime/mod list and the pre-crash boot markers.
2. Record the exact candidate JAR/version, config values, ModernFix cache-owner setting, and UTC window.
3. Read later `/mods` inventory only as post-event state unless its boot timestamp proves it belongs to the incident.
4. If the crash window used 1.3.8 and the later inventory shows 1.3.5, report: `incident candidate=1.3.8; post-event baseline=1.3.5`.
5. Never use the later rollback state to invalidate the crash-window candidate or use the crash-window candidate to claim the later baseline is live.

## What StructureManager caches

Forge 1.18.2 `StructureManager` maintains a repository shaped like:

```text
ResourceLocation -> Optional<StructureTemplate>
```

A lookup can read a structure-template `.nbt` resource, parse it into a `StructureTemplate`, and cache either the successful template or an absent result. The retained object graph can include structure block positions, palettes, block data, processors, and optional structure entity data.

This cache does not own:

- loaded chunks or `ChunkMap`;
- `DimensionDataStorage` or saved-data records;
- Lootr persistence;
- fluid/block update queues;
- entity AI or player data;
- the world itself.

## Lifecycle semantics

Vanilla 1.18.2 constructs a concurrent repository, uses `computeIfAbsent` for template lookup, and clears the repository during `onResourceManagerReload` after replacing the active `ResourceManager`.

A companion replacement using Guava commonly applies:

```java
maximumSize(N)
softValues()
expireAfterWrite(T)
```

or `expireAfterAccess(T)`, then exposes `cache.asMap()` through the target repository field.

Interpret these precisely:

- `maximumSize(N)` limits mappings/entries, not memory bytes.
- `softValues()` allows GC to reclaim values under pressure; it is not an immediate eviction command.
- expiration marks entries eligible; normal Guava maintenance is lazy/operation-driven.
- `cleanUp()` processes pending maintenance; it is not a guarantee that live entries or all template memory disappear immediately.
- resource reload is a natural full repository-clear boundary; a periodic cleanup thread is not automatically safer or more effective.

## Memory-first decision rule

The cache is not required for structure-generation correctness; it only avoids repeated resource reads and template parsing. When the owner prioritizes minimum retained memory, establish a true no-cache or immediate-release disposable control where feasible. Disabling only the companion is insufficient if vanilla or ModernFix still leaves a cache owner active. Do not estimate the bound from player count: the repository is server-wide and keyed by shared `ResourceLocation`s, so repeated player requests can hit the same entry.

## Controlled cache matrix

Do not change cache bound and lifetime in the same first experiment. Use a fresh candidate and exact artifact/config pin for every material cell. Prefer memory-first ordering:

| Cell | Bound | Lifetime | Purpose |
|---|---:|---|---|
| A0 | none/minimal-release control | none | determine whether caching is needed for the workload |
| A | 16 | existing expiry | smallest bounded-cache test |
| B | 32 | existing expiry | add capacity only if A fails the workload budget |
| C | 64 | existing expiry | add capacity only if B fails the workload budget |
| D | winning bound | 5–10 min `expireAfterAccess` | test cold-entry lifecycle separately |

If a true no-cache control is not yet implementable, label it unavailable and start at 16; do not silently treat the vanilla/ModernFix repository as no-cache. Keep ModernFix and the companion as one StructureManager cache owner in every cache cell. Do not add Lootr caps, persistent-data eviction, world changes, fluid suppression, watchdog changes, or third-party-JAR edits.

## Required telemetry

For each cell, capture:

- cache entry count at fixed intervals;
- hit, miss, load, reparse, removal, and eviction counts;
- template/`StructureBlockInfo`/`BlockPos` populations;
- total RSS and Java heap before/after GC where available;
- GC pause/allocation rate and MSPT;
- exact HPROF retained/dominator paths at matched uptime/workload;
- resource reload and shutdown behavior.

A rapid rise followed by a multi-gigabyte drop is compatible with GC or allocation churn, but it is not cache-owner proof. If a 64-entry cache is active while retained StructureManager memory remains small, prioritize `ChunkMap`, `DimensionDataStorage`, and allocation/churn analysis. If the cache shows repeated loads/reparses, a lower bound or shorter lifetime may worsen CPU/I/O even while reducing retained entries.

## Acceptance boundary

A low-bound or shorter-lifetime candidate is an experiment until matched evidence shows that it reduces the suspected retained owner without unacceptable reparsing, CPU, I/O, worldgen, or gameplay regressions. A clean build or successful boot does not prove RAM/leak resolution. Keep deployment, restart, rollback, publication, and acceptance as separate states.

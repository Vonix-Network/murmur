# Minecraft rollback mitigation after crashes

When a watchdog/JVM crash kills a Forge server, anything since the last successful autosave is lost. Vanilla autosave fires roughly every 5 min (6000 ticks), so a crash typically loses 5–10 min of player progress.

## What's flushed and when

| File / Dir | Cadence | Tells you |
|---|---|---|
| `world/level.dat` | ~5 min (vanilla autosave) | Last full save tick |
| `world/level.dat_old` | one cycle behind `level.dat` | Penultimate save |
| `world/playerdata/` | tracks autosave | Per-player NBT |
| `world/region/` | only on full unload/save-all | Chunk regions |
| `world/poi/`, `entities/` | tracks region writes | POI + entity NBT |

Read `mtime` of `level.dat` vs `level.dat_old` to estimate the autosave gap — if it's >5 min, the server's been struggling or the config was changed.

`server.properties` has no autosave-interval knob in vanilla. `sync-chunk-writes=true` makes flushes durable but blocking.

## Why a watchdog crash always rolls back
1. The hang itself stalls autosave during the stuck tick.
2. JVM gets `System.exit`'d without shutdown-hook flush.
3. Wings restarts → world boots from whatever was last flushed.

## Mitigations (ranked by impact, no source-code changes)

1. **Pterodactyl schedule sending `save-all flush` every 60–120s**. Zero-mod, zero-downtime way to cut rollback window. Below 60s starts measuring in TPS — don't go lower.
2. **Mod alternatives** like AutoSaveWorld / ServerCore / Saving Tweaks that expose the autosave interval as a config value.
3. **`save-all flush` immediately before any planned restart** (the kick-for-restart sequence in the main skill already does this).
4. **Enable panel-side backups on crash** if the host plan supports it (`feature_limits.backups > 0`).
5. **Fullstack Watchdog mod** widens the watchdog dump window — doesn't reduce frequency but produces more diagnosable crashes.

## Doesn't help / common mistakes
- Lower `entity-broadcast-range-percentage` / `view-distance` won't reduce rollback — they reduce tick load (separate concern).
- `/save-on` alone changes nothing; vanilla autosave is already on. You need shorter interval, not a toggle.
- Reducing TPS targets (`max-tick-time`) below 60000 will trigger watchdog kills MORE often, not less.

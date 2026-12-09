# Forge / Minecraft crash-triage reference

Session-validated detail on Forge-style hang crashes, accumulated from real Pterodactyl-hosted incidents. Read this alongside SKILL.md's "Known patterns" section.

## ServerHangWatchdog 60s "Watching Server" — diagnosis flow

1. **Don't trust "Suspected Mod".** Forge's crash analyzer picks whichever mod has the most mixins on the deepest frame, which biases heavily toward perf mods like ModernFix. The author (embeddedt) confirms this in https://github.com/embeddedt/ModernFix/issues/437. Look at the *frames below* the perf mixin to find the real blocker.
2. **The 60s tick limit catches the symptom, not the cause.** A tick can be slow for many reasons — chunk-load deadlock, gigantic entity AI, sync I/O, packet flood. Read the stack from bottom-up: what was the tick actually trying to do?
3. **Cross-reference logs.** Pull `latest.log` from `/logs/` and read the 30-60s before the crash timestamp. Repeated WARN spam from a specific mod in that window is your highest-value lead.
4. **Diff multiple crashes.** If the latest 5 crashes have identical top stacks, it's a systemic interaction. If they vary, it's a transient pressure issue. Inter-crash gap shrinking through the day usually means player-load correlated.
5. **Look at the affected world section** for player coords. If multiple crashes converge near the same x/z, there's a specific structure / chunk / entity causing it.

## CrashAssistant dumps ≠ server crashes (false-positive triage)

A `/crash-reports/` directory full of recent `.txt` files **does not** mean the JVM died that many times. The **CrashAssistant** mod (`CrashAssistant-forge-*.jar`) intercepts mod-thrown `Throwable`s and dumps a crash report for every one — most of them are caught/suppressed exceptions the server recovered from, not terminations. Diagnostic signature:

- **File-size pair pattern**: each "incident" produces TWO files seconds apart — a short summary (~70-80 KB) and a detailed version (~130-150 KB). 17 files for 8-9 actual incidents is normal.
- **Tight cadence (every 30-120s) over a several-hour window**: a real server-fatal loop produces ~1 crash per JVM boot, not 17 in 50 minutes. A real fast-loop would also show paired `Crash-2026-…-fml.txt` files from re-init failures.
- **`stats.attributes.uptime` keeps growing through the window**: pull `/api/client/servers/<sid>/resources` and check `uptime` against the time of the oldest crash file. If `uptime > (now - oldest_crash_mtime)`, the server didn't restart and the dumps are non-fatal.
- **No `Stopping the server` / `ModLauncher running:` / `Done (Ns)!` lines in `latest.log`** during the window: zero stops, zero starts → the JVM was up the whole time.

**Workflow when crash-reports look alarming:**

1. First, check `stats` uptime vs. oldest crash mtime. If uptime > delta, treat the dumps as **non-fatal noise** and pivot to the log instead of pulling every crash file.
2. Pull the most recent compressed log slice (`/logs/2026-MM-DD-N.log.gz`) covering the window via the signed-URL `GET /files/download` path. Decompress locally with `gunzip`.
3. `awk` the window, filter out the high-volume INFO noise (bountiful spam, advancement broadcasts, Calio login packets, Discord/viscord INFO, MapFrontiers, ModernFix, owo handshake, player join/leave), and look at what's left. The real recurring exceptions float to the top.

This was the 2026-06-24 Otherworld investigation: 17 crash files between 17:53–18:44 UTC looked dire, but `uptime` showed 105h continuous, and the log revealed three benign recurring exceptions — `sophisticatedcore` IOoB on backpack click, `viscord-forge 4.2.0` choking on Discord Components V2 (component types `10` = TextDisplay and `17` = Container, new Container/V2 layout), and `packanalytics` keepalive timeouts to a dead backend. None of them killed the JVM. Reported as cosmetic noise + three fix recommendations, no restart needed.

**Removing CrashAssistant is also valid**: it's a client-side debugging mod (the jar self-warns `Crash Assistant is client only mod. Mod will do nothing!` on dedicated servers) so it provides no value server-side — the only effect is to flood `/crash-reports/` and make routine triage confusing.

## Log-content timezone vs. file-mtime timezone (sharp pitfall)

Pterodactyl file `modified_at` ISO timestamps are **UTC**. Forge's log line prefixes (`[24Jun2026 13:50:55.953]`) are in the **server JVM's local timezone**, often **EDT (UTC-4)** on US-East-hosted boxes. They do NOT match. If the panel says a crash file mtime is `18:44:45 UTC` and you `grep "18:44" latest.log`, you'll find nothing — you need `14:44` because the log content was written in EDT.

Smoke-test before windowing the log:
- Grab any log line near a player join, find that player's join time in any other timestamped source (Discord embed, Pterodactyl audit log, the file mtime of the same incident's crash report), and compute the offset.
- Or check `unix_args.txt` / `start.sh` for a `-Duser.timezone=` flag; absence usually means container default = US/Eastern.

When in doubt, convert the UTC mtime to UTC-4 (or UTC-5 in winter) before `awk`ing the log window. Saved a wrong investigation lap on this 2026-06-24.

## ModernFix-specific frames to recognize

These show up on hang stacks but rarely mean ModernFix is the cause:

| Frame | What it means |
|---|---|
| `BlockableEventLoopMixin.m_5667_` (waitForTasks) | Perf mixin replaces busy-wait with `LockSupport.parkNanos`. Sits on stack of *any* parked thread. |
| `ServerChunkCache_CurrentLoadingMixin` | **Bugfix**, not detector. Short-circuits re-entrant `getChunk` to return in-progress chunk. Its presence means a *different* deadlock is happening. https://github.com/embeddedt/ModernFix/blob/eol/1.18/forge/src/main/java/org/embeddedt/modernfix/forge/mixin/bugfix/chunk_deadlock/ServerChunkCache_CurrentLoadingMixin.java |
| `dedicated_reload_executor.MinecraftServerMixin` | Moves reload off main thread. Stack noise during reload commands only. |

**Recommendation when hangs are frequent:** install **Fullstack Watchdog** alongside ModernFix. Replaces the truncated vanilla 60s thread dump with one that names the actual blocker. This is embeddedt's own suggestion.

## AsyncLocator × Lootr (1.18.2-1.21.x)

- Real incompatibility, both authors acknowledged:
  - Lootr noobanidus: https://github.com/LootrMinecraft/Lootr/issues/793
  - AsyncLocator-Refined Alvaro842DEV: https://github.com/Alvaro842DEV/AsyncLocator-Refined/issues/5
- Mechanism: AsyncLocator's post-locate callback looks up `IItemHandler` capability on the chest block-entity containing the treasure map. Lootr chests deliberately expose no capability → WARN `Couldn't find item handler capability on chest LootrChestBlockEntity` → map never updates.
- Fix shipped in **Alvaro842DEV's AsyncLocator-Refined** fork (NeoForge 1.21.1+). Original brightspark mod (incl. 1.18.2 backport) has no fix.
- **Whether the WARN spam alone causes a chunk-load deadlock is inferred from log timing, not documented in any tracker.** Treat it as a strong hypothesis, not a confirmed root cause.

### brightspark/AsyncLocator version-availability map
- GitHub tags start at `1.19.2-1.3.0` (Jun 2023). No 1.18.x branch in the official repo.
- `asynclocator-1.18.2-1.1.0.jar` (Dec 2022, `Implementation-Timestamp: 2022-12-18`) was a **CurseForge/Modrinth-only release that never made it to the GitHub repo.** No source available except by decompilation.
- Pack authors who need the Lootr-cap fix on 1.18.2 must currently build their own port — there's nothing on CF/Modrinth that has it.

## Rollback after watchdog kill (vanilla saving cadence)

Watchdog crashes `System.exit` the JVM **without running shutdown hooks**. Everything since the last successful autosave is lost.

Vanilla 1.18.x defaults:
- `autosave-interval` ≈ 6000 ticks = **5 min** between `level.dat` writes.
- `region/` directory chunks flush less often — sometimes 10-15 min between region-file mtime bumps.
- `sync-chunk-writes=true` in `server.properties` makes each flush durable but blocks the tick briefly during the flush.

Player-perceived rollback after a watchdog kill: **typically 5-10 min, can be worse if the hang itself preceded the kill**.

### No-mod mitigations
1. **Pterodactyl scheduled task running `save-all flush` every 60-120s** — biggest win, zero extra mods. `save-all flush` is what the `/save-all` command runs; it's safe to call while players are online, brief tick pause during the flush.
2. **Pre-restart sequence (already in SKILL.md):** `save-all flush` → `save-off` → `kick @a` → power restart. Eliminates rollback on planned restarts.
3. **Enable backups on the panel** — `feature_limits.backups` must be > 0; check via `GET /api/client/servers/<sid>` → some hosts gate this behind plan tier. Use as a safety net for catastrophic state, NOT as autosave replacement.

### Diagnosing actual save cadence on a live server
```bash
python3 /root/.hermes/scripts/ptero.py ls /world | head -10
# look at:
#   level.dat       mtime  ← most recent successful autosave
#   level.dat_old   mtime  ← previous autosave (delta = autosave interval)
#   region/         mtime  ← last chunk flush
#   playerdata/     mtime  ← last player save
```

## Pterodactyl file-listing pitfalls

- **`/files/list` paginates silently.** Without an explicit page param it returns ~25 entries. A directory with more files (e.g. a 60-mod `/mods` folder) will appear truncated. **Always check the data array length** vs. the directory's expected entry count, and request page=2, 3, ... until exhausted. Missing this caused a wrong diagnosis once — a mod that WAS installed appeared "not installed" because it was on page 2.
- **Default urllib User-Agent gets 403** behind Cloudflare/Wings on most game hosts. Always send a real UA.
- **`POST /command` returns 204 with empty body.** Command output only appears in the websocket stream. To programmatically read game-console responses (e.g. parsing `/list` for player count), you need the websocket from `GET /websocket`.
- **`feature_limits.backups`** field on the server object gates the backup endpoint regardless of API permission. If it's 0, `POST /backups` will 4xx even with a valid admin key.

## When the diagnosis isn't airtight — verify online

If the diagnosis depends on a "Mod A interacts with Mod B causing C" inference, **the inference is the weakest link**. Verify with a subagent dispatched with web + terminal tools before recommending a destructive fix or burning hours on a port:

- Check both mods' issue trackers for the exact WARN/error string with `gh search issues` or repo search.
- Check the mod's source on GitHub directly — `git clone --quiet` + `git log -S "<symptom string>"` is fast and definitive.
- Check the jar's `META-INF/mods.toml` and `MANIFEST.MF` for `Implementation-Version` and `Implementation-Timestamp` — confirms what's actually deployed vs. what GitHub claims is available.
- Report findings as VERIFIED / PARTIAL / UNVERIFIED with direct citation URLs. If your earlier claim turns out wrong, correct it openly with the evidence.

This pattern caught a wrong "the jar isn't even on disk" conclusion this session (it was — listing was paginated).

## Decompile / mod-archaeology toolkit

When you need to inspect a deployed jar's actual code (no source available, or to verify a CF-only release matches a GitHub branch):

```bash
# Download via Pterodactyl signed URL (faster than SFTP for bulk)
# See SKILL.md "Hunting jar-in-jar / embedded mods" for the xargs -P8 batch pattern.

unzip -l mod.jar | head                              # quick contents
unzip -p mod.jar META-INF/mods.toml                  # modid + version + deps
unzip -p mod.jar META-INF/MANIFEST.MF                # Implementation-Version + Timestamp
unzip -l mod.jar | grep -iE "<package>|<symptom>"    # find the relevant class
# For actual class decompilation, use CFR or Vineflower (not always pre-installed).
```

The `Implementation-Timestamp` from `MANIFEST.MF` is a strong signal — comparing it to GitHub tag dates tells you whether the deployed build is from a tagged release or a pre/post-release dev build.

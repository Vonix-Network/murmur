# Post-Deploy Mod-Online Verification

How to confirm a server mod (VonixGuardian, VSU, Viscord, LuckPerms, etc.) is **actually initialized and writing** after a deploy — not just "loaded" or "the JVM is running."

## The bug class this prevents

On 2026-06-30 I shipped VonixGuardian v1.1.0 to 6 Vonix servers and declared the fleet deploy "🟢 LIVE on v1.1.0" based on three signals that all looked positive:

1. `mcp_pterodactyl_get_server_utilization` → `current_state: running` ✓
2. `attributes.uptime` advancing on subsequent polls ✓
3. `vonixguardian.db` mtime had ADVANCED from earlier in the session ✓

All three were **misleading**. When the user later asked "is VonixGuardian loaded in FTB Architects?" I pulled `/logs/latest.log` and found:

```
[20:15:44] [...VonixGuardianForge/VONIXGUARDIAN]: VonixGuardian (Forge 1.20.1) loading.
[20:16:12] [...Guardian/VONIXGUARDIAN]: Booting VonixGuardian (db=mysql, theme=aqua, ...)
[20:16:12] [...HikariDataSource/]: VonixGuardian-MySQL - Starting...
[20:16:14] [...VonixGuardianForge/VONIXGUARDIAN]: Failed to boot VonixGuardian
java.lang.RuntimeException: Failed to get driver instance for jdbcUrl=jdbc:mysql://...
```

Every single fleet server had the **same** failure: mysql-connector-j wasn't bundled in v1.1.0, HikariCP couldn't resolve a driver class, and `Guardian.boot()` threw before any audit listener registered. The mod was **loaded but not online** — a no-op shell.

Why the proxy signals lied:
- `current_state: running` — the Forge JVM reached `Done (Xs)!` because the mod's `RuntimeException` was caught by Forge's event bus, not propagated. The vanilla server boot succeeded; the mod-specific init failed.
- `uptime` advancing — same reason. JVM is alive, just without VG functionality.
- `vonixguardian.db` mtime — **this is the trap**. The mtime I saw (20:10:26 etc.) was from the v1.0.4 process's SHUTDOWN-flush at announce-restart T-0, not from the new v1.1.0 process. The v1.1.0 process never wrote to the DB because Hikari init crashed before the writer queue started. Database files that already exist from a prior run can show a recent mtime that has NOTHING to do with the current process.

The user caught the issue. I had to redeploy as v1.1.1.

## Why state==running is not enough on modded servers

Forge / NeoForge run mods on event listeners. `ServerStartingEvent`, `FMLCommonSetupEvent`, etc. are registered through the event bus. If a listener throws:

```java
@SubscribeEvent
public void onServerStarting(ServerStartingEvent ev) {
    try {
        Guardian.boot(config);  // throws RuntimeException
    } catch (Throwable t) {
        LOGGER.error("Failed to boot VonixGuardian", t);
        // exception swallowed; server continues without this mod's functionality
    }
}
```

…the Forge event dispatcher catches the throw and continues to the next listener. The vanilla server thread completes `Done (Xs)!` regardless of whether YOUR mod's listener succeeded. Wings sees the `Done (` log line and flips `current_state: running`.

This is by design — one mod's failure shouldn't crash the whole server. But it means **"running" is a Minecraft signal, not a mod signal**. Every mod that has a meaningful init phase (database, network, listener registration) needs its own "ready" signal verified independently.

## The verification recipe

After ANY deploy that changes a mod's behaviour at boot (jar swap, config change, dependency change), run these checks in order. Don't stop at #1 or #2.

### 1. Wings state flipped from `starting` → `running`

```python
mcp_pterodactyl_get_server_utilization(server_id=sid)
# attributes.current_state == "running"
```

Necessary but NOT sufficient. Means the vanilla server reached `Done (`. Does not mean your mod initialized.

### 2. Fetch latest.log via signed download URL

`mcp_pterodactyl_read_file` is silently truncated at ~262KB, and modded boot logs routinely exceed that. `GET /files/contents` returns HTTP 400 `FileSizeTooLargeException` on the same files. The signed download URL bypasses both:

```python
# 1. Mint URL via MCP
result = mcp_pterodactyl_get_file_download_url(
    server_id=sid,
    file="/logs/latest.log",
)
url = json.loads(result)["attributes"]["url"]

# 2. Fetch in a single Python process (URL contains a JWT — do NOT reflect on a shell command line, agent will elide the token and produce a 404).
# Do this INSIDE the same process where you mint the URL, never echo it to terminal.
import urllib.request
data = urllib.request.urlopen(url, timeout=30).read().decode(errors="ignore")
```

URLs expire in ~10 minutes — re-mint if you delay.

### 3. Grep for the mod's "online" / "started" line

Every mod that does meaningful init logs an "I'm ready" line. Know the line per mod:

| Mod | "Online" line (case-sensitive substring) | Logger marker |
|---|---|---|
| VonixGuardian | `VonixGuardian online` | `VONIXGUARDIAN` |
| VonixServerUtilities (VSU) | `Vonix Server Utilities loaded` | `VONIX_SERVER_UTILITIES` |
| Viscord | `Viscord ready` | `VISCORD` |
| LuckPerms | `Successfully enabled. (took ` | `LuckPerms` |
| FTB Ranks | `FTB Ranks initialized` | `ftbranks` |
| Mixin companion (e.g. equipment guard) | `<ModName> <version> loaded` | the mod's own logger name |

### A mixin companion's readiness line — never use `Mixing <Mixin> into <Target>`

When the deployed JAR is a mixin companion, do **not** judge it from the absence of a `Mixing <MixinClass> into <TargetClass>` line. That line is emitted by Mixin only under verbose debug logging (`-Dmixin.debug.verbose=true`), which a production server does not set, so a perfectly applied mixin leaves no such trace. Reading its absence as "the mixin did not apply" produces a false alarm on a healthy deploy.

Judge a mixin companion from, in order:

1. the mod's own init line (e.g. `Linggango Equipment Guard 0.2.0 loaded (server-side equipment snapshot guard)`) — proves the `@Mod` constructor ran;
2. absence of `MixinApplyError`, `InvalidInjectionException`, or `Critical injection failure` anywhere in the log — proves no apply failure;
3. the behavioural signal under test (the failure signature no longer recurs) — the only real proof the mixin is doing its job.

The `Mixing ... into ...` line is available evidence only in a contained boot where you set verbose mixin logging yourself, and in that run confirm the target class name appears exactly as pinned.

Also expect and ignore these benign companion lines on a server-only mod: `Missing metadata in pack mod:<id>` and `Missing data pack mod:<id>` — a `side = "SERVER"` mixin companion ships no data pack and Forge warns about it on every boot.

Match in the log:

```python
import re
online = "VonixGuardian online" in data
booting = "Booting VonixGuardian" in data
failed = "Failed to boot VonixGuardian" in data

# Three-state diagnosis:
# online=True  -> 🟢 mod actually initialized
# online=False, booting=True, failed=True -> 🔴 init crashed (capture stack)
# online=False, booting=False -> 🔴 mod never reached its init phase (loader/JPMS/classloading)
```

The `failed=True` branch is the one I missed on 2026-06-30. If `booting=True` but `online=False`, **always** capture the stack:

```python
if failed:
    idx = data.find("Failed to boot")
    print(data[idx:idx + 1500])
```

### 4. Do NOT use database-file mtime as a writer signal

`stat $world_root/vonixguardian.db` showing a recent mtime does NOT prove the current JVM is writing. SQLite files retain mtime from the LAST process that wrote to them — that includes the prior run's `save-all flush` / shutdown sync. After an announced restart, the v1.0.4 process flushed at T-0 (mtime = restart time), then v1.1.0 booted, then `Hikari.start()` threw, then v1.1.0 never wrote — the mtime is still from the v1.0.4 flush, several minutes ago, looking "recent" relative to the deploy clock.

The right way to use the DB file as a writer signal:
- (a) record the mtime BEFORE the deploy,
- (b) wait until well after the new process should have written (give VG 60+ seconds of player activity),
- (c) verify the mtime ADVANCED past the pre-deploy value AND the new JVM start time.

Simpler: skip the DB-mtime check entirely and rely on the log line in #3.

## Fleet verification helper

For multi-server sweeps, parallelize the download in a thread pool. Re-mint URLs per server — they're scoped per file_path + server_uuid.

```python
import urllib.request, json, re
from concurrent.futures import ThreadPoolExecutor

def fetch_and_check(sid, name, mod_online_line, mod_booting_line, mod_failed_line):
    # 1. Mint signed URL via MCP (caller passes in result; this fn just downloads + greps)
    ...
    online  = mod_online_line  in data
    booting = mod_booting_line  in data
    failed  = mod_failed_line   in data
    snippet = None
    if failed:
        idx = data.find(mod_failed_line)
        snippet = data[idx:idx + 1200]
    return sid, name, online, booting, failed, snippet
```

Always report per-server `🟢 ONLINE` / `🟡 BOOTING-then-FAILED` / `🔴 NOT-BOOTED` with the stack snippet for any non-green cell.

## Deploy reporting discipline

Never write "🟢 LIVE on vX.Y.Z" without having executed step 3 (log-line grep). The shape of the report should be:

```
SERVER         STATE     v X jar present     boot-line       Status
FTB Architects running   ✓ 1.1.0             VG online        🟢
Sunlit         running   ✓ 1.1.0             Failed to boot   🔴 (see snippet)
```

If you find yourself writing "DB mtime advanced, so VG is writing" — STOP. That is the trap. Go back and grep the log.

## Pitfalls

- **`uptime: 367704` is milliseconds**, not seconds (the `mcp_pterodactyl` Client API quirk also called out at the top of the parent SKILL.md). Divide by 1000 before reporting "the server has been up for X."
- **Signed URL JWT redaction**: the agent's response-echo elides long opaque token strings. Mint URL → use URL → discard URL all inside one Python process. If you `print(url)` and then build a curl command that quotes the elided form, you'll hit HTTP 404 from the storage backend.
- **Mod-specific online lines drift across versions.** VonixGuardian's line has been stable as `VonixGuardian online` since v1.0.0 but other mods change theirs at major releases. When porting this recipe to a new mod, search the mod's source for the LOGGER call inside its `onServerStarting` / `onServerReady` handler and pin the exact substring.
- **Multi-line log fragments**: don't try to regex stack traces — use `data.find(failed_marker)` and slice forward 1200-1500 chars. Regex over multi-MB log files is slow and brittle.
- **One log per signed URL fetch.** Wings sometimes returns partial body on flaky connections. If `len(data) < 50000` for a known-large modded boot log, retry once before believing the result.

## See also

- `references/forge-crash-triage.md` — for when the `failed=True` branch hits and you need to interpret the stack.
- `references/announced-restart-workflow.md` — the announced-restart side; verification belongs strictly AFTER the post-T-0 boot completes.
- `scripts/ptero_fleet.py` — could be extended to include the mod-online check as a column; today it stops at state + uptime + player count.

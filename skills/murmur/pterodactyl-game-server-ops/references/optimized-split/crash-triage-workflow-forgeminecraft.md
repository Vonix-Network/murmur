# Crash triage workflow (Forge/Minecraft)

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

### Multi-server crash census ("how are servers doing crash-wise in the last 24h")

When the user asks for a fleet-wide crash health check (not a single-server deep dive), the workflow is **list `/crash-reports` on every panel server, bucket by 24h window, look for coordinated crash waves**. A wave hitting 3+ servers in the same time window is almost always a shared-dep problem (LuckPerms / Forge / a common library mod), not coincidence.

```
1. mcp_pterodactyl_list_servers — get all (sid, name) pairs
2. For each sid: mcp_pterodactyl_list_files(directory="/crash-reports")
   — read modified_at on each crash-*.txt entry, count those within last 24h
3. Bucket by hour. Servers that all crashed in the same ±30min window
   → almost certainly a single root cause.
4. Pull ONE crash report from each cluster to confirm root cause.
   Don't read every report — one per cluster.
5. Skip OFF-LIMITS servers from memory (e.g. fd02e4d8 Cobblemon-Journeys
   unless WeedMeister authorizes this turn).
```

Output the per-server count as a table with the 24h window and a one-line note per server. Lead with the worst offender. Call out coordinated waves explicitly — that's the actionable finding, not the raw counts.

The 2026-06-24 census found a 05:00 UTC wave (Berk + Protocol Zero + Stone Block 4 + Linggango + Sunlit) all on the same LP-5.5.57 / Java 21 class-version mismatch — one fix cleared the wave across all five servers.

### Player-reported inventory loss without a crash

**Before assuming rollback / mitigation schedule.** When players report "my X disappeared" / "backpack contents gone" / "items in chest vanished after restart" and `/crash-reports` is EMPTY in the relevant window AND `stats.uptime` exceeds the time of the earliest complaint, **rollback is physically impossible — do not propose a `save-all flush` schedule as the fix**, you will look like you didn't read the evidence. This is live mod-internal corruption (or griefing, or mechanics-ignorance) and the triage workflow is different. See `references/player-reported-inventory-loss-no-crash.md` — covers chat-log narrative grep, mod-source enumeration of delete-paths, hypothesis-burn discipline (you get 1-2 wrong theories before the operator stops trusting your diagnosis), and the source-grep-beats-decompile rule for mod investigation.

### Player-reported "stuck / can't move / can't eat" + Neruina suspended-ticking-entry message

**Symptom signature:** player message reads something like `'[Neruina] There is 1 suspended ticking entry'` and they cannot see anything / cannot move / cannot eat. Symptom **persists across rejoins and full server restarts** — that's the giveaway. Rollback theories and chunk-corruption theories both fail to explain restart-persistence.

**Root cause:** Neruina sets `neruina$errored: 1` (Byte) at the top level of the player's `<uuid>.dat` NBT when their player-tick throws an exception. The flag survives logout AND server restart. Until cleared from the playerdata file, every login re-loads `errored=1` and Neruina re-suspends the player's tick. The triggering exception is usually a mod-internal class-leak bug (e.g. Goety Doppelganger leaking `net/minecraft/client/multiplayer/PlayerInfo` into the dedicated-server tick path — Polarice3/Goety#19) — ModernFix catches the throw so the server doesn't crash, but Neruina still flags the player.

**Diagnostic shortcut:** if the player's complaint persists across restart, suspect `neruina$errored` BEFORE proposing teleport / rollback / world repair. Verify by reading the player's `.dat` with nbtlib and checking the top-level `neruina$errored` key.

**Fix:** stop server → download `.dat` → set `neruina$errored=Byte(0)` → upload (with server-side `.bak.<ts>` backup) → start. **`scripts/clear_neruina_flag.py`** packages the whole sequence — pass `<sid> <uuid>`, optionally `--teleport-spawn` if you also suspect the original chunk re-triggers the bug.

**Don't drive Neruina console commands from the panel** — `/neruina kill`, `/neruina clear_tracked`, etc. all require a player context (`A player is required to run this command here`). You cannot fix this from `/api/client/servers/<sid>/command`.

Full triage workflow, mod-bug catalogue (Goety Doppelganger and family), three-layer prevention plan (Neruina blacklist → mod fork → nightly playerdata sweep), and the nbtlib install dance are documented in **`references/neruina-suspended-player-tick.md`**.

### Single-server deep dive

**First, check whether the server actually crashed.** Three distinct "looks like a crash" signatures and what each one actually means:

| Signature | Diagnosis | Action |
|-----------|-----------|--------|
| Lots of recent `/crash-reports/*.txt` AND `uptime > (now - oldest_crash_mtime)` | **CrashAssistant non-fatal dump.** JVM kept running; mod caught + reported its own exception. | Skip per-file pulls. Read the rolled gz log over the window. |
| Log file truncates mid-line, **no crash report written**, `latest.log` restarts within seconds of the cutoff | **External SIGKILL / Wings restart / panel restart button.** The JVM was killed without a chance to dump. NOT a memory crash, NOT a tick crash. | Don't hunt for a stack trace — there isn't one. Investigate WHO restarted it: panel schedule, manual restart, Wings/host action, OOM-killer (rare on Pterodactyl with `oom_disabled: false` and ample headroom). Confirm via `stats.uptime` ≈ time since the new `latest.log` started. |\n| Log truncates DURING boot (after mod discovery, typically right after `Initialized transformers for transformation service fml` or mid-CoreMod loading) with NO crash report, container goes `starting → offline` repeatedly | **Silent JVM-abort during class loading.** A mod jar's bytecode or coremod transformer is making the JVM exit fatally without writing stderr. Often a class-version mismatch (jar compiled for Java 25+ on a Java 17/21 yolk — see LuckPerms-5.5.x trap), corrupt jar, or Mixin transform throwing a JVM-fatal verifier error. The Sinytra Connector silent-boot-kill (see `references/sinytra-connector-silent-boot-kill.md`) is a special case of this. | **First, check `/mods` `modified_at`.** If it changed between the last working boot and the failed boot, the regression is mod-side — revert mods/ to the last working state and the JVM will boot. Only after ruling out a recent mod change should you investigate JVM tuning or jar-class-version mismatches. |\n| `latest.log` ends with `Stopping the server` OR a `ServerHangWatchdog` / fatal exception stack trace immediately before truncation | **Real in-JVM crash or graceful shutdown.** | Continue with the stack-trace workflow below; pull the corresponding crash report. |

Concrete checks:
- Pull `stats` → `attributes.uptime` (seconds since JVM boot).
- Compute `now - oldest_crash_mtime`. If `uptime > delta`, the server didn't restart during the crash window → reports are **non-fatal noise**, not termination events.
- For the "truncated, no crash report" case: read the first 1-2 lines of `latest.log`. If it starts with a fresh `ModLauncher running:` timestamp ~seconds after the truncated log's last line, that's the smoking gun for external kill. Sunlit Cobblemon 2026-06-25 16:21:47 → 16:21:53 (6 second gap, no crash report) was this exact pattern.
- If actually fatal: continue with the stack-trace workflow below.

See `references/forge-crash-triage.md` → "CrashAssistant dumps ≠ server crashes" and "Log-content timezone vs. file-mtime timezone" for the full false-positive workflow and the UTC-vs-EDT pitfall that catches every multi-hour-window triage.

1. `stats` — confirm current_state, uptime, mem%.
2. `ls /crash-reports` — gap pattern between crashes tells you "frequency" (every 2h vs once a week).
3. Pull the 3-5 newest crash reports and diff their top stack frames. If they all match → systemic, not a one-off.
4. Read the **"Suspected Mod"** + first 6 frames of the top stack. ModernFix's `fix_loop_spin_waiting.BlockableEventLoopMixin` showing up as suspected mod is **almost always misleading** — it's the watchdog injection point, not the cause. Look at what comes BELOW it on the stack (ServerChunkCache, packet handler, tick task, etc.) — that's the real hang location.
5. `tail /logs/latest.log 200` — look at warnings in the 30s before the watchdog fires (60s tick). Repeated "moved wrongly" entity packets, AsyncLocator activity, mod-specific errors are the breadcrumbs.
6. `ls /mods` and grep for the suspected mods to confirm versions.

### Diagnosis confidence: cite, don't infer

When reading crash reports / log patterns, **distinguish what the stack trace literally says from what you're inferring about cause**. Forge crash reports carry a "Suspected Mod" line that the analyzer fills in heuristically — it is frequently wrong (ModernFix's `BlockableEventLoopMixin` is the canonical false positive; see https://github.com/embeddedt/ModernFix/issues/437). When proposing a culprit:

1. Quote the actual stack frames you're reasoning from.
2. Mark inferences as inferences (e.g. "the timing of WARN spam before the watchdog fires suggests…" not "AsyncLocator caused the deadlock").
3. If the user asks "verify these things online" or similar, that's a signal you presented inference as fact. Pull the actual upstream issues/source code, quote them, and update your own claim — don't double down.

A mod listing that "doesn't include X" might just be paginated. Re-list the full directory or `grep` across all downloaded jars before claiming a mod isn't installed. Detection one-liner for embedded/JIJ mods:
```bash
for J in *.jar; do
  unzip -l "$J" 2>/dev/null | grep -iE "<pkg>|<modid>" && echo ">>> in $J"
done
```

### Known patterns (verified Forge 1.18.2)
- **Crash-report file-size pattern: alternating ~78 KB + ~145-170 KB files, 2-4 minutes apart, 10+ in a session** → almost always the **LuckPerms-NoClassDef-on-PlayerLoggedInEvent** signature. The small file is the original `java.lang.NoClassDefFoundError: net/luckperms/api/node/Node` thrown from a Vonix-authored mod's join handler (`vonix_server_utilities`'s `RankSyncTask.onJoin` is the canonical caller); the large file is the `ServerHangWatchdog detected that a single server tick took 120.00 seconds` cascade that follows because the join exception leaves the tick loop wedged. Every player rejoin re-fires the same pair. Read just ONE small file to confirm the stack — don't burn time pulling all 10. Then jump straight to "Pre-swap dependency audit" — the fix is either disabling the offending mod or rebuilding it with the LP API correctly declared/guarded. Caught Isle of Berk 2026-06-24 and Sunlit Cobblemon 2026-06-24 with this exact signature.
- **ModernFix `fix_loop_spin_waiting.BlockableEventLoopMixin` as "Suspected Mod"** is a Forge crash-analyzer **false attribution** — author confirms in https://github.com/embeddedt/ModernFix/issues/437. The mixin only replaces a busy-wait with `LockSupport.parkNanos`, so it sits on the stack of any blocked tick. The real cause is in the frames below. **Fix:** install Fullstack Watchdog for crash dumps that aren't truncated.
- **`chunk_deadlock.ServerChunkCache_CurrentLoadingMixin`** is a **bugfix**, not a detector — it short-circuits re-entrant `getChunk()` calls during chunk-mid-load to return the in-progress chunk (restoring 1.16 behavior). Its presence on the stack means a *different* deadlock is happening that the fix doesn't cover. Source: https://github.com/embeddedt/ModernFix/blob/eol/1.18/forge/src/main/java/org/embeddedt/modernfix/forge/mixin/bugfix/chunk_deadlock/ServerChunkCache_CurrentLoadingMixin.java
- **`AsyncLocator -> Couldn't find item handler capability on ... LootrChestBlockEntity`** repeating → real Lootr × AsyncLocator incompatibility. Acknowledged by both authors: https://github.com/LootrMinecraft/Lootr/issues/793 and https://github.com/Alvaro842DEV/AsyncLocator-Refined/issues/5. Fix shipped in AsyncLocator-**Refined** (Alvaro842DEV's fork) on newer MC versions; the original brightspark mod (incl. backports like `asynclocator-1.18.2-1.1.0`) is **not patched**. Whether this causes a hard chunk-load deadlock is inferred from timing, not documented in any tracker — treat as strong hypothesis.
- **"X (vehicle of Y) moved wrongly"** burst → packet flood from a desynced mount. Symptom, not cause, but high rates starve the main thread.

### Hunting jar-in-jar / embedded mods
Sometimes mods like `brightspark.asynclocator` log activity but there's no obvious top-level jar matching. Possible reasons: (a) the jar exists but listing was paginated — re-list the whole `/mods` dir; (b) the mod is bundled JIJ inside another mod via `META-INF/jars/`. Detection:
```bash
# Download all mods, then:
for J in *.jar; do
  unzip -l "$J" 2>/dev/null | grep -iE "<pkg>|<modid>" && echo ">>> in $J"
  # Plus check JIJ:
  unzip -l "$J" 2>/dev/null | grep -E "META-INF/jars/.*\.jar"
done
```
Pterodactyl files API gives signed URLs via `GET /files/download?file=<urlencoded>` — `xargs -n2 -P8` downloads the whole mods dir in seconds.

### Bulk-downloading all server mods (verified pattern)

When you need to inspect every mod jar (e.g. hunt for an embedded class, audit versions, build a fork against the actual deployed set), download the entire `/mods` directory in parallel:

```bash
# 1. List mods, mint a signed download URL for each, write "name url" lines.
python3 -c "
import urllib.request, urllib.parse, json, os
PANEL=os.environ['PTERODACTYL_PANEL_URL']; KEY=os.environ['PTERODACTYL_CLIENT_API_KEY']
H={'Authorization':f'Bearer {KEY}','Accept':'application/json','User-Agent':'Mozilla/5.0'}
def get(p):
    r=urllib.request.Request(f'{PANEL}/api/client/servers/$SID/files/list?directory=' + urllib.parse.quote(p), headers=H)
    return json.loads(urllib.request.urlopen(r,timeout=30).read())
d=get('/mods')
for f in d['data']:
    a=f['attributes']
    if not a['name'].endswith('.jar'): continue
    url=f'{PANEL}/api/client/servers/$SID/files/download?file=' + urllib.parse.quote('/mods/' + a['name'])
    r=urllib.request.Request(url, headers=H)
    u=json.loads(urllib.request.urlopen(r,timeout=30).read())['attributes']['url']
    print(a['name'] + ' ' + u)
" > /tmp/all_urls.txt

# 2. Parallel download (8-wide).
mkdir -p /tmp/mods && cd /tmp/mods
xargs -n2 -P8 sh -c 'curl -sS -L -o "$0" "$1"' < /tmp/all_urls.txt
```

Pitfall: bash backgrounding with `&` works locally but Hermes' foreground guard rejects it — use `xargs -P` for parallelism instead. ~60 mods (~250 MB) finish in 30-60 seconds.

# VonixGuardian runtime ops quirks

VG is the Vonix-authored CoreProtect-style audit/rollback mod. This reference captures
operational behavior that only matters when you're actively running VG on a Pterodactyl
server — not the architectural / development side (that's in the VG repo's own docs).

Last verified: 2026-07-04 against VG 1.3.7 (Forge 1.18.2 / 1.20.1 + NeoForge 1.21.1 on the Vonix fleet).

---

## 2026-07-04 VG 1.3.7 fleet-safe defaults

For live modded Forge/NeoForge packs, "full proper logging" means all core moderation categories ON while keeping producer-flood traps gated:

- `logFile.enabled=true`
- Core categories ON: blocks, containers, items, entities/kill, explosions, chat, commands, sessions, signs, interactions, world events.
- `actions.mixinHotEvents=true`, but **`actions.entityChangeAllowlist=[]` and `actions.entityChangeLogAllEntities=false`** by default.
- Keep water/lava flow logging OFF unless explicitly testing a fluid incident.
- Keep `storage.persistNbt=false` unless the operator explicitly needs high-volume NBT evidence.
- On MySQL servers under load, queue can be raised to `maxSize=500000`, `batchSize=5000`, `flushIntervalMs=2000`; SQLite/shared-light servers can stay at defaults.

Do **not** seed `entityChangeAllowlist` with CoreProtect's vanilla griefer list on Forge/NeoForge. `LivingDestroyBlockEvent` is prospective and can flood `ENTITY_CHANGE_BLOCK` on HTTYD/Berk-style packs even when `entityChangeLogAllEntities=false`. See `vonixguardian-development/references/berk-entity-change-flood-2026-07.md`.

## Config file location & auto-write

VG auto-creates `/config/vonixguardian/config.json` on first boot if absent. Editing
the file is the supported way to change settings; there is no `/vg config set <k> <v>`
command and there is no env-var override path.

Edit pattern on VG 1.3.7:
1. If players are online, run `list` and send an in-game notice such as `say VG Config change for testing`; do not mutate players.
2. Read `/config/vonixguardian/config.json`, write a timestamped backup beside it, then write the edited JSON.
3. Send `vg reload`, then read the console response. `actions` changes hot-swap; database/storage changes may report `Requires restart`.
4. Send `vg status` and targeted `vg config get <key>` commands to prove runtime state.

Key sections (1.3.7):
- `queue` — `maxSize` (ring buffer capacity), `batchSize` (max records per sink flush), `flushIntervalMs` (worker poll timeout).
- `actions` — per-category booleans such as `logBlocks`, `logContainers`, `logItems`, `logInteractions`, `logWorldEvents`, `logEntities`, `logExplosions`, `logChat`, `logCommands`, `logSessions`, `logSigns`, plus producer gates like `mixinHotEvents`, `entityChangeAllowlist`, and `entityChangeLogAllEntities`.
- `logFile`, `storage`, `rollback`, and `database` — verify via `vg config get` where possible.

## Legacy <=1.0.3: `/vg reload` was not wired

The notes below describe older VG 1.0.3 behavior. On VG 1.3.7, `/vg reload` does hot-swap at least `actions` and reports `Hot-swapped`, `Requires restart`, and `Errors`; still read the command response because database/storage changes may require restart.

`/vg reload` is in `CommandSpec.RELOAD` AND registered on the dispatcher in every loader
(`mc-1.18.2`/`1.19.2`/`1.20.1` Forge, `1.21.1` NeoForge, Fabric variants). **The handler
is a literal placeholder:**

```java
// from mc-*/...common/GuardianCommands.java
public static int run(CommandContext<CommandSourceStack> ctx, Guardian g) {
    send(ctx.getSource(), ChatRenderer.warning(g.theme(),
            "[VonixGuardian] Reload is not implemented yet — restart the server to re-read config."));
    return 1;
}
```

Practical impact:
- **Every config change requires a full server restart.** No exceptions on 1.0.3 or earlier.
- When the operator reports "config changes aren't taking effect" or "I edited the JSON
  but VG is still doing X" — the answer is "yes, that's expected, VG needs a restart to
  re-read config." Don't burn time looking for caching / WAL / file-watcher issues.
- This applies to BOTH `config.json` field changes (queue sizes, per-category toggles)
  AND to category toggles (e.g. flipping `logInteractions: true → false`).

**When this surfaces:** if you ever staged a config change but didn't restart yet,
the operator will see no effect. Re-confirm a restart is in flight or scheduled.

If a future VG version actually wires reload, the `Reload.run` method will stop
returning the placeholder text — verify by sending `/vg reload` and reading the response.

## AsyncWriteQueue overflow signature

The `BatchedAsyncWriteQueue` is a bounded `ArrayBlockingQueue` (defaults `maxSize=50000`,
`batchSize=1000`, `flushIntervalMs=5000`) drained by a single daemon worker thread that
calls `SqliteSink.flush(batch)` via the SQLite DAO.

Submission rate >> drain rate → `queue.offer()` returns false → events dropped. The
queue logs a rate-limited (1 Hz) warning:

```
[ne.vo.gu.co.qu.BatchedAsyncWriteQueue/VONIXGUARDIAN_QUEUE]:
AsyncWriteQueue full — dropping actions (total dropped so far: 213085191)
```

The counter is cumulative across the JVM lifetime. Numbers in the 10^7-10^8 range over
minutes mean tens of thousands of events/sec are being submitted while SQLite can sustain
~10-15k inserts/sec on the single-writer-locked connection.

**High-volume offenders identified (Vonix modpacks 2026-06-30):**
- `CONTAINER_DEPOSIT` / `CONTAINER_WITHDRAW` — every hopper transfer fires one per item.
  Automated farm + storage networks (Refined Storage, Applied Energistics, Sophisticated
  Storage hoppers) generate thousands per second.
- `CLICK` (right-click interactions) — fires on every player block-interact, including
  bow/spell/wand spam, GUI clicks that mods route through interact.
- `ENTITY_SPAWN` — fires on chunk-load, mob-farm spawning, breeding, mod-summon spam.
- `LEAVES_DECAY` / `BLOCK_FORM` / `BLOCK_SPREAD` — fire on every world-tick that
  produces these events; chunk-loaded tree farms can dominate.

**Stopgap mitigation (immediate, config-only):**
Disable the high-volume categories and boost queue capacity:
```json
{
  "logItems":        false,   // kills DROP/PICKUP — automated farms
  "logInteractions": false,   // kills CLICK — modpack offender
  "logWorldEvents":  false,   // kills ENTITY_SPAWN/FORM/SPREAD/DECAY
  "queue": { "maxSize": 500000, "batchSize": 5000, "flushIntervalMs": 2000 }
}
```

Keep ON for moderation-critical categories: `logBlocks`, `logContainers`,
`logEntitiesKill`, `logExplosions`, `logChat`, `logCommands`, `logSessions`, `logSigns`.

**Proper fix (next VG release):** per-source rate-limiter in `EventGate` matching
CoreProtect's natural-event throttling, hopper-transfer coalescing within batch
(same item/slot/dest collapses to 1 row), auto-tune queue advisory log.

## `/vg lookup` doesn't see recent events until restart — DIAGNOSIS ONLY (not fixed yet)

**Symptom:** operator runs `/vg lookup u:X t:1m` immediately after a logged action.
Lookup returns 0 rows or stale rows. After a server restart, the same query returns the
expected rows.

**Suspect (verified 2026-06-30 by source-read, not yet root-caused or fixed):**
`SqliteDao` keeps a single `Connection` serialized via `ReentrantLock` with no
`PRAGMA journal_mode=WAL` and no explicit transaction isolation set. Both `query()` and
`flush()` take the same lock. Writes commit via `setAutoCommit(false)` → `commit()` →
restore-autoCommit per batch, which SHOULD be visible to subsequent reads on the same
connection. Two specific suspects, neither fully confirmed:

1. **User-ID cache miss path.** `AbstractJdbcDao.resolveUserOn()` keeps an in-memory
   `userIdByUuid` / `userIdByName` cache that's populated during INSERT but consulted
   by the query path via the query parser. If `QueryParser` resolves a name through a
   different path that races with cache-fill, lookups for a just-joined player can miss.
   Restart re-warms the cache from disk.
2. **Lookup starvation.** At submission rates >> drain rate (overflow scenario above),
   the writer holds the SQLite lock continuously, and lookup queries serialize behind
   every batch flush. Lookups don't return stale data, they just hang for many seconds —
   which a player perceives as "no response" / "wrong" until something releases the lock.

**Confirming which one is firing:**
- Ask the operator: "does the query EVENTUALLY return correct data if you wait 30+
  seconds, or does it return wrong/empty immediately?"
  - "Returns nothing for recent events, eventually correct after restart" → suspect 1.
  - "Hangs for 10-30s, then returns" → suspect 2 (queue starvation).
  - "Returns OLD rows but never the last N minutes" → also suspect 2 + writer is behind.
- Check `/vg status` for `queue.depth` and `queue.dropped`. If `depth` is anywhere near
  `queue.maxSize` or `dropped` is growing, suspect 2 dominates.

**Fix targets for future VG release:**
- Switch SQLite DAO to `PRAGMA journal_mode=WAL` + open a SEPARATE read connection for
  lookups so writer and reader don't share a lock.
- Push the user-ID resolution path through a `SELECT … RETURNING` upsert so cache fill
  happens at commit boundary, not at read boundary.
- Add a `/vg status` field showing time-since-last-successful-lookup so the operator
  can confirm starvation vs. cache miss without source-reading.

## Cross-dimension lookup bug (`/vg lookup u:X` returns events from all dims)

`AbstractJdbcDao.buildWhereClause` only filters by world when `worldSel` is explicitly
set in `QueryFilter`. CoreProtect's behavior is to default `worldSel` to the caller's
current dimension when no `w:` token is given. VG currently does not — so `/vg lookup
u:Player t:1h` returns matching events across overworld + nether + end + mod dims.

The inspector wand path on NeoForge IS correct (it passes `WorldSel(worldId, global=false)`
explicitly). Only the user-typed `/vg lookup` command without `w:` token has this bug.

Fix target: in `Lookup.run` / `runWithFilter` on each loader, when `qf.worldSel()` is
null and the source is a player, inject `WorldSel(currentDim, global=false)` before
calling `dao.query(filter)`. Don't add it to query-string parsing — keep filter parsing
loader-independent.

## Quick triage script

```bash
# Read current config and check for queue health
SID=<id>
# 1. Config
python3 -c "
import os, json, urllib.request, urllib.parse
P=os.environ['PTERODACTYL_PANEL_URL']; K=os.environ['PTERODACTYL_CLIENT_API_KEY']
H={'Authorization':f'Bearer {K}','Accept':'application/json','User-Agent':'Mozilla/5.0'}
url=f'{P}/api/client/servers/$SID/files/contents?file=' + urllib.parse.quote('/config/vonixguardian/config.json')
print(urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=15).read().decode())
"
# 2. Queue overflow signature in recent log
# Use signed download URL for /logs/latest.log (it'll be >256KB on busy servers)
# then: grep -c 'AsyncWriteQueue full' on the download.
```

## See also

- `references/forge-crash-triage.md` — generic Forge stack-trace analysis (not VG-specific).
- VG repo `core/src/main/java/network/vonix/guardian/core/queue/BatchedAsyncWriteQueue.java`
  — source of the overflow log format and drain behavior.
- VG repo `core/src/main/java/network/vonix/guardian/core/storage/jdbc/SqliteDao.java`
  — source of the single-connection-with-lock pattern that suspects 1/2 hang off of.

## VG-online liveness probe (`vonixguardian.db` mtime)

When you need a per-server "did VG actually load and start writing on this server?" check during a fleet-wide deploy or post-restart sweep, the cheapest signal is the mtime of `/vonixguardian.db` (server root, not `/world/`).

Why: on first/every boot, VG opens the SQLite DB and the batched write queue starts flushing within seconds of `Done (Xs)`. Any mtime within the last few minutes of "now" proves three things at once:

1. The mod jar loaded (otherwise the file wouldn't be touched at all on this boot).
2. The schema migration ran clean (DAO opens after migrate; failure leaves mtime frozen at pre-boot value).
3. The async write queue's worker thread is alive and draining (otherwise the file is opened but never touched after the schema-create).

How to read it cheaply across the fleet:

```python
# One MCP call per server, ~0.5 KB JSON back
mcp_pterodactyl_list_files(directory="/", server_id=sid)
# grep the response for the vonixguardian.db entry, read attributes.modified_at
```

`modified_at` is ISO-8601 UTC. Compare against the boot time (or just "within the last few minutes"). Verified across all 6 deployed servers in the 2026-06-30 v1.1.0 wave — every healthy boot had `vonixguardian.db` mtime within ~3 minutes of the restart power-action.

**Don't conflate with `/world/level.dat` mtime** — that proves Minecraft saved, NOT that VG loaded. They're different signals; check the VG db file specifically.

**Pre-deploy snapshot, post-deploy diff**: if you want to be airtight, list `/` BEFORE the restart and record the old `vonixguardian.db` mtime. After the restart, list again — the new mtime should be strictly newer. If it didn't move, VG didn't load on the new jar (boot is past `Done` but the mod is missing or threw on init). Investigate before declaring deploy success.

This is the same family as the "trust the `running` state transition, don't grep `latest.log` because of the truncation cap" rule in the parent SKILL.md — both substitute a cheap signal for an expensive-and-fragile one.

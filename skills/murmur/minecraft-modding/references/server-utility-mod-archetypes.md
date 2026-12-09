# Server Utility Mod Archetypes

Use this reference when designing or modifying server-side utility mods/plugins: claims, rollback, permissions, economy, admin tools, chunk pregen, performance helpers, moderation, chat/social, world management, analytics, or cross-server glue.

Goal: choose the right runtime (plugin vs server-side mod vs proxy vs hybrid), know the data model/hot events, and avoid searching for the basic architecture every time.

---

## 0. Runtime choice: plugin, mod, proxy, or hybrid

| Need | Best default | Why |
|---|---|---|
| Commands, permissions, chat, economy, simple gameplay rules on vanilla-compatible servers | Paper/Purpur plugin | Broad hosting/player compatibility, stable Bukkit/Paper APIs |
| Folia-ready high-concurrency plugin | Paper/Folia-aware plugin | Region scheduler discipline; no global main-thread assumption |
| Modded block/entity/item/worldgen behavior | Fabric/NeoForge/Forge server-side mod | Plugins cannot see or safely modify many modded internals |
| Client visuals/models/screens/keybinds | Loader mod, usually client+server | Plugins cannot ship client classes/assets to vanilla clients |
| Proxy login/routing/party/network messaging | Velocity/Bungee plugin | Runs before backend server and sees network topology |
| Cross-loader utility used on modded servers | Core engine + thin loader adapters | Reuse storage/commands/config; isolate event APIs |
| Vanilla clients plus modded backend internals | Hybrid plugin + optional mod bridge | Plugin remains base; mod bridge adds internals when installed |

If the user says "server utility mod" but does not require modded block/entity internals, consider whether a Paper plugin is cheaper and more compatible. If the server is a Forge/Fabric/NeoForge modpack and the utility must understand modded mobs/items/blocks, use a loader mod or a plugin+mod bridge.

---

## 1. Universal architecture for utility systems

Recommended package/module split:

```text
core/                     # pure Java when possible
  config/                 # versioned config, defaults, validation
  command/                # command model independent of platform
  permission/             # permission abstraction
  storage/                # DAO/repository, migrations, batching
  domain/                 # claims, audit records, economy ledger, etc.
  service/                # authoritative operations with validation
  scheduler/              # abstract scheduled/background work
  text/                   # messages, MiniMessage/Component conversion boundary
platform-paper/           # Bukkit/Paper adapter
platform-fabric/          # Fabric events/commands/network adapter
platform-neoforge/        # NeoForge events/commands/network adapter
platform-velocity/        # proxy adapter if needed
```

Rules:
- Core owns behavior; platform modules translate events/commands/types.
- Store UUIDs, dimension IDs, block/entity/item IDs, and primitive values in core; convert platform objects at edges.
- Commands call services, not event handlers directly.
- Permissions are checked at command/event boundary and again in service methods for safety.
- Every destructive action has a dry-run or preview path if feasible.
- All storage writes are batched/off-thread where safe; world mutation returns to the correct game thread/region.

---

## 2. Archetype matrix

### A. Audit logging / rollback / CoreProtect-like

Examples: block place/break, containers, entity kills, explosions, commands, chat, liquid flow, crop growth, item transfers.

Data model:
- Append-only event log: actor UUID/name, actor kind, action, dimension, pos/range, block/item/entity id, before/after state, time, cause chain, server id.
- Index by time, position/chunk, actor, action type.
- Keep source snapshot for rollback: block state, block entity data where safe, inventory deltas, entity type/NBT subset.

Hot events:
- Block break/place/use, explosion detonate, entity grief, inventory transactions, fluid spread, bucket use, crop/grow, command preprocess, chat, death/drop.

Pitfalls:
- Logging synchronously in hot events kills TPS.
- Container rollback can dupe/delete items if you log final state without transaction boundaries.
- Modded entities/blocks need generic registry IDs + NBT/components, not hardcoded vanilla lists.
- Fabric lacks some Forge/NeoForge griefing hooks; use Mixins only for gaps documented in the port ledger.

Validation:
- Place/break/rollback single block, chest contents, explosion, modded block entity, entity grief, fluid, crop.
- Query by radius/time/player.
- Restart with pending queue; no lost writes or duplicate rollback.

### B. Claims / protection / grief prevention

Data model:
- Region/chunk/polygon claim id, owner UUID, members/roles, flags, dimension, bounds, priority, expiration, trust graph.
- Fast spatial index by dimension + chunk/section.

Hot events:
- Block place/break/use, bucket, explosion, entity interact, projectile, piston, fluid, item frame/armor stand, block entity access, command teleport/sethome, mob grief.

Pitfalls:
- Checking a database on every block event is fatal; cache claim lookup by chunk/section.
- Pistons, fluids, explosions, projectiles, fake players, deployers, and modded machines bypass naive player-only checks.
- Cross-dimension positions must include dimension id.
- Claims need admin bypass and clear audit logging.

Validation:
- Owner/member/stranger actions.
- Piston pushing across boundary.
- Explosion just outside claim.
- Water/lava flow from outside.
- Projectile/fake-player/modded machine interactions.

### C. Permissions / ranks / LuckPerms-like adapters

Data model:
- Subject (user/group), contexts (server, world, dimension, region), nodes, inheritance, expiry, metadata.
- Cache resolved permissions with invalidation on update/login/context switch.

Hot paths:
- Command execution, chat formatting, GUI actions, claim operations, economy admin ops.

Pitfalls:
- Permission checks may happen very often; avoid async DB lookups inline.
- Context calculation must not touch unloaded chunks or slow APIs.
- Deny/allow/inheritance precedence must be deterministic and test-covered.

Validation:
- Direct user node, group inheritance, expiry, world/context-specific rule, reload/cache invalidation.

### D. Economy / shops / rewards / profiles

Data model:
- Ledger entries rather than only mutable balance: transaction id, source/sink, actor, amount, currency, reason, timestamp, metadata.
- Profile table/cache keyed by UUID.

Hot paths:
- Kill rewards, quests, shops, auctions, commands, GUI purchases, death penalties.

Pitfalls:
- Race conditions duplicate purchases if balance check and withdrawal are not atomic.
- Floating point money causes rounding bugs; use integer minor units or fixed decimal.
- GUI clicks can be replayed; server validates screen/session/item/price every time.

Validation:
- Concurrent purchase spam, insufficient funds, restart after queued writes, refund path, admin adjustment audit.

### E. Chat / social / moderation

Data model:
- Channels, mute/ban/warn records, filters, cooldowns, staff notes, private messages, ignore lists.

Hot paths:
- Chat event, command messages, join/quit, proxy messaging.

Pitfalls:
- Async chat events cannot safely touch world/player state without scheduler handoff.
- Cross-server chat belongs at proxy or message bus layer, not one backend server.
- Moderation actions must be auditable and reversible.

Validation:
- Mute/ban expiry, staff bypass, formatting placeholders, proxy/backend consistency, reload.

### F. Admin/world tools: WorldEdit-like, homes/warps/tpa, inventory tools

Data model:
- Selection/session per player, queued edit operations, warp/home records, cooldowns, safety checks.

Hot paths:
- Commands and scheduled edit batches rather than per-tick giant loops.

Pitfalls:
- Large edits must be chunked and cancellable.
- Never load unbounded chunks synchronously.
- Teleports need destination safety checks and cross-dimension handling.

Validation:
- Huge operation cancellation, restart safety, unloaded chunk behavior, permission bypass, rollback/undo.

### G. Chunk pregen / world maintenance / backups

Data model:
- Job id, world/dimension, shape/radius, current cursor, rate limits, start/stop state, progress, ETA.

Hot paths:
- Scheduled chunk work; no player-event hot path.

Pitfalls:
- Pregeneration can starve live gameplay; throttle by MSPT/TPS and active players.
- Backups must be crash-consistent; coordinate with server save/flush.
- Job progress must persist across restart.

Validation:
- Start/pause/resume/cancel, restart mid-job, low-TPS throttle, disk-full/permission error handling.

### H. Performance / optimization utility

Data model:
- Config rules, sampled metrics, optional diagnostics snapshots.

Hot paths:
- Tick events, entity activation, mob AI, chunk ticking, hopper/item merging, spawn caps.

Pitfalls:
- Optimization mods often change semantics; accepted deltas must be explicit.
- Do not hide real watchdog causes by suppressing symptoms.
- Profiling comes before changing rules: spark/timings/JFR/async-profiler as appropriate.

Validation:
- Baseline profile, changed profile, semantic test for redstone/hoppers/mobs/farms, rollback toggle.

### I. Gameplay rules / mob control / utility gameplay

Examples: sleep voting, mob caps, anti-cheese, boss events, seasons, difficulty scaling, quest triggers.

Data model:
- Rule set, phase/state machine, participant set, timers, per-world overrides.

Hot paths:
- Tick, damage, death, spawn, sleep, advancement/criterion, command.

Pitfalls:
- Use one authoritative state machine rather than scattered booleans.
- Tick loops should iterate active worlds/participants only.
- Boss/event state must handle logout, death, dimension change, restart.

Validation:
- Multi-player edge cases, restart, leave/rejoin, world-specific config, event cleanup.

### J. Scoreboard/tablist/bossbar/actionbar/status UI

Data model:
- View model per viewer, dirty flags, update interval, source services.

Hot paths:
- Periodic UI refresh, join/quit, score changes.

Pitfalls:
- Updating every line every tick for every player is expensive.
- Scoreboards conflict with other plugins/mods; define ownership and integration points.
- Bossbars/actionbars are UI only; do not store authoritative gameplay state in them.

Validation:
- Join/reload, multiple worlds/arenas, another scoreboard provider installed, rapid stat changes.

### K. Proxy/network glue / account linking / cross-server sync

Data model:
- Linked accounts, server registry, message envelopes, correlation IDs, retry state.

Runtime:
- Velocity/Bungee for login/routing; backend plugin/mod for in-game events; external service/DB/message bus for durable sync.

Pitfalls:
- Backend server cannot reliably know all proxy state unless proxy forwards it.
- Use signed/secret backend channels or trusted network boundaries.
- Idempotency keys prevent duplicate rewards/actions after retry.

Validation:
- Backend restart, proxy restart, duplicate message delivery, offline target player, permission revoke.

---

## 3. Event-to-data design checklist

For every utility feature, write this before coding:

```text
Feature:
Runtime target: Paper / Folia / Fabric / NeoForge / Forge / Velocity / hybrid
Authoritative service:
Data owner:
Storage:
Hot events:
Commands:
Permissions:
Config keys:
Async work:
Thread/region handoff:
Indexes needed:
Rollback/undo needed:
Reload behavior:
Proof commands/tests:
Accepted compatibility deltas:
```

If any field is unknown, inspect the repo/docs before implementing.

---

## 4. Threading and scheduler rules by runtime

- **Bukkit/Paper/Purpur**: most world/entity/inventory APIs are main-thread only. Async for DB/HTTP/file; schedule back before gameplay mutation.
- **Folia**: main-thread thinking is wrong. Use RegionScheduler for region-owned blocks/entities, EntityScheduler for entity-owned work, GlobalRegionScheduler for global state, AsyncScheduler for off-thread I/O. `folia-supported: true` is a promise, not a fix.
- **Fabric/Forge/NeoForge server mods**: world mutation belongs on the server thread unless target API documents otherwise. Use server execute/scheduler/task queues for handoff.
- **Client mods**: render thread/client thread rules matter; do not mutate server gameplay from client callbacks.
- **Proxy plugins**: no world state; communicate to backend safely.

---

## 5. Storage choices

| Scale | Storage | Notes |
|---|---|---|
| Tiny config/state | YAML/TOML/JSON | Human-readable, not for hot logs |
| Per-world mod state | SavedData / persistent state | Good for claims index, boss arena registry, world jobs |
| Per-block/entity/chunk state | BlockEntity / attachment / component | Keep local and synced as needed |
| Medium plugin data | SQLite | Great default if writes are batched and migrations are real |
| Large network data | MySQL/Postgres | Needed for multi-server economy/profiles/audit |
| Massive audit/analytics | DB + partitioning/retention | Plan indexes, retention, compression |

Storage rules:
- Schema version and migrations from day one.
- Use prepared statements/transactions.
- Batch hot writes; flush on shutdown.
- Never block the tick thread on network DB calls.
- Add retention/pruning for logs or disk will become the outage.

---

## 6. Command and config surface expectations

Every server utility should usually include:

- `/mod reload` with clear limitations; reload config/messages only unless state reload is explicitly safe.
- `/mod debug` or `/mod status` showing version, storage status, queue depth, loaded modules, active jobs.
- `/mod migrate` or automatic migration logs for storage upgrades.
- Permission nodes documented in plugin/mod metadata and README.
- Config with comments/defaults and validation errors that name the bad key.
- Audit log for admin/destructive actions.
- Dry-run/preview for bulk destructive ops.

Do not promise hot reload for stateful systems unless tasks, caches, listeners, bossbars, scoreboards, and DB handles are all reload-safe.

---

## 7. Porting utility systems between plugin and mod APIs

Use the existing `perfect-1-to-1-porting-workflow.md` for source-first porting, then apply these accepted-delta categories:

| Concern | Plugin side | Mod side | Accepted delta |
|---|---|---|---|
| Permissions | Bukkit/Paper permission service, LuckPerms API | Loader-specific permission API or own adapter | Permission backend may change; command behavior must not |
| Commands | Bukkit/Paper command map/Brigadier bridge | Brigadier direct | Syntax/feedback should stay equivalent |
| World events | Bukkit events | Loader events + Mixins for gaps | Missing hook requires documented Mixin or unsupported delta |
| Modded blocks/entities | Usually opaque/limited | Registry/NBT/components visible | Mod port should improve fidelity |
| GUI | Inventory GUI for vanilla clients | Real screens/menus if client mod present | Visual UI can improve; server-side behavior stays same |
| Threading | Paper main thread / Folia region | Server thread / loader callbacks | Scheduler semantics may change |
| Storage | Plugin data folder | Config/world save dir/mod data folder | File paths may change; schema should not unless accepted |

Proof for ports:
- Same command outputs for same inputs.
- Same permission outcomes.
- Same persisted data after migration/import.
- Same rollback/protection/economy result for a scripted scenario.
- Document every accepted delta in a ledger.

---

## 8. Subagent decomposition for fast utility builds

Safe parallel ownership cells:

1. Core domain model + service contracts.
2. Storage/migrations/repositories.
3. Command parser + messages.
4. Permission/context adapter.
5. Platform event adapter A.
6. Platform event adapter B.
7. Config validation/defaults.
8. Test harness/simulation scripts.
9. UI/status/scoreboard/bossbar layer.
10. Docs/examples/deployment.

Do not let multiple subagents edit the same Gradle/settings/config root unless the parent owns integration. Require each subagent to return compile status, changed files, and any API assumptions.

---

## 9. Final proof checklist

Before saying a server utility works:

- [ ] Build succeeded on target runtime.
- [ ] Booted in a real server or run task.
- [ ] Commands registered and permission failures are clean.
- [ ] Config defaults generated and invalid config reports useful errors.
- [ ] Storage migrates from empty and persists across restart.
- [ ] Hot event path profiled or at least inspected for sync I/O/allocation explosions.
- [ ] Async work hands back to the correct thread/region before world mutation.
- [ ] Reload/disable cancels tasks and flushes queues.
- [ ] Edge cases tested: offline player, world missing, chunk unloaded, entity dead, permission revoked, duplicate command/payload.
- [ ] For ports, gap matrix + accepted-delta ledger are updated.

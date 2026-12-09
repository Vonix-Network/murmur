# VonixGuardian assurance review + local test-bot smoke (2026-07)

Use when WeedMeister asks whether VG is “perfect,” “fully functional,” or wants a 100% functionality guarantee.

## Principle

Do **not** promise a literal 100% guarantee. Give the highest-confidence path and then execute as much of it as is locally feasible:

1. code review for logic/wiring contracts;
2. core regression tests for each bug found;
3. compile matrix for touched cells;
4. local dev-server smoke, preferably with a bot, before claiming in-game confidence;
5. call out remaining GameTest/modpack/canary gaps honestly.

## Local in-game simulation pattern proven in this session

A local NeoForge 1.21.1 dev server can be driven without touching live Pterodactyl servers:

```bash
cd /root/DEV/VonixGuardian
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:runServer
```

For automated interaction, a temporary Mineflayer harness works:

```bash
mkdir -p /tmp/vg-bot
cd /tmp/vg-bot
npm init -y
npm install mineflayer@latest --no-audit --no-fund
```

Use a bot to join the local offline dev server, place a block, break it, then inspect the local SQLite DB at:

```text
mc-1.21.1/neoforge/run/vonixguardian.db
```

Evidence target for block smoke:

```sql
select a.id,a.type,u.name as actor,w.world_key as world,a.x,a.y,a.z,a.target,a.meta
from vg_actions a
join vg_users u on a.user_id=u.id
join vg_worlds w on a.world_id=w.id
where u.name='VGTestBot' and a.type in (1,2)
order by a.id desc;
```

Expected rows:

- `type=1` `BLOCK_PLACE` by `VGTestBot`, target `minecraft:stone`.
- `type=2` `BLOCK_BREAK` by `VGTestBot`, target `minecraft:stone`.

RCON can be temporarily enabled in the untracked local `mc-1.21.1/neoforge/run/server.properties` for `vg status`/`stop`, but **restore it afterward**. Never carry RCON test credentials into tracked files or logs.

## Bugs found by assurance review

### ENTITY_CHANGE_BLOCK storage contract

Bad pattern:

```text
targetId = "old -> new"
targetMeta = null
```

This is display-only and breaks rollback/restore semantics.

Correct contract:

```text
targetId   = oldBlockId   # supports rollback restoring original block and EventGate block blacklist semantics
targetMeta = newBlockId   # supports restore re-applying the mutation
```

`RollbackEngine` should:

- rollback `ENTITY_CHANGE_BLOCK` → `setBlock(..., targetId, null)`;
- restore `ENTITY_CHANGE_BLOCK` → `setBlock(..., targetMeta != null ? targetMeta : AIR, null)`.

Add/keep a regression like `EntityChangeAttributionPolicyTest.recordedEntityChangeCarriesOldAndNewBlocksSeparatelyForRollback` and update rollback expansion parity expectations.

### `/vg reload` and PreLogEventHook

`reloadConfig` rebuilds `EventGate`. If `PreLogEventHook` is only added at boot, reload silently removes native pre-log cancellation.

Correct pattern:

- At boot, add `PreLogEventHook` **after** per-world and blacklist hooks so it is terminal.
- After reload rebuilds the gate and re-adds per-world/blacklist hooks, add `PreLogEventHook` again as terminal.

Pin with `GuardianReloadTest.reloadPreservesPreLogHook`.

## Verification bundle used

After fixes, run at least:

```bash
./gradlew -PbuildProfile=coreonly :core:build
./gradlew -PbuildProfile=mc1182 :mc-1.18.2:fabric:compileJava :mc-1.18.2:forge:compileJava -x test
./gradlew -PbuildProfile=mc1192 :mc-1.19.2:fabric:compileJava :mc-1.19.2:forge:compileJava -x test
./gradlew -PbuildProfile=mc1201 :mc-1.20.1:fabric:compileJava :mc-1.20.1:forge:compileJava -x test
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:fabric:compileJava :mc-1.21.1:neoforge:compileJava -x test
```

Then local bot smoke if feasible. Report “release/build clean” separately from “in-game smoke passed.”

## Honest remaining gaps to call out

Even after local bot smoke, do not claim universal perfection. Remaining higher-confidence layers are:

- checked-in GameTest namespaces (currently local NeoForge can show `Enabled Gametest Namespaces: []`);
- automated bot harness committed under a test/support area;
- TNT/explosion rollback, hanging entity place/break, container cap/TTL, modded entity fail-closed, rollback cancel/progress property tests;
- realistic modpack canary before fleet fanout.

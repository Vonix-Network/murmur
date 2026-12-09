# Berk / HTTYD `ENTITY_CHANGE_BLOCK` flood regression (2026-07)

## Symptom

On Isle of Berk (Forge 1.18.2, HTTYD / dragon-heavy pack), VonixGuardian v1.2.1 produced severe queue pressure immediately after deploy:

- `BatchedAsyncWriteQueue` WARN spam
- `AsyncWriteQueue full — dropping actions`
- Histograms dominated by `ENTITY_CHANGE_BLOCK`
- Example observed values: ~5.4M submitted `ENTITY_CHANGE_BLOCK`, ~4.1M dropped before shutdown
- Server lag / `Can't keep up` symptoms

This is **not** a DB/write-speed problem. The DB pool was healthy; the producer was flooding faster than any queue can safely absorb.

## Root cause

Forge/NeoForge `LivingDestroyBlockEvent` is a **prospective permission-check event**, not Bukkit/CoreProtect's actual `EntityChangeBlockEvent`.

CoreProtect listens to Bukkit's real state-change event, then applies a small vanilla griefer whitelist. Porting only the whitelist to Forge was unsafe: even nominally valid vanilla-style entities/modded subclasses can fire the Forge event at extreme rates because no block necessarily changed.

## Correct policy

Fail closed by default for Forge/NeoForge `LivingDestroyBlockEvent`:

- Record nothing by default, including CoreProtect's vanilla griefer list.
- Record only if operator explicitly opts in with `actions.entityChangeAllowlist`.
- `actions.entityChangeLogAllEntities=true` remains a dangerous emergency/admin override and should not be enabled on modded packs.

## Regression test shape

`VanillaGrieferSetTest` should assert:

- `minecraft:enderman`, `minecraft:ravager`, `minecraft:ender_dragon` return `false` by default.
- Explicit allowlist entries return `true`.
- `logAllEntities=true` returns `true`.

## Deploy verification after a fix

After boot on Berk or another mob-heavy pack:

1. Verify `VonixGuardian online`.
2. Wait at least 45–60 seconds under live mob load.
3. Inspect recent `latest.log` for:
   - no `AsyncWriteQueue full`
   - no `droppedTotal` growth
   - no histogram dominated by `ENTITY_CHANGE_BLOCK`
4. If flood persists, remove/disable VG immediately before further diagnosis.

## Operational lesson

For high-volume producer bugs, do not raise queue size as the primary fix. Queue pressure is a symptom. Fix producer gating first; use `/vg status`/histograms only to prove the producer is quiet.
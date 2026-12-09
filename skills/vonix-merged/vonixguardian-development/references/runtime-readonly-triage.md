# Runtime read-only triage for VG lag / missing-audit reports

Use this when a live VonixGuardian server reports ghost blocks, lag, missing TNT/explosion rows, or missing modded mob/dragon damage attribution. This is a read-only corroboration pattern: do not mutate live player state.

## Sequence

1. Scan source first, then runtime. Establish whether the relevant hot path can cancel, block, or do synchronous heavy work.
2. For block ghosting / lag suspicion, inspect:
   - Block break/place/right-click handlers for `setCanceled(true)`, resync packets, inspector-only paths, synchronous DB/file/NBT work, and thread sleeps/locks.
   - `Guardian.submit(...)`: confirm gating then queue submission.
   - `BatchedAsyncWriteQueue.submit(...)`: `queue.offer(...)` is non-blocking; queue full means dropped audit rows, not server-thread blocking.
   - Runtime config: `storage.persistNbt`, `actions.logInteractions`, `actions.logBlocks`, `actions.mixinHotEvents`.
3. Use read-only console commands through Pterodactyl, e.g. `/vg status` and `/vg config get <key>`. These are allowed because they do not change player state or world state.
4. Correlate live logs for `Can't keep up`, `moved too quickly`, VG queue depth/drops, and VG status rates.

## Interpretation patterns

- `queue depth 0`, `dropped 0`, storage health OK, and low mixin allocation rate strongly argue that VG is not the tick-stall cause. If the same log shows repeated `Can't keep up` warnings, treat ghost blocks as generic server tick starvation / overloaded-modpack behavior first.
- Normal block break cancellation in VG should only occur for inspector mode. If `Inspector.isInspecting(uuid)` is false, normal block break logging should not cancel or resync the player.
- `storage.persistNbt=false` means normal block break is not doing pre-break block-entity NBT serialization on the server thread.
- `actions.logInteractions=false` removes right-click interaction logging from the hot path.
- Missing TNT/chest explosion audit rows can be configuration, not code: `actions.logExplosions=false` gates `EXPLOSION` rows even when block logging is enabled.
- Missing modded dragon/mob block damage attribution is often expected with safe defaults: `actions.entityChangeLogAllEntities=false` and empty/null `actions.entityChangeAllowlist` fail closed. Add exact entity registry IDs to the allowlist; do not globally enable all entities on HTTYD/Berk-class packs unless intentionally accepting flood risk.

## Safe live keys to check

- `actions.logBlocks`
- `actions.logExplosions`
- `actions.logInteractions`
- `actions.logWorldEvents`
- `actions.mixinHotEvents`
- `actions.entityChangeLogAllEntities`
- `actions.entityBlockChangeMaxTracked`
- `storage.persistNbt`
- `rollback.explosionSupplementalReach`

## Report format

Keep the final short and operational: verdict, code evidence, runtime evidence, likely root cause, and safest next action. Avoid reprinting long log excerpts unless they are decisive.
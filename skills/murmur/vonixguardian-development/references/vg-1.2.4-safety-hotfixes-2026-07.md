# VG v1.2.4 safety hotfix lessons (2026-07-02)

Context: two concurrent Hermes chats/subagent waves were working on `/root/DEV/VonixGuardian` (`integration/v1.2.0`). Before continuing implementation, reconcile other-session reports with current `git status` and prefer source/test truth over chat summaries.

## Durable fixes / patterns

### Manual purge semantics

CoreProtect purge is retention-based: `/co purge t:30d` deletes data **older than** 30 days. VG's normal lookup parser represents `t:30d` as `sinceMillis = now - 30d`; passing that filter directly to DAO purge compiles to `a.ts >= ?` and can delete **newer** history.

Safe VG pattern:
- Validate `filter.sinceMillis()` is present and old enough for the configured floor.
- Convert it for the purge DAO call into a purge-only upper bound:
  - `sinceMillis = null`
  - `untilMillis = originalSinceMillis`
- Regression test with rows at now-40d, now-20d, now-1d; purge `t:30d` must delete only now-40d.

Files touched in the v1.2.4 wave:
- `core/src/main/java/network/vonix/guardian/core/rollback/PurgeEngine.java`
- `core/src/test/java/network/vonix/guardian/core/purge/PurgeEngineSemanticsTest.java`
- `core/src/test/java/network/vonix/guardian/core/purge/OptimizeFlagTest.java`

### Rollback/restore safety guard

Before rollback/restore planning, require an explicit time filter (`sinceMillis` or `untilMillis`). This prevents accidental unbounded world changes if an operator omits `t:`.

Pattern:
- Guard inside `RollbackEngine.plan(...)` before DAO query.
- Tests that intentionally call rollback/restore need a bounded fixture filter, usually `QueryFilter.builder().sinceMillis(System.currentTimeMillis() - 86_400_000L).build()`.

### Lookup freshness / stale-looking output

The historical steady-trickle queue flush bug is covered by `BatchedAsyncWriteQueueTest.steadyTrickle_stillFlushesWithinWindow`. If `/vg lookup` appears stale, also inspect command UX: an out-of-range page token can show empty/old-looking output. Clamp requested page to `[1, pages]` before computing DAO offset in all 8 `GuardianCommands.java` cells.

### Safe hot-path optimizations landed in same class of work

Low-risk optimizations with focused tests:
- `EventGate`: precompute enabled `ActionType`s once at construction.
- `BlacklistMatcher`: only lowercase actor/target fields when the relevant rule sets are non-empty or composite rules need them.
- `QueryCompiler`: cache common placeholder strings (e.g. `?,?,?`) for IN-list sizes.

## Verification checklist for this class of safety wave

- Targeted core tests for touched surfaces first.
- Then `./gradlew -PbuildProfile=coreonly :core:build`.
- Forge/NeoForge compile matrix via `-PbuildProfile=forgeonly`.
- Fabric cells compile individually (`mc1182`, `mc1192`, `mc1201`, `mc1211`) because aggregate Fabric can hit Loom classloader issues.
- `git diff --check`.

## Reporting preference

For WeedMeister, final reports after VG waves should be concise: pass/fail summary, key files/features, version, remaining blockers. Do not paste long build/test tails unless a failure needs exact evidence.
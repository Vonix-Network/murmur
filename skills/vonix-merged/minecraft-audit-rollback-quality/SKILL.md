---
name: minecraft-audit-rollback-quality
description: Use for CoreProtect-grade Minecraft rollback audits.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: minecraft
tags:
  - minecraft
  - coreprotect
  - audit
  - rollback
  - logging
  - forge
  - fabric
  - neoforge
---

<!-- provenance: hermes-oro:minecraft/minecraft-audit-rollback-quality sha256:bafec7028f284f78; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft Audit and Rollback Quality

## When to use

Use for Minecraft server-side audit, logging, lookup, rollback, restore, purge, migration, or forensic-recovery work, especially multi-loader mods modeled on CoreProtect. Use this skill before calling a mod release-ready, production-safe, or fully functional.

This is a class-level quality skill. It governs the evidence model, research, independent review, source audit, runtime matrix, and release gates. It does not replace loader-specific build skills or the evidence-gated orchestration skill.

For a project explicitly intended as a full CoreProtect remake, CoreProtect is the behavioral/reference baseline—not merely an API-compatibility target. Keep implementation identity, public-contract decisions, and compatibility claims separate from the upstream feature inventory.

## Operating principle

A logging/rollback system is a forensic state-repair system. Its primary correctness property is not that commands are registered or that tests compile; it is that:

1. the event that happened is recorded with correct attribution and state;
2. the query returns the correct rows without leaking unauthorized data;
3. rollback/restore mutates the intended world state;
4. persisted rollback state reflects confirmed mutation outcomes;
5. failures remain visible, retryable, and recoverable.

A worker report, source comment, structural contract, or green build is candidate evidence only. Acceptance is candidate-bound and requires independent verification.

## Required workflow

### 1. Pin identity and risk first

- Record base commit, dirty candidate paths, loader/version matrix, artifact policy, and external blockers.
- Hash the canonical session pin with its top-level `pin_digest` field omitted; do not compare that digest to the raw JSON file checksum.
- Treat a dirty worktree as a distinct candidate from its base commit.
- Classify this work at least R3 when rollback correctness, permissions, persistence, migration, production state, or audit integrity are involved.

### 2. Research the authoritative baseline

Use current official CoreProtect documentation/source and current loader event documentation. At minimum inspect commands and filters; count and pagination; rollback/restore/undo; purge safety; database migration; permissions; and event cancellation/listener ordering. Record URLs and exact contract claims. Reconcile historical local gap documents against current source; stale audit tables are leads, not proof.

When the owner asks for Fabric parity, maintain three separate evidence lanes: upstream CoreProtect source, any separately distributed CoreProtect Fabric implementation, and Fabric logging projects such as Ledger. Do not use Ledger to prove what a separate CoreProtect Fabric distribution implements. If the separate Fabric implementation cannot be inspected from authoritative source/tests, classify its exact rows as `UNVERIFIED`, not `MISSING` or `FULL`.

### 3. Build a feature/evidence matrix

For every user-visible command and every action type, trace:

`registration → permission gate → parser/context → shared service → DAO/compiler → formatter/mutator → persisted state → error path`.

For cross-project parity, add source-lane, exact upstream revision, and evidence class to each row. Use `FULL`, `PARTIAL`, `MISSING`, `UNVERIFIED`, or `INCOMPATIBLE`; do not turn a source/documentation limitation into a missing feature. Mark each claim as source-wired, unit-tested, structural-tested, compiled, packaged, or live-runtime-verified. Never collapse these labels.

### 4. Audit CoreProtect command parity

Verify, not merely search for: lookup user/time/radius/world/include/exclude/action filters; numeric radius bounds and coordinate overflow safety; `r:#global`, `r:#world_*`, vanilla shorthands, and WorldEdit absent/no-selection behavior; count-only behavior with no row query/rendering; permission filtering before count and pagination; pagination totals; rollback/restore temporal bounds, preview, exact IDs, and destructive scope; undo retry behavior; purge age floors, world/block scope, optimize, and migration confirmation.

If a flag is parsed but has no consumer, classify it as a contract defect or reject the flag in that context. Do not document dead behavior as supported.

### 5. Audit event coverage and attribution

Inventory `ActionType` constants and count producer callsites in every supported loader cell. A shared `submitX` method with zero loader producers is unsupported until proven otherwise. Check registration and packaged mixin metadata, cancellation ordering, player/mob/projectile/owner/command-block/natural attribution, dimensions and coordinates, duplicate suppression, chunk-load false positives, state/NBT capture, modded allowlists, and queue loss accounting.

#### Game-event hooks only see the paths vanilla instrumented

An audit tool that subscribes to `BlockPlaceEvent`/`BlockBreakEvent` records what the *events* report. Any mod that writes blocks directly — a modded explosion, a custom machine, a ritual, a terrain-swapping teleport, a ridden mount's breath — never raises those events and is invisible, while the operator sees an empty log and concludes no grief occurred. On a modded server that is most of the interesting activity, and the failure is silent: coverage looks complete because every event you hooked fires correctly.

The structural fix is to anchor one hook at the **block-write chokepoint** every implementation must pass through (`LevelChunk.setBlockState` on Forge/NeoForge; the equivalent on Fabric), observe pre/post state there, and record changes no other layer explained. This is how Ledger achieves coverage of mods it has never heard of.

The write layer knows **only** that a position changed. Two rules keep it honest:

- **Suppress duplicate recording against the attributed layer.** A player break raises an event *and* calls the write path; without suppression every break is logged twice, once with the player's name and once as `unknown`. Keep a bounded, short-TTL record of positions the attributed layer just wrote and skip those. Prefer a TTL over bracketing every handler individually — bracketing rots silently the moment a handler is added.
- **Record `unknown` as the actor, not a guess.** The write layer genuinely cannot attribute; inventing a suspect is worse than admitting it does not know.

Measure the cost before claiming it is free. The hook runs on every block write, and the per-call work is one state read plus a reference comparison — but on a busy server that is a real number, and "no performance impact" is a claim you have not measured.

For Fabric/Ledger comparisons, explicitly check mount/dismount, player-history/session lookup, rolled-back state filtering, item pickup/drop, container and hopper transfers, falling blocks, item frames, projectiles, explosions, natural blocks, fluids, fire, portals, crops, cauldrons, sponges, signs, jukeboxes, lecterns, and other entity/block state producers. Trace every claimed action through persistence, query, preview, rollback, and restore; an enum or mixin registration alone is partial evidence.

Use a per-cell support matrix when loader capabilities differ. Do not claim 1:1 parity from mirrored source files.

### 6. Treat rollback state as a transaction

The rollback engine must not mark rows or close an operation batch merely because mutations were enqueued. Require per-action outcomes (`applied`, `applied-with-fallback`, `failed`, `skipped`), batch statuses for complete/partial/failed/canceled/interrupted, acknowledgement before success, retryable failed IDs, and startup recovery that reconstructs operations rather than merely warning. Silent `WorldMutator` no-ops are not successful rollback evidence.

#### All-or-nothing is wrong for rows that expand to many positions

A single audit row can stand for dozens of world positions — an explosion row carries every affected block coordinate. Requiring every one of them to restore before the row counts as applied turns ordinary, unavoidable misses into a permanent failure: another mod claims a position, a player has already refilled it, a fluid immediately flows back. Demanding 100% makes every large blast report `REPAIR_REQUIRED` and leaves the operation batch open, so a rollback of a serious griefing incident can never report success no matter how many times it is retried.

Grade the outcome instead, and keep the three states distinct:

| applied | meaning | result |
|---|---|---|
| all | fully restored | success |
| none | nothing changed; no half-state exists | `FAILED` — plainly retryable, **not** a repair gap |
| some, small share missing | normal partial | success, log the exact count |
| some, large share missing | genuine repair gap | `REPAIR_REQUIRED`, keep batch visible |

The `applied == 0` case is the one most often got wrong: it must stay an ordinary failure. Escalating it to repair-required claims a half-restored world that does not exist, and buries a retryable row in `vg_repair_required` where nobody looks.

#### Rollback target for a "created something" action is the state it replaced

For action types whose meaning is *this appeared* (ignite, bucket-empty, structure-grow, portal-create, fluid-flow), rollback must **remove** the created thing and restore what was there before. Recording the block that appeared as the row's target makes undo try to re-place the very thing it should delete — the mutation fails every time, or silently paints fire over the ground the fire already consumed. Capture the pre-event identity at the recording site, where both states are in hand; the rollback path cannot recover it later.

Audit each created-vs-destroyed action type separately against its inverse. The pairing looks symmetric in an enum list and is not symmetric in the data.

**A "destroyed" type must restore, not clear.** The mirror of the above: burn/fade/decay rows name the block that was *destroyed*, so their inverse is a `trySetBlock` of that identity — not `tryClearBlock`. Clearing an already-air position returns false and puts every row of that type into the failure column, which reads as a rollback defect when the operation was simply wrong. Read the type's recording site to see which direction it names, and make the inverse match.

**A restore that cannot persist is not a failed restore.** Some blocks are conditional on their surroundings — vanilla fire without flammable support is removed on the next tick — so a restore that "does not hold" is the world's rule, not an error. Attempt the write and treat a state vanilla immediately reverts as done, rather than incrementing the failure count. Do not apply this leniency broadly: it belongs only to types whose state is environment-dependent, and the reasoning must be written down at the branch.

#### Return items to a container wherever they fit, not to the slot the row recorded

A container rollback means *these items belong back in this container*. Pinning it to the exact recorded slot turns the normal case into a failure: by the time an operator rolls back, the container has been used again, so that slot holds a different item, or the same item but full. One busy chest then fails hundreds of rows in a single batch and leaves the operation open.

Write the container-add path with a fallback chain — exact slot if it matches, then top up a matching partial stack, then any empty slot — and fail only when the container is genuinely full, which is a real, reportable condition:

```java
if (!ItemStack.isSameItemSameComponents(current, stack)) return tryAddAnywhere(c, stack);
int space = max - current.getCount();
if (space < stack.getCount()) return tryAddAnywhere(c, stack);
```

The same principle governs removals: preflight the full quantity so a refusal never partially consumes a container, but do not require the item to be *unchanged* since the row was written.

#### A single skip reason covering several causes is a diagnosability defect

When operators see `skipped=N (payload unreadable)` they look for corruption. If the real causes are (a) payload never captured because a config flag was off, (b) row has no actor so it cannot be aimed, and (c) genuinely damaged bytes, one bucket sends them hunting the wrong problem — and (a) is the common case, because capture flags often default off.

Split by **cause and remedy**, not by internal layer. Each reason needs operator-facing wording that names what to do: "no item NBT captured (storage.persistNbt was off)" is actionable; "unreadable payload" is not. Reserve the damaged-bytes reason for actual damage.

A related trap: plan-time validation that refuses a row for a *correct* reason still looks like a bug when the count is large. Before changing the validation, check whether the capture flag is off — the fix may be one config key, and the affected historical rows may be permanently unrestorable because the data was never recorded. Say that plainly rather than implying a code fix will recover them.

#### A failure log must name the row's own data

`mutation unsuccessful for action id=14356372 type=CONTAINER_WITHDRAW`, repeated 257 times, tells an operator nothing. Missing container, full container, and container holding different items are three different problems and the id alone cannot distinguish them.

Every per-row failure line should carry what a diagnosis needs: world, position, target identity, amount, and slot where applicable. It costs one log format string and converts an unactionable count into a readable one. This is the *first* thing to add when a batch fails en masse — it is often the difference between one more round and a solved defect.

### 6b. Attribute an explosion from the raw exploder, not the source mob

`Explosion.getSourceMob()` returns a value only when the source is a `LivingEntity`. A blast from a ridden mount (dragon breath), a projectile, or most modded explosion sources arrives with `getSourceMob() == null`, so the attribution resolver is never called and the row is written as `unknown` — while a player is demonstrably driving the entity that did it. Read `getExploder()` (Forge returns the raw source entity field regardless of type) as the fallback before concluding attribution is impossible.

```java
Entity source = explosion.getSourceMob();
if (source == null) source = explosion.getExploder();   // non-living and projectile sources
```

Then let the existing owner chain resolve — direct player, **controlling rider**, tameable/ownable owner, projectile owner (recurse), recent damage window. Check that chain before adding bespoke rider logic: it usually already handles mounts, and a parallel implementation that duplicates it will look plausible while never executing, because the upstream source was null to begin with. Confirm the input is non-null before crediting or rewriting the resolver.

Attribution fixes apply only to rows recorded **after** the fix. Say so explicitly rather than implying an existing `unknown` row becomes attributable; only fixes in the read/rollback path change existing rows.

### 7. Audit permission and privacy boundaries

Gate every command with a canonical permission node. Apply child action/category permissions before SQL count, pagination, rollback planning, and mutation—not only after fetching rows. Test self-scope versus view-others, explicit user filters, aliases, console, op fallback, LuckPerms present/absent, and explicit deny. Separate session visibility from IP visibility. Redact command strings and session payloads before persistence and JSON/file logging; loader-side hashing does not protect API/direct submit paths.

### 8. Audit storage, queue, and migration durability

Check SQLite, MySQL/MariaDB, and PostgreSQL separately: migrations, generated keys, transactions, indexes, query plans, and restart/reopen. Queues need bounded memory, observable drops/poison rows/sink failures/shutdown races, a durable spool/dead-letter or explicit hard-fail policy for forensic deployments, and migration quiescence that waits for both ring depth and in-flight sink batches. Label best-effort JSONL explicitly or make it complete/durable.

### 9. Run gates in the right order

Write failing tests first for confirmed defects and watch them fail. Patch the smallest shared-core behavior, then mirror only at loader boundaries. Run focused regressions, full core tests, each isolated loader build/package, artifact descriptor/dependency checks, and `git diff --check`. Run live server smoke tests for representative cells and expand to the full matrix for release claims. Re-pin after every candidate change; prior evidence expires.

## Release verdict rules

Do not accept unresolved P0/P1 issues involving false rollback success, unauthorized scope, silent audit loss without policy, secret/private payload retention, missing advertised producers, or unverified migration/recovery semantics. Report source/build passes separately from live blockers. Acceptance never authorizes deployment, publishing, migration, or external effects.

## References

- CoreProtect excerpts and the observed audit findings: `references/coreprotect-quality-audit.md`.
- Fabric/CoreProtect/Ledger source-lane rules, Ledger feature families, and the September 2026 comparison notes: `references/coreprotect-fabric-and-ledger-parity-research.md`.
- Pair with evidence-gated orchestration, production-change-verification, test-driven-development, and the loader/build skill.

## Pitfalls

- Treating command-tree parity as end-to-end behavior.
- Treating a separate or inaccessible CoreProtect Fabric distribution as covered because upstream Bukkit/Paper CoreProtect or Ledger has a similarly named feature.
- Treating a research limitation as proof that a feature is missing.
- Trusting stale gap documents over current source, or current source over live runtime evidence.
- Filtering unauthorized rows after count/pagination.
- Marking rollback rows by dispatch count rather than mutation acknowledgement.
- Assuming bounded queues are durable queues.
- Treating a parsed flag as implemented.
- Treating a shared submitter API as proof that every loader emits the event.
- Reusing evidence from a prior dirty candidate after a patch.
- Treating a large multi-position row (explosion) as an all-or-nothing unit, so a handful of legitimately unplaceable positions block the whole operation from ever reporting success.
- Escalating an `applied == 0` row to repair-required: no half-state exists, so it is a retryable failure, not a repair gap.
- Recording the created block as the rollback target for a "this appeared" action type, so undo tries to re-place what it should delete.
- Clearing an already-air position for a "destroyed" type (burn/fade/decay) instead of restoring the block that was destroyed, so every row of that type lands in the failure column.
- Pinning a container rollback to the exact recorded slot, so a busy container fails hundreds of rows at once instead of placing items wherever they fit.
- Collapsing several unrelated skip causes into one opaque reason ("payload unreadable"), sending operators after corruption when the real cause is a capture flag being off.
- Emitting a per-row failure line that carries only the action id, so a 257-row failure batch cannot be diagnosed from the log.
- Treating a second universe of failures (a new type, a new lane) as the same defect before confirming the previous one actually reached the server — check the deployed JAR hash, not the local build.
- Reading `unknown` attribution as unfixable without first checking whether the explosion source was simply null (`getSourceMob()` vs `getExploder()`).
- Adding bespoke owner/rider resolution beside an owner chain that already does it, instead of fixing the null input upstream.
- Theorising about a rollback failure from the code before reading the server's actual log for the failing action IDs and block counts.

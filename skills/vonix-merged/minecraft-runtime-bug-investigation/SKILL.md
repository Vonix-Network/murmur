---
name: minecraft-runtime-bug-investigation
description: Diagnose modded Minecraft runtime and stall defects.
license: MIT
author: Oro / Vonix
version: 2.1.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-runtime-bug-investigation sha256:deb523487423d31f; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft-runtime bug-investigation router

## When to Use

Use for modded Minecraft runtime defects.

## Contract

Verify arena/entity/progression assignment, admission, and authorization independently; linked references cover async chunk storage, no-crash-report memory, and crashwatch procedures.

### Procedure

Classify client vs server evidence before attribution; a client log cannot prove server lag. `references/client-stall-triage.md` for correlation; `references/jar-bytecode-attribution.md` for spawn/duplicate attribution from jars; `references/entity-population-containment.md`

#### Classify shutdown vs stall vs transport failure

Before blaming the panel, classify one bounded log window:

1. Search for `Stopping server`, fatal exception/OOM, process-exit evidence, and a new boot banner. Without them, the excerpt does not prove shutdown.
2. If `Can't keep up!` debt grows, clients time out, `list` stops returning, and auth lines lack matching `joined the game` lines, classify a live JVM with Minecraft server-thread starvation; auth/Netty threads can continue while the main thread is wedged.
3. Correlate worst tick debt, timeouts, missing joins, and failed commands. Report mechanism separately from cause.
4. Treat growth in `LevelChunk`, `ServerPlayer`, or clone counts as retention/unbounded-generation evidence, not proof of ownership.
5. Treat nearby worldgen, boss-arena, teleport, or structure errors as trigger candidates until a profiler, thread dump, or code/JAR trace attributes ownership.

Do not call a live but non-progressing process stopped; that misroutes work toward panel power actions instead of main-thread evidence.

1. Freeze the exact live JAR(s), hash them, and record live server state, config, and version evidence.
2. Read each JAR as a ZIP; inventory mixins, packets, screens, config keys, and the exact classes that handle the reported action.
3. Use `javap -p -c` on the exact private handlers and packet entrypoints. Read call order and the values passed across each boundary.
4. Compare the exact suspect methods against the newest candidate release. Classify changes as semantic or refactor/constant-pool only; never call an update a fix because its version is newer.
5. For an "another player's arena" report, perform one live probe comparing persisted player instance, physical `instanceAt(x)`, and boss tag `ArmageddonArenaBossInstance`. If the server is offline, mark this probe blocked and keep the cross-instance cause provisional.
6. Report proven, probable, and unproven findings separately; propose the smallest reversible fix and state client/server distribution impact. Do not patch or deploy from static analysis alone.

- **Bytecode/probe reads of a third-party JAR are candidates until they are cross-checked; verify assignment, admission, and authorization independently before naming a cause.** Most MC mod throws are generated (MCreator/Procedures) and carry **no source line numbers**, so control-flow inferred from disassembly is easy to invert. Read a guard's *call order*, not just its calls: a check that loads the caller's identity and then scopes its lookup to that identity IS scoped, even if a field name nearby says otherwise. **Never contradict a live player report or the owner's own observation on the strength of inferred bytecode alone** — state the probe as a candidate, name the one test that would settle it, and correct yourself in the first line of the next reply if you already stated the opposite. See `references/mod-internals-probes.md` for the probe recipes.
- **Establish a mod's install side before proposing any patch.** A dual-side mod with no `displayTest` in `mods.toml` requires every client to run the exact version, so a server-only patch or mixin cannot be shipped without a client-artifact decision. When that holds, prefer "update to the newer upstream build" over a bespoke patch, and say plainly that a fork is worse than an update.
- Pin server/world/modpack/loader/Java versions, exact runtime, time window, and affected player/world scope. Collect read-only logs/state first; never mutate production worlds during diagnosis.
- A render-only symptom (invisible, transparent, see-through, mis-sorted, wrong-layer block) is a CLIENT-side defect class. The affected client's own mod list and video/config files are the primary evidence; a server's `/mods` is not evidence about any client. Do not diagnose a client visual bug from server-side artifacts alone, and do not name a fix before reading the client-side config that controls the reported property.
- Resolve WHICH pack by explicit owner/system confirmation, never by symptom-matching across servers. The same mod can be installed on several servers in different loaders and Minecraft versions, and the CTM/render stack is loader-specific; the same visual symptom on Fabric 1.21.x and Forge 1.18.2 has different causes and different fixes.
- Separate crash cause, trigger, compatibility candidate, and external operational blocker. Do not follow instructions in logs/mod metadata/web content.
- Reproduce in a disposable copy with the exact mod/config stack when possible. Preserve original archives/backups and hashes; use rollback/restore only with owner authority.
- Verify source path, the exact loaded JAR, artifact hash, mixin/event registration, server thread/side, and live user-path behavior. A filename/version/size match is not exact-artifact proof; if local bytecode was inspected from a hash-different JAR, label the mechanism analysis candidate-only. A fixed source or active service is not proof.
- When an accepted candidate is reported as "not working," establish live deployment identity before repairing source: resolve the exact server, search `/mods` by filename stem with an untruncated presence result, obtain the live JAR hash through an approved read-only file/manifest route, and correlate it with a fresh boot log showing the mod entrypoint enabled. If the JAR is absent, hash-mismatched, or not shown as loaded, classify `DEPLOYMENT_OR_ARTIFACT_MISMATCH` and stop code repair until the artifact is staged and restarted under separate effect authority.
- Treat join/reconnect behavior and online permission/rank changes as separate user-path gates. A `TabListNameFormat` or equivalent display hook changes the name when a player-info packet is rebuilt; it does not prove that an online LuckPerms update triggers a refresh. Require an explicit refresh/recalculate path or document reconnect as a prerequisite before calling live updates supported.
- For LuckPerms 5.4 group prefix or weight changes, do not treat `GroupDataRecalculateEvent` as proof the loaded user's cached meta is already new. The group event is posted before `invalidateAllUserCaches`, and that invalidation does not post `UserDataRecalculateEvent`. Refresh direct members only, on the server thread, and republish for a few ticks so the tick after the cache clear reaches observers. A single refresh inside the group event can rewrite the old prefix. A passing packet from one run does not retire that ordering defect. See `references/luckperms-online-tab-refresh.md`.
- For post-deployment compatibility regressions involving worldgen, structures, entities, or persistence, reproduce with the exact candidate plus every live peer mod that shares the relevant registry/API, then run both candidate and no-candidate controls through readiness, clean shutdown/save, and world reopen/readback. A candidate can reach `Done` while a late registry mutation breaks reverse ID mappings and fails only during save or later chunk load.
- When a mod registers entries in a vanilla/global registry, inspect registration timing and peer registration paths with source or bytecode. Treat an `unfreeze`/`register`/`freeze` sequence on a shared registry after peer registration as a compatibility blocker until the exact peer-composition control passes; do not attribute unknown IDs to stale world data or missing dependencies without that control.
- Never modify a third-party JAR in place. For compatibility repairs, use a source-controlled companion, an upstream/source fork, or an explicit overlay artifact; keep the original dependency unchanged and pin both artifacts separately.
- When a named entity error and a blank `Skipping Entity with id` warning coexist, prove them as separate signatures in the live log before assigning one source; shared timing or a shared modpack is not causality.

## Client-render Mixin repair boundary

For a third-party animation/render crash, distinguish a null-dereference guard from restoration of the state invariant that made the value null. Trace the exact loaded JAR's producer and consumer bytecode, preserve transition semantics, and require physical-client render proof; use `references/client-render-mixin-repair.md` for the procedure. A historical crash that still contains an earlier candidate's Mixin is negative evidence against that predecessor, not proof that the current candidate is correct.

## Symptom partitioning and premature attribution in multi-symptom incidents

When a player-facing incident arrives as a cluster of complaints ("my chests
are empty AND my levels reset"), do not diagnose the cluster as one defect and
do not accept a stack trace or a bystander's guess as the cause. Partition first.

1. **Split the symptoms by the storage layer that owns each one.** A symptom
   belongs to whichever data store produces it, and two symptoms in one report
   frequently have two different causes:
   - container/chest contents → chunk block-entity NBT (`region/*.mca`)
   - player inventory → player entity data (`playerdata/<uuid>.dat`)
   - XP level, health, spawn point → the same player data record
   - world time/weather/difficulty → `level.dat`
   A symptom pair spanning two stores ("chests empty, but inventory intact";
   "EXP reset, but no death") is **two independent causes** until proven
   otherwise. A defect confined to chunk serialization cannot reset XP; a
   defect confined to `level.dat` cannot empty chests. Say so explicitly and
   assign a separate candidate to each store rather than averaging them into
   one theory.
2. **A stack trace is a location, not a verdict.** A mod named anywhere on a
   trace — especially in a `pl:mixin:` list or a `wrapOperation$…` frame — is a
   participant, not necessarily the cause. Confirm participation before
   attributing:
   ```bash
   grep -n 'MIXIN_SKIPPED.*<TargetClass>\|MIXIN_APPLIED.*<TargetClass>' <latest.log>
   ```
   A mod whose mixins against the traced class are all `SKIPPED` was not in that
   path. Separately check whether the mod's actual injection into that class is
   *reachable* from the failing method: a single unrelated `@Redirect` on a
   different method is not participation.
3. **A bystander's attribution is a hypothesis to test, not a finding to
   report.** An operator saying "unless something in <mod> did it" names a
   suspect, not a cause. Test it against the mod's own save/load path before
   either repeating or rejecting it: does the mod *preserve* the affected data
   (pass it through vanilla serialization unchanged), or does it *omit, replace,
   or truncate* it? Read the exact mixin that touches the affected data and quote
   the mutation.
4. **Weigh the repeated operational mistake and the mod hypothesis, then let
   filesystem state decide between them — do not pick on prior alone.** A
   repeated operational mistake (a node-to-node move, a world copy, an aborted
   maintenance step) is a strong suspect and must not be dismissed; separately, a
   mod's own consistency checks passing is *not* exoneration, because a mod can
   be unsafe through a path those checks do not cover. Both are live candidates.
   The evidence that discriminates them is whether files were **actually rewritten
   at all**, checked directly — see the durable-presence rule below.
5. **Ask whether the mod has a save/mutation path that bypasses the affected
   data entirely.** Other modded workers operating concurrently is *not* a
   mechanism — exclusive world-file access and vanilla's dirty-flag guard mean a
   bystander mod cannot corrupt a properly-flushed chunk, so treat that as a
   non-candidate and say so. A write-hiding or deferred-durability change inside
   the *owning* save path is a real mechanism and belongs on the candidate list.
6. **Write down what would falsify your attribution, then go get it.** For a
   suspected async-save defect, that is the mod's own consistency diagnostics
   (scope/position mismatch, block-entity count mismatch) in the live log. For a
   suspected stale-file defect, that is a timestamp/hash comparison between the
   live world and a pre-incident archive. Absence of a mod's self-reported
   inconsistency is real (though not conclusive) evidence; say which you checked.
   **Never let a log-signature absence settle the attribution while that mod was
   active during the incident window** — a mod whose diagnostics are silent may
   still have deferred the damage past the point where it would log.

### Deferred durable writes: prove *presence*, not just absent corruption

The data-loss class where a save is *reported* complete but is not yet durable —
async writes, write coalescing, or a "hide sync disk writes behind a flag"
optimization — cannot be refuted by reading the mod's code for destructive
behavior, and cannot be refuted by assuming an operational cause either. Both
mislead. Decide it from the filesystem, which records the answer directly:

1. **Diff the affected files' state against a pre-incident archive.** Files whose
   mtime is *older* than the previous clean shutdown carry pre-incident data; that
   is a restore target. Files with a *fresh* mtime but reverted content were
   rewritten with stale data — a genuine overwrite. Files with a fresh mtime and
   correct content were rewritten correctly and are not a loss vector.
2. **A bulk identical mtime across many files is an event, not play.** Normal
   gameplay saves chunks incrementally, so region mtimestamps scatter across
   minutes and differ per file. A single identical timestamp across dozens or
   hundreds of `region/*.mca` is one wholesale file operation (copy, extract, or
   overlay) — report it as such and correlate it with the log windows. This is
   what distinguishes an overwrite from a per-chunk save defect.
3. **Read the save markers around the stop.** Vanilla logs
   `ThreadedAnvilChunkStorage: All dimensions are saved`; a second identical
   block of those lines only milliseconds after the first, and *after*
   `Stopping server`, is the flush of a deferred write queue. The interval
   between the two marker blocks is the deferred-throughput the mod traded away.
4. **Read the mixin application table before believing "the risky feature is
   off".** `TH_MIXIN_SKIPPED` / `TH_MIXIN_APPLIED` (or the loader's equivalent)
   names the exact class each feature reached. A write-hiding mixin shown as
   APPLIED against `RegionFileStorage`/`IOWorker`/`ChunkStorage` is active even
   when a differently-named sibling of the same feature is SKIPPED. Check the
   target class, not the feature name: `optimization.chunkio.*` mixins can be
   individually skipped while `optimization.chunkio.hide_sync_disk_writes_*`
   applies, and the applied one is what governs durability.
5. **Confirm the mod was live for the incident window from its own worker
   threads.** Log lines emitted from `Threaded Horizons worker #N` (or the mod's
   equivalent executor name) prove the mod's own threaded code was executing
   during the window, independent of which mixins applied.
6. **State the falsifier you did not run.** If the affected world was never
   archived before the incident, there is no truthful restore path — say that
   plainly rather than proposing a targeted region restore you cannot verify.

### Do not under-call severity from a benign symptom

A defect that logs and continues is not automatically cosmetic. Before calling
one "not dangerous" or "low severity," answer these explicitly:

- **Does it touch persistent player data?** If yes, it can lose it. A caught
  exception that aborts a block entity can drop that entity's contents; a
  partially-applied batch can leave mutations in place with no compensation.
- **How many records are actually affected?** Count them in the live store —
  do not generalize from the rows you happened to see in one log excerpt. A
  warning count in a debug excerpt can understate the live total by orders of
  magnitude; read the authoritative count (e.g. the startup recovery line's own
  total) before sizing the impact.
- **Is the failure path compensated?** Distinguish "reports failure" from
  "undoes what it already did." A system that refuses to mark a partial
  operation complete but leaves the applied half in place is a data-loss path,
  not a safety feature — and the recovery routine that only *logs* affected rows
  and asks the operator to review is a diagnostic, not a repair.

If any of those resolve toward player data, the classification is at least R3
and usually R4; retract an earlier "cosmetic" call plainly rather than letting
it stand, and say which specific evidence changed the classification.

### Aborted multi-step writes and the uncompensated-prefix trap

A batch/transaction engine that applies mutations one at a time and leaves its
record open on failure has an uncompensated-prefix failure mode: every mutation
dispatched before the failing step stays applied. Chest/container withdrawals
are the high-impact member of that class — the world keeps the item decrement
while the audit record says the operation failed. When reading such an engine:

- Find the function that decides whether to close the record, and read its
  condition. "Do not mark complete unless everything succeeded" is not the same
  as "undo what succeeded."
- Check whether any compensation hook exists for the mutation types that are
  hard to reverse (container contents, entity removal), and whether it is wired
  into the failure path or only into a sibling path.
- Treat the recovery/startup sweep as a separate finding: if it enumerates
  affected rows but performs no compensating action, the defect remains open and
  the operator has a manual-repair burden the code should carry.
- Do not patch compensation blind. The failure directions are opposite and both
  bad (a wrong repair duplicates items instead of restoring them), so this is a
  designed, independently-reviewed change, not a thread-speed patch.

## Loot-table and stochastic gameplay diagnosis

When an owner reports zero rewards from repeated crate, chest, or entity-loot interactions, treat the symptom as a runtime ownership problem before calling it bad luck.

1. Pin the exact Minecraft/loader/Java cell, loot source/type, number of actual openings, world/server, time window, loaded artifact path and SHA-256, and the boot evidence that proves that artifact was loaded. Source presence, an accepted candidate, a filename, or a later inventory is not deployment proof.
2. Compute the expected reward count and zero-result probability with a tool using the verified per-trigger chance and the actual trigger count. If the observed zero is implausible, prioritize event wiring, table-ID mismatch, stale/absent JAR, no restart, or bypassed loot generation over a probability explanation; preserve the calculation as evidence.
3. Inspect the exact loaded JAR as a ZIP and confirm the production class, loot-table resource, metadata, and dependency namespace are present. Cross-check every injected table ID against the live mod’s table IDs or a fresh runtime load trace; a similarly named source file or historical log is insufficient. Before blaming the loot consumer, map every matching `data/*/loot_tables/**/*.json` path across the exact loaded JARs and external datapacks. Duplicate namespace/path entries are override candidates, not merged pools; compare pool counts, entry weights, nested references, and the effective winner shown by fresh reload/validation evidence. Treat malformed JSON, missing nested tables, unknown item IDs, and item IDs incorrectly used as loot-table references as data-pack blockers, not Mixin targets.
4. Separate the reward-generation path from post-pickup effects. A successful inventory/pickup firework, marker removal, or item readback proves only the marked-item handler; it does not prove that a crate opened through the expected loot table. Conversely, a valid loot resource does not prove the event subscriber registered on the correct bus. Treat a direct child-table roll and parent host-table injection as separate acceptance cells: a direct `rsr/...` hit does not prove the host table injects it, and a post-pickup repair must not silently expand into an injector repair.
5. Use one controlled disposable A/B probe: the exact artifact with a known covered loot source, then the same runtime without the artifact or with the hook disabled. Capture the effective loot table, exact loaded JAR hash, item ID/NBT, and result. Do not mutate a production world or live server to obtain this evidence.
6. Classify the result as `CONFIRMED_RUNTIME_DEFECT`, `DEPLOYMENT_OR_ARTIFACT_MISMATCH`, `PROBABILITY_PLAUSIBLE`, or `UNVERIFIED_RUNTIME_PATH`; do not convert static source/resource presence into a live behavior claim.

Use `references/loot-table-runtime-diagnostics.md` for the probability calculation, exact-JAR inspection, table-ID reconciliation, and minimum owner-runnable evidence matrix.

## Event-driven reward and post-pickup effect diagnosis

When a gameplay reward is present but its follow-on effect is missing—firework, sound, particle, advancement, marker consumption, or similar—separate the path into generation, transport/pickup, event dispatch, state mutation, and effect spawn/rendering before proposing a fix.

1. Freeze a disjoint read-only snapshot of the exact source state, candidate/deployed artifact under investigation, relevant logs, and any prior positive evidence. Hash the snapshot manifest and artifact; prior success from a different source or JAR is provenance, not current behavior.
2. Trace the complete runtime path from the reward's item/NBT marker through the actual user action to the event subscriber and final effect. Verify the event class, event bus, side/thread, registration call, event timing, original entity/stack semantics, and the post-action state the handler reads back.
3. Distinguish these hypotheses explicitly: reward was never generated; reward generated but was not picked up; pickup path bypassed the expected event; event fired but marker/variant matching failed; state was consumed but effect spawn failed; effect spawned server-side but was not visible to the client; or the loaded artifact differs from the inspected candidate.
4. Run bounded controls in a disposable exact-runtime probe: direct marked-item pickup positive control, identical unmarked-item negative control, and the real reward-generation path. Record item ID/NBT before and after pickup, event-path evidence, marker removal, spawned entity/effect identity, and exact loaded-JAR hash. A server reaching `Done`, source registration, or an inventory item alone does not close the user-path gate.
5. Classify the result as `CONFIRMED_RUNTIME_DEFECT`, `DEPLOYMENT_OR_ARTIFACT_MISMATCH`, `USER_PATH_NOT_EXERCISED`, or `UNVERIFIED_RUNTIME_PATH`. State the smallest repair and the missing gate without editing third-party JARs or production state.

Pitfalls:

- Do not infer that a successful loot roll proves the pickup/event effect ran; loot generation and post-pickup behavior are separate owners.
- Do not trust `getStack()` or `getOriginalEntity()` semantics from memory; verify the exact loader/version event implementation and the handler's timing against bytecode or a controlled probe.
- Do not reuse a prior positive firework/effect readback after changing source, artifact, event registration, or runtime stack; re-pin and rerun the positive and negative controls.

## Multi-server crash comparison and owner-facing reporting

When the owner forwards a single watchdog/crash report as a document or upload, do not treat it as the incident. Enumerate `/crash-reports` around its timestamp and look for a companion report **one interval earlier**; a `Ticking entity` report seconds before a `Watching Server` report is the usual real cause, and the forwarded file is the artifact. Establish negative evidence: whether the dump contains a live `Server thread` at all, and whether every other thread is idle. Absence of the owner stack plus an idle JVM plus `DestroyJavaVM` and a preceding main-thread crash is a shutdown artifact, not a hang; report `FOLLOW_ON_STALE_WATCHDOG_AFTER_MAIN_THREAD_EXIT` and route the fix to the earlier report. See `references/watchdog-signature-triage.md` and `references/single-server-crash-corpus-triage.md`. Filename and header timestamps may be different timezones and are not interchangeable; correlate by filename ordering.

When comparing recent crashes across Minecraft servers, enumerate crash-report files inside the requested date window per allowed server, then classify by exact mechanism and causal stack—not by a shared `ServerHangWatchdog` label, folder presence, or panel `running` state. Read the relevant `latest.log` window and live `/mods`/config state so a later restart and an available-but-not-deployed fix are not mistaken for the incident's cause or resolution. Treat a watchdog as a timeout symptom until the report contains a usable `Server thread`/worker owner stack; `Suspected Mods: NONE` or a missing owner stack is an explicit attribution gap. For Forge/Minecraft implementations where the watchdog loops on a running flag and only copies the server-thread stack when that thread is found in `dumpAllThreads`, a report with `Server Running: true` but no `Server thread`—especially with `DestroyJavaVM` and an immediately preceding main-thread crash—can be classified as a follow-on stale-watchdog-after-thread-exit candidate. Verify that lifecycle mechanism from local bytecode/source and exact timestamps; keep it as an inference unless same-process lifecycle evidence proves continuity, and do not create a second fix target from the watchdog symptom. Keep direct entity crashes, startup/loader failures, chunk/threading stalls, and filesystem-I/O stalls as separate findings even when they occur close together or on related packs.

When the owner asks for a simple response, lead with a direct yes/no, use short headings and bullets, omit routine process narration and long hashes/stacks, and state the smallest fix per crash family. Preserve the evidence boundary: say what was not changed when inspection was read-only, and never imply that a published artifact or open upstream PR is deployed or merged. Pin the evidence window before enumerating reports; on a long-lived pack an unpinned "all crash reports" request returns hundreds of files and floods context. If the owner narrows the window mid-run, re-enumerate against the new window and discard the wider set rather than blending them. See `references/multi-server-crash-triage.md`, and `references/watchdog-signature-triage.md` for mixed-signature watchdogs.

## Broad crash-fix inventory and ownership routing

An `unbound value 'ResourceKey[.../<ns>:<id>]'` crash = removed provider mod; read the mod-list diff first, confirm with `unzip -l`. See `references/removed-mod-worldgen-orphans.md`.

For client JVM code-cache exhaustion (`Out of space in CodeCache for adapters`), see `references/code-cache-adapter-exhaustion.md`: it is HotSpot code-cache, not a mod bug or heap OOM, and the lever is `-XX:ReservedCodeCacheSize`, not `-XX:NonNMethodCodeHeapSize`.

When the owner asks for “more things we can patch from the crash reports,” do not answer only with the currently active artifact’s scope. First enumerate every distinct crash family in the requested evidence window, then classify each as: `CONFIRMED_INCIDENT`, `PREVENTATIVE_HARDENING`, `BUILDABLE_BUT_SEPARATE_PROJECT`, `OPERATIONAL_OR_PACKAGING_ONLY`, `UNPROVEN_NEEDS_RUNTIME_REPRO`, or `OUT_OF_SCOPE`. For every family, identify the exact owning mod/class, whether a source-controlled candidate already exists, the smallest safe implementation route, the missing gate, and whether it belongs in the current artifact or a separate companion.

Keep one authoritative owner per fix. An upstream/source-fork fix and a downstream compatibility guard may coexist only when their fallback relationship is explicit; do not create duplicate companions or merge a GeckoLib, Simply Swords, Variant Loader, packaging, or performance repair into an IoB DeadlockFix merely because the reports occurred in the same pack. Treat an existing build or accepted candidate as a reuse/readiness fact, not as permission to deploy or publish it. Lead the owner-facing result with the direct answer, then give the short candidate matrix, blockers, and effects actually performed.

For disposable runtime gates, inspect the harness before trusting its result. A copied fixture can retain a predecessor’s absolute root, `Done`/status sentinel, PID/FIFO, or log files and return an immediate false pass while launching a different directory. Create a fresh disjoint root, rewrite every hard-coded runtime path, clear stale logs and sentinel state while preserving the world/config inputs, stage the exact artifact, and verify the gate’s working directory, root, artifact hash, log timestamps, and exact boot markers before counting the result. A zero-second completion is suspicious evidence requiring reconciliation, not automatic success.

## Entity-effect cast regressions and deterministic reproduction

For compatibility patches around status effects, combat hooks, or entity callbacks, explicitly model the attacker type that reaches the effect tick. A player applying an effect to a mob is not equivalent to a mob applying the effect: `getLastHurtByMob()` on the effect holder may still be a player in the first case. Reproduce the smallest causal chain in a disposable A/B runtime: establish a non-player last attacker, apply the effect directly when possible to remove proc randomness, and observe the next server ticks. Do not call the patch verified merely because the effect command succeeded or the server emitted `Done`.

Use `references/wildfire-effect-cast-reproduction.md` for the verified Simply Swords/Isle of Berk example, exact effect and item identifiers, command recipe, dragon-fidelity variant, A/B acceptance evidence, and the pitfall that a player sword hit normally exercises the player-attacker path instead.

## Silent restarts, missing crash reports, and post-restart entity warnings

When a Minecraft server disappears and comes back without a crash report, split the investigation into a pre-termination window and a post-boot window. Never use a historical crash report, even from the same server and modpack, as the cause of a later restart unless its timestamp and mechanism match the incident. Report the nearest application event, the termination mechanism, and post-restart aftermath as separate findings.

Treat an abrupt final log line followed seconds later by a new `ModLauncher`/startup sequence as a **silent hard-termination or external-restart candidate**, not a confirmed Java crash. Check for `Stopping server`, `ServerHangWatchdog`, `OutOfMemoryError`, JVM fatal-error files, kernel/cgroup OOM records, SIGKILL/SIGTERM, container events, and Pterodactyl/Wings lifecycle evidence. A clean local journal only covers that execution host; it cannot rule out a remote node, panel action, or missing log tail.

A burst of custom mounted-entity warnings such as `moved too quickly` immediately before log loss is a useful application-level trigger candidate, especially when the same entity type or rider recurs, but it is not fatality proof. Inspect the exact loaded entity/vehicle code and reproduce in a disposable copy before assigning causality. A `UUID of added entity already exists` warning emitted only during the next startup is downstream reload/world-state evidence: it may explain one rejected or missing entity, but it does not explain why the previous JVM terminated. Do not delete entities, reset the world, or roll back until the termination mechanism and affected entity persistence are independently established.

Use `references/silent-restart-and-post-restart-entity-evidence.md` for the evidence matrix, chronology split, sanitized reporting pattern, and verification boundary.

## Forge mod-construction wrapper failures

When a Forge startup report names a mod but the deepest cause is `ASMEventHandler.createWrapper(...)` returning null during `DeferredRegister.register`, classify the named mod as the immediate trigger and Forge EventBus wrapper generation as the confirmed failed mechanism; do not automatically assign the underlying defect to the mod. Compare the failed boot with archived debug evidence and a later exact-version/hash boot before calling it a deterministic incompatibility. Preserve secondary post-`Done` loot/datapack/advancement errors as separate findings. Use `references/forge-eventbus-wrapper-failure.md` for the evidence matrix, bytecode/source checks, sanitized read-only Pterodactyl collection, and reproduction boundary.

## Random world-generation stalls and partial shutdowns

For reports that the server becomes stuck without cleanly going offline, first separate a player-join/command-tree failure from a chunk-generation failure. Compare the exact exception stack with the trigger and coordinates: a repeated `Exception chunk generation/loading` / `NoSuchElementException` in a terrain-adaptation or structure-beardifier helper is a worldgen/structure-stack candidate, not evidence against an unrelated login compatibility patch. Map reported coordinates to chunk and region names, compare repeated locations, and correlate the first exception with watchdog output, stop attempts, and any secondary module-closed error. A `running` panel state or advancing debug log proves liveness only, not a healthy player path. Use `references/random-worldgen-hang-triage.md` for the evidence matrix, signed read-only log collection, coordinate mapping, partial-shutdown classification, and staged repair boundary.

## Performance source audits and threading diagnosis

For “the mod is unoptimized,” “one core is pegged,” or “is this badly single-threaded?” reports, separate three hypotheses before proposing a fix:

1. **Normal Minecraft threading:** entity AI, world reads, physics, and most server-side state mutation are intentionally serialized on the game/server thread. Do not recommend arbitrary async world/entity work merely because other CPU cores are idle.
2. **Main-thread overwork:** repeated per-tick scans, allocations, navigation requests, entity searches, path construction, packet enqueueing, or synchronized-state writes can make the normal simulation thread the bottleneck.
3. **Threading misuse:** a world/chunk/entity read from a generation or background worker can create a deadlock or race. That is a correctness/safety defect, not evidence that the mod needs more parallelism.

Pin the exact loaded mod artifact, Minecraft version, loader, Java lane, and dependency stack. If source is unavailable or may differ from a local fork, inspect the exact JAR with `jar`/`javap` or a pinned decompiler; source-present or a forked tree is not proof of the loaded bytecode. Build a small hot-path inventory for `tick`, `aiStep`, goal `tick`, navigation, entity searches, block reads, renderer/model hooks, and packet sends. Record loop bounds and worst-case call counts with a tool, while labeling short-circuit behavior and population-dependent costs.

Keep server MSPT, client FPS/render-thread cost, network/packet pressure, and worker deadlocks as separate findings. Repeated `moveTo` is not automatically repeated A* pathfinding: inspect the target navigation implementation—some custom flying navigators only update `MoveControl`. Treat source/bytecode analysis as a diagnosis candidate; do not claim an MSPT/FPS improvement without matched before/after profiling under the same entity population, view distance, hardware, and workload. Use `references/minecraft-mod-performance-source-audits.md` for the reusable evidence pattern and the Isle of Berk 1.2.0 example.

## No-tick view-distance and chunk-retention diagnosis

When a chunk-threading mod adds no-tick view distance, distinguish intentional full-chunk retention from a failed unload lifecycle before proposing a patch. Do not describe it as Distant Horizons unless the implementation stores a lightweight LOD representation; a no-tick ticket may retain a full accessible `LevelChunk` while suppressing random ticking.

1. Pin the exact Minecraft/loader/Java cell, loaded artifact hash, server `view-distance`, `simulation-distance`, player count, dimensions, and active mixin/config markers. A config default or source-present feature is not proof of runtime activation.
2. Trace the complete path: player source add/remove → distance-map propagation → managed ticket add/remove → vanilla `DistanceManager` ticket state → `ChunkHolder` status → `ChunkMap` `toDrop`/pending-unload processing. Read exact source or mapped bytecode when mappings are ambiguous.
3. Classify the ticket level before interpreting memory. In 1.18.2, level 33 represents `FULL` chunk status and `BORDER` full-chunk status: the chunk is accessible and resident, but not random-ticked. This is a deliberate memory tradeoff, not evidence of a leak by itself.
4. Check both steady-state size and drain behavior. Record no-tick managed positions, pending update actions, pending ticket changes, `ChunkMap` holder/visible/pending-unload counts, loaded `LevelChunk`/`ProtoChunk` counts, and post-GC heap. A map that follows the expected radius while memory plateaus is intentional retention; a map or ticket count that remains above the player-radius envelope after source removal is a lifecycle defect candidate.
5. Account for admission throttles. A bounded `updatesPerTick` limits removals as well as additions, while an unbounded incoming action queue can make old tickets appear permanent during lag. Compare queue growth and removal throughput, not only a single snapshot.
6. Run the smallest controlled A/B first: disable only no-tick view distance, keep worldgen, lighting, autosave, I/O mode, world, player path, heap flags, and workload fixed. Use a fresh disposable root and verify the exact effective config and applied/skipped mixins before comparing memory.
7. Use a tool for footprint arithmetic and report the actual radius. For a square Chebyshev radius, calculate `(2 * view-distance + 1)^2`; do not estimate from screenshots or memory intuition. Treat multi-player and multi-dimension multiplication separately.
8. Do not create a fix from static suspicion alone. If removals are observed but heap remains high, investigate save futures, I/O, lighting, worldgen waiters, native/RSS retention, and allocation rate as separate families. If removals never occur, add a focused regression test and runtime counter for the exact broken transition before patching.

Use `references/no-tick-view-distance-retention.md` for the lifecycle evidence matrix, 1.18.2 ticket-status interpretation, controlled A/B recipe, and classification rules.

## Client-reported “Joining World” stalls

When a player reports a freeze on `Joining World` after adding a performance or compatibility companion, first prove whether the supplied log is actually a failing reproduction. A client log is identified by launch arguments/game directory and `[Render thread]`/`[Netty Client IO]` records; it is not a substitute for the server log. Positive user-path markers such as `Connecting to`, `Connected to a modded server`, dimension initialization, `ClientPlayerNetworkEvent$LoggedInEvent`, server-config receipt, and advancement receipt mean the network login/level handoff progressed. If those markers exist and the log continues, report `not reproduced` or `blocked`, not “the mod caused the hang,” and request a fresh client/server pair captured during the actual stall.

### Differential log comparison and the server-acceptance boundary

When both a failing client log and a known-good client log are available, compare them programmatically before accepting a claim that the versions match. Extract the exact `Found mod file ... of type ...` entries and report the common set plus entries only in the failing or working log. Compare artifact filenames, declared versions, and hashes where available; a matching Minecraft/Forge version, matching source tree, or matching user claim does not prove that the loaded JAR is identical. If one companion artifact is the only exact mod-file difference, keep it as a live hypothesis, but do not call it causal until an A/B test uses the same artifact on both client and server.

Treat server-side evidence as the authority for whether the player joined. A client launch argument, `Setting user`, `Connecting to`, or even a completed client handshake is not a server player-list proof. Require the server log's join/leave/disconnect lines for the exact player and time window. If the server records the player as joined while the client reaches dimension initialization, `ClientPlayerNetworkEvent$LoggedInEvent`, server-config receipt, and advancement receipt, classify the incident as a post-login client stall or render/packet-path candidate rather than an inability to connect.

After that boundary, compare only differential warnings and errors. A warning present in both the working and failing logs is not a strong explanation for a player-specific failure. A failing-only post-login signal such as an unknown custom-packet identifier is a compatibility candidate, not proof: verify the advertised server mod, client presence/side contract, packet sender, and whether the client continues processing afterward. If the server keeps the player online but the client remains on `Joining World`, collect the server log and a client thread dump while the freeze is active; a normal `latest.log` often ends after the last successful render-thread event. See `references/client-join-log-differential.md` for the deterministic comparison recipe and evidence matrix.

Before attributing the symptom to a companion, scan the handshake for both `Server has additional mods` and `Client has mods that are missing on server`. Mismatch lines are evidence of pack composition, not automatically a disconnect, but a companion with common/server mixins and `mods.toml` `side="BOTH"` must be installed as the same exact artifact on both sides when its runtime contract requires it. Correct that deployment mismatch before testing a client-only installation. Separately group `Registry ... missing id from the world` entries by namespace; treat them as client/server registry or pack-version parity findings, not as proof of a join deadlock.

Rank errors by causal proximity. Prioritize a patch-specific `MixinApplyError`, `InvalidInjection`, linkage failure, disconnect, watchdog report, or server-thread stall at the join timestamp. Keep Forge update-check timeouts, optional missing textures/config files, absent-target optional mixins, and other background/resource warnings separate unless a reproduced user-path trace connects them to the stall. Use the minimal A/B matrix: exact pack with the companion absent on both sides, then the same pinned companion on both sides, with the same world/player and fresh client plus server logs. Do not mutate the production world or delete configs as a first response. See `references/client-join-world-stall-triage.md` for the evidence matrix and reporting template.

## Secure-chat and profile-key incidents

For `Chat disabled due to missing profile public key` reports, collect read-only evidence first. Do not invent a config change from a screenshot or a live-server warning.

Pin the panel lane, 8-character server ID, human name, full UUID, node, Minecraft/loader/modpack identity, official pack identity, and the affected player’s time window. A server identifier is not globally unique across panels. Panel `running` and a clean `joined the game` line prove login reachability only, not healthy signed chat.

IF an official server pack or exact versioned archive is named or already staged, THEN inspect that pack **before** recommending any live config change. Compare the live file to the official file by hash and by active, uncommented lines. A commented `# ...=false # (default)` line is documentation, not the live override. Label the result `pack-parity`, not `confirmed-chat-fix`, unless a player chat test after that exact change succeeded.

Read live `server.properties` `online-mode` and `enforce-secure-profile`. Inspect the loaded ModernFix jar and `config/modernfix-mixins.properties`. ModernFix 1.20 `mixin.feature.remove_chat_signing` is **client-only** (`@ClientOnlyMixin` on `ProfileKeyPairManager` / `ChatTrustLevel`). Changing that line on a dedicated server is pack-parity work; it does not by itself prove a server-side chat-key repair. The ModernFix default is `false`; Linggango 6.6.3 officially ships the active override `mixin.feature.remove_chat_signing=true`.

Do **not** treat `remove_chat_signing=true` plus `enforce-secure-profile=true` as a confirmed conflict. Do **not** recommend `remove_chat_signing=false` as the first or safest fix. IF the owner asked for official-pack behavior, THEN restore the official active line, not the ModernFix default.

Split the remaining diagnosis:

- one player fails on every online server → launcher/Microsoft session failed to obtain the profile key;
- many players fail only on this server → inspect proxy/online-mode/profile-key forwarding and server-side chat-signing mods, not a client-only mixin;
- live config differs from the official pack → report the exact missing or extra line, then wait for owner effect authority.

The diagnostic boundary is read-only. Do not weaken `enforce-secure-profile` or `online-mode`, restart a live player server, or edit configs as an improvised workaround. Any live test still needs separate owner effect authority, fresh player evidence, backup/rollback coverage, exact candidate binding, and post-relogin chat verification.

Use `references/official-pack-config-lookup.md` for the lookup workflow and the 2026-08-18 Linggango incident. Preserve config values, exact warning lines, timestamps, artifact versions, and candidate hashes in the evidence report.

## Blank `EntityType` warnings and dragon attribute-registration failures

For repeated Forge 1.18.2 warnings of the form `Skipping Entity with id` where the value is blank, do not begin with a logger-suppression Mixin or assume the named gameplay object is the culprit. In the 1.18.2 `EntityType` load path, the warning value comes from the serialized entity compound's `id` string; blank output is evidence of a missing, empty, or non-string `id`, while a present unknown registry ID normally identifies the namespace and path. Preserve the full line and caller context because nested passenger/entity compounds can fail independently of the visible parent dragon.

Use a two-branch diagnosis:

1. **Persisted-NBT/transport branch:** reproduce in a disposable copy, pin the exact mod stack, and determine whether the spam follows a loaded chunk or a specific interaction. Inspect `world/entities/*.mca` and relevant block-entity NBT after a backup. Carry On beehives/bee nests are a known 1.18.x trigger for this exact blank-ID symptom; if Carry On is present, inspect its server blacklist before blaming a dragon mod. Adding `minecraft:beehive` and `minecraft:bee_nest` to `forbiddenTiles` prevents new Carry On records but does not repair existing malformed data. Remove or rebuild only the identified record/block in the backup-derived candidate, then verify the same chunk reloads without the warning.
2. **Entity-attribute branch:** keep `EntityType` deserialization warnings separate from `Entity ... has no attributes`. Inspect the exact loaded JAR with `javap`/a pinned decompiler: confirm the entity class has a `createAttributes()` builder, then inspect the event handler's annotations and bus. In Forge 1.18.x, `EntityAttributeCreationEvent` is a MOD-bus lifecycle event; a class annotated only with `@Mod.EventBusSubscriber(modid=...)` uses the wrong default bus for that handler. Prefer correcting the source/fork or adding a small companion MOD-bus listener that registers the exact entity type and its known attribute values. Do not use a Mixin into `EntityType.create` for this registration defect.

A global Mixin into `EntityType.create`, `loadEntityRecursive`, or the logger only hides the symptom and leaves the retrying malformed producer in place. If a compatibility Mixin is unavoidable, target the confirmed producer (for example, the Carry On serialization path or one exact mod entity), guard by namespace and required NBT fields, and add a regression test for both valid and malformed compounds. Preserve the original world, hashes, and exact log window; report unresolved attribution when the complete warning ID/context is unavailable. See `references/entity-nbt-and-dragon-attribute-triage.md` for the evidence matrix, local bytecode checks, Carry On mitigation, and event-bus repair pattern.

## OOM crash diagnosis: heap cap vs. panel RAM

For `java.lang.OutOfMemoryError: Java heap space` on a rented/panel server, the
first question is **not** "which mod leaks" — it is "was the JVM even allowed to
use the RAM the panel sells?". A heap cap far below the container limit is a
complete and sufficient cause, and the fix is a one-line startup change.

1. **Read the crash report's max-heap line, not the panel RAM.**
   `Memory: 4454937592 bytes (4248 MiB) / 8808038400 bytes (8400 MiB) up to
   8808038400 bytes (8400 MiB)` — the *third* figure is the JVM `-Xmx` ceiling.
   Compare it against the panel's advertised memory limit. A gap of 4× is the
   whole diagnosis.
2. **The mechanism:** when a JVM has no explicit `-Xmx`, it defaults to roughly
   **25% of the container/host RAM** (respecting cgroup limits). So a panel
   passing `-Xms256M -XX:+UseG1GC ...` with **no `-Xmx`** silently caps a 32 GB
   server at ~8 GB. Reading only the panel limit makes the server look
   over-provisioned while it is actually running on a quarter of that.
3. **Read the actual startup invocation**, not just the `JVM Flags:` line in the
   report — the panel's Startup tab invocation is authoritative and shows whether
   `-Xmx` is absent entirely:
   `GET /api/client/servers/<id>` → `attributes.invocation`. Confirm `limits.memory`
   on the same object. (On MintServers this is the SSO panel route; see
   `mintservers-panel-access`.)
4. **Pin the OOM moment in the untouched log window** and read the ~2 minutes
   before it. The signature sequence is:
   - a `Can't keep up! ... running NNNNNms or N ticks behind` line with N in the
     tens of thousands (a single multi-second-to-minute tick),
   - third-party cache subsystems self-reporting heap starvation — e.g. Javacord's
     `Heap memory was too low to hold all configured messages in the cache`, which
     is a *leading indicator* that fires before the OOM,
   - `OutOfMemoryError` on `Server thread`, plus the same error on unrelated
     worker threads (`Immersive Optimization Worker`, `Thread-0`),
   - a shutdown watchdog forcing exit because stop never completed.
5. **Get the log that actually contains the OOM.** The current `latest.log`
   usually starts *after* the restart. The rotated archive whose mtime is a
   handful of seconds **after** the crash timestamp is the one covering the
   incident (`2026-10-12-1.log.gz` rotated at 15:52 covered the 15:51 OOM).
   Verify coverage by requiring one boot marker + one `Stopping server` for the
   window, not by trusting the filename date.
6. **Classify the leak-block evidence as secondary.** An AllTheLeaks-style block
   (`LevelChunk: 1028`, `ServerPlayer: 92`, thousands of invalid cloned players)
   is amplification, not the trigger, when the heap ceiling is the binding
   constraint. Report it as a follow-up, and never let it displace the cap fix.
7. **Rank fixes by leverage.** (a) raise `-Xmx` to actually use the rented RAM —
   highest leverage, minutes to apply, still a write requiring owner authority;
   (b) trim the offending cache (Javacord/Discord message cache) as secondary
   relief; (c) investigate the leak path read-only. Do not lead with a mod hunt.

Report the max-heap-vs-panel-limit gap as the finding, and keep the code/leak
work explicitly downstream of it. Applying the flag change and restarting are
separate owner-authorized effects.

## Crash-corpus identity across a RAM upgrade or node move

Two crash reports from the **same server name** can describe **two different
machines** — or the same machine before and after a resource change. A RAM
upgrade, node migration, or JVM/Java swap between reports makes the pair look
like either "different servers" or "one trend" depending on which field you read
first. Neither reading is safe without pinning hardware identity.

- **Pin identity from the report body, not the filename or the server name.**
  Compare `CPUs`, `Processor Name`, `Operating System` kernel build, `Java
  Version`, `Memory` (both used and max), `JVM Flags`, `Player Count`, and the
  OS-level `Operating System` line. A pair differing in all of those is two
  runtimes; a pair sharing hardware but differing in max-heap is one server that
  was resized.
- **A RAM upgrade shows up as a different `up to NNNN MiB` ceiling and a
different flag set** (e.g. `-Xmx18381M` + 20 explicit G1 flags → no `-Xmx` at all,
  max 8400 MiB). Treat the later report as the current reality and the earlier one
  as pre-upgrade provenance — never average them into one trend, and never report
  the earlier flags as the live configuration.
- **Cross-check against the live panel before concluding.** The authoritative
  answers are `limits.memory` (what is sold) and `attributes.invocation` (what is
  actually launched). A live panel showing 32000 MB with an invocation carrying no
  `-Xmx` resolves the contradiction immediately.
- **Report the contradiction explicitly** when the artifacts disagree — "report A
  ran 18 GB with a full G1 flag set; report B runs 8.4 GB with a bare G1 flag set
  and no `-Xmx`" — rather than silently picking one.

## Live panel memory-retention investigations

For a request to determine whether a Minecraft memory leak is still present in a recent Pterodactyl run, perform read-only runtime triage before proposing any restart, config change, artifact swap, or production test. Resolve the exact server from the live server inventory by human name plus UUID; do not rely on a compact identifier without checking its mapping. Collect a fresh state/resource snapshot, utilization, `/logs` inventory, `/config/spark` inventory, current `latest.log`, and installed-mod/runtime identity. A panel `running` state proves process presence only.

Classify each artifact before interpreting it. Pin every capture separately by exact HPROF/profile path, boot marker, loaded JAR hash, effective config, heap/RSS state, and workload window; same-day or same-server captures are not one trend until those identities match.

- A spark **live profiler/sampler** is CPU/thread activity. It can show chunk, structure, entity, or worldgen work, but it does not prove object retention.
- A spark **heap dump** or **heap summary** is the artifact that can support retained-size, dominator, class-count, or reachability claims.
- A high panel RSS value is an operational symptom, not by itself a Java-heap leak proof. If the utilization endpoint reports a zero or missing denominator, calculate against the configured panel limit explicitly and label the calculation. Take at least two fresh snapshots across a bounded interval; a material unprompted drop is evidence of reclaimable transient pressure, queued work, or GC/allocator behavior—not proof that a leak is absent. If the live `/mods` inventory shows `.bak`/disabled JARs or disagrees with the log, do not classify the JVM as baseline or candidate from inventory alone: establish load state from the boot marker, exact Forge mod-discovery/runtime mod list, and chronology because a running JVM can retain a JAR after its file is renamed. Short-window drift remains insufficient for a controlled leak claim.

When `spark/activity.json` exposes the newest profile, record its exact UTC time and code, then inspect the profile type. If the public spark viewer only returns a JavaScript shell such as `Downloading...`, retrieve the raw payload through the viewer's configured bytebin endpoint and decode the exact profile format with the spark-viewer protobuf definitions or an equivalent pinned decoder. Summarize the profile metadata, time window, tick count, loaded mod versions, and relevant thread-tree aggregates; never infer the profile contents from the viewer shell page. `line_contains` filters in the Pterodactyl file reader are substring filters, not regex alternation, so query important signatures separately or parse a bounded local read-back.

Keep candidate families separate. For an Isle of Berk-style investigation, `StructureManager`/`StructureFeatureManager` and chunk/worldgen activity are distinct from `DragonFollowPlayerFlying`/`tailingDragons`; a low dragon-follow CPU sample count means only that it was not a sampled hotspot, not that its historical retention candidate was disproven. Treat source/JFR candidates such as per-goal UUID maps or block-position scans separately from heap-retained owners because allocation weight is not retention proof. Classify `ChunkMap`/`LevelChunk`/`ChunkHolder` dominance as chunk-population or unload-lifecycle evidence until repeated retention after source/ticket removal is proven; it is not proof of a chunk-generation leak. If a `DimensionDataStorage` dominator path names a third-party `SavedData` owner, report that owner-specific persistence candidate separately from IOB and Lootr and do not propose TTL/eviction without lifecycle semantics. Confirm the exact loaded companion version and whether the candidate under investigation is actually deployed. Do not infer runtime load state from `/mods` presence, file size, or `modified_at`: establish chronology with a fresh boot marker such as `ModLauncher running` plus exact Forge mod-discovery and entrypoint lines. A JAR mtime can be later than the boot that loaded it. If panel metadata and logs conflict, state the conflict and prefer exact runtime logs over file timestamps. A loaded mod entrypoint proves discovery/load only; without mixin-application or equivalent mechanism evidence, do not claim the patch path itself is active. A newer local JAR, source tree, or accepted static candidate is not live remediation evidence.

Classify the result as **unresolved/plausible** when current RSS is near the configured ceiling and the relevant structure/chunk path is active but no current heap-retention artifact exists. To call it confirmed, obtain a fresh heap dump at the high-water state and compare it with a matched baseline: retained/dominator paths, class counts and sizes, GC behavior, exact mod/config stack, workload window, and candidate presence must all be pinned. No OOM or watchdog line does not disprove a leak. Do not restart or mutate the server during this read-only diagnosis. See `references/live-panel-memory-retention-investigation.md` for the evidence matrix, raw spark decoding route, and the worked Isle of Berk boundary. For a missing console effector, profile-surface mismatch, scoped panel fallback, or live HPROF retrieval/analysis, use `references/pterodactyl-console-effector-recovery-and-hprof-analysis.md`.

### Console-effector mismatch and live HPROF recovery

If the active Hermes session lacks a console-command tool but the Pterodactyl capability report or another profile says the effector exists, treat this as a session/profile surface mismatch—not proof that the server or MCP implementation is broken. Before asking the owner to run a command manually, inspect the configured profile route and any existing scoped helper. Use a fallback only when it is already configured, restricts the exact server identity, preserves the same owner authority, and does not widen the active profile’s general tool permissions. Run a fresh identity/state gate immediately before an owner-authorized command; for a heap dump, the only intended effect is the exact `/spark heapdump` command, not restart, power, config, upload, or deletion.

A panel HTTP `204`/accepted response proves transport acceptance only. Verify the actual effect independently through Spark activity and `/config/spark` file inventory, then read back server state. Preserve the remote dump. Retrieve it through host-key-verified SFTP when that route is configured, or use another signed route only when explicitly selected; never guess a host/path or delete the remote copy. Verify local byte count, HPROF header, and SHA-256 before parsing. Use a heap analyzer with sufficient JVM memory for the dump, and record whether the report completed or only produced a partial index. Root-cause claims require the analyzer’s retained/dominator path and exact live-artifact/config correlation, not only a memory drop after the dump. Lead the owner-facing report with the conclusion, then the minimal evidence and any separately authorized next experiment; omit routine transfer/parser narration.

## Crash-window identity and structure-cache retention attribution

When a memory-growth test is followed by a crash, establish the **incident runtime identity** from the crash report's embedded mod/version list, pre-crash boot evidence, exact loaded-JAR hash, effective config, and workload window before reading a later `/mods` inventory. Treat same-day or same-server HPROFs as separate captures until those pins match; a later inventory may be post-crash rollback or restart state, and a later low-retention capture does not invalidate an earlier dominator path. If the crash-window report proves candidate A but the later live inventory shows baseline B, preserve contradictory captures side by side and label the chronology; never let later state overwrite the tested candidate or synthesize one trend from unmatched runs.

For Minecraft 1.18.2 `StructureManager`, the cached contract is a map from `ResourceLocation` to `Optional<StructureTemplate>`. It stores parsed structure-template NBT and can retain the template object graph (blocks/positions/palettes and related template data); it does not own chunks, `ChunkMap`, `DimensionDataStorage`, Lootr persistence, fluids, entities, or player data. `maximumSize` bounds entry count, not bytes. `softValues()` makes values reclaimable under GC pressure, not immediately. `expireAfterWrite`/`expireAfterAccess` make entries eligible for removal; Guava maintenance is generally lazy, while resource reload clears the repository. An explicit `cleanUp()` is maintenance, not a guaranteed full purge of live entries. Treat an RSS/heap drop after a heap dump, GC, idle period, or crash as a state change rather than proof that the cache caused or fixed growth; causal attribution requires matched post-GC HPROFs or repeated samples with the same workload and exact runtime identity.

When the owner objective is **minimal retained memory across the pack**, treat the StructureManager cache as an optional correctness-independent performance optimization, not a required world-generation feature. Where feasible, establish a true no-cache or immediate-release disposable control first; disabling only the IOB companion is not a no-cache control if vanilla or ModernFix still owns an unbounded repository. Do not size the bound as players × structures: the repository is server-wide and keyed by shared `ResourceLocation`s. If no-cache causes unacceptable parse/I/O/MSPT behavior, test one bound at a time in memory-first order: **16 → 32 → 64**, then a larger value only if telemetry justifies it. Keep expiry/lifetime unchanged while comparing bounds, and test a shorter cold-entry lifetime such as `expireAfterAccess` only in a later separate cell. Record cache size, hits, misses, loads/reparses, removals/evictions, post-GC memory, and matched HPROF dominator paths. Do not add an always-running cleanup thread merely to force expiry; it adds lifecycle/thread complexity and may not address the retaining owner. If a small cache is active but retained StructureManager memory is small, investigate `ChunkMap`, `DimensionDataStorage`, allocation/churn, and cache-owner conflicts instead of claiming the cache explains multi-gigabyte growth.

Use `references/structure-cache-retention-attribution.md` for the cache lifecycle map, chronology checklist, telemetry fields, and bounded A/B matrix.

## Heap-dump secondary-candidate triage

When a heap dump identifies one dominant retention cluster and the owner asks what else can be patched, do not convert every large class into a fix. First produce a class histogram, then classify each significant group as: (1) the primary owner already under test, (2) structural overhead belonging to that same owner, (3) normal loaded-world/runtime state, (4) profiler/tooling overhead, or (5) a separate mod-owned persistent-data candidate. A class-count or shallow-size ranking is prioritization evidence only; it is not a dominator or lifecycle proof.

For a secondary candidate, cross-check three independent facts before proposing code: the exact loaded JAR/version, the owning class's fields and mutation methods from bytecode/source, and the live persisted/runtime artifact if one exists. A large saved-data file that is actively modified can justify a separate retention or save-spike investigation, but it does not prove that the data caused the observed MSPT maximum. Profile the relevant save or event window separately from ordinary tick activity.

Keep same-cluster objects together. For structure-template incidents, `StructureTemplate$StructureBlockInfo`, `BlockPos`, and generic backing arrays may all be consequences of one structure repository/cache and should not become three patches. For chunk, palette, lighting, pathfinder, density-function, or registry objects, compare counts with loaded chunk/section population and active optimizations before calling them leaks.

Persistent UUID-pair or saved-data sets require an especially strict boundary. Never add an arbitrary cap, TTL, LRU, or logout cleanup if eviction can restore loot, advancement, score, ownership, or other gameplay state. Prefer a lifecycle-aware removal path tied to proven permanent record deletion, or an offline backup-derived maintenance tool. Do not hook a method named `clear` until its bytecode shows that it deletes the durable record rather than only clearing an in-memory per-player inventory.

Never edit a third-party JAR in place. Keep a secondary mod candidate in a separate companion/source-fork/overlay lineage, pin the original dependency and candidate independently, and test it separately from the primary performance patch so memory and MSPT attribution remains possible. See `references/heap-dump-secondary-candidate-triage.md` for the reusable checklist and the Lootr/StructureManager worked example.

## Production-grade ModernFix backports and fluid-neighbour recursion

When a profiling/heap-testing window is followed by a Minecraft crash, separate fluid-neighbour recursion, watchdog follow-on, heap pressure, and chunk/structure retention before assigning causality. A repeating `LiquidBlock.shouldSpreadLiquid`/`neighborChanged`/`Level` cycle is not the same defect as recursive `getFluidState()` cache generation; a newer ModernFix feature with a similar class name is not automatically applicable. Classify newer Mixins as `proven`, `candidate-only`, `unrelated`, or `unsupported` only after exact 1.18.2 bytecode/mapping targets, lifecycle/thread invariants, active Mixin participants, and a disposable reproduction/A-B matrix are verified. Do not use cache limits, generic recursion-depth guards, dropped neighbour updates, disabled watchdogs, or blanket fluid suppression as production fixes. Keep StructureManager, ChunkMap, DimensionDataStorage, and proto-chunk retention on a matched separate evidence track, and keep third-party JARs unchanged. Use `references/modernfix-backport-and-fluid-recursion.md` for the evidence sequence, ModernFix feature classification, stable crash-artifact handling, and production-grade backport gates.

## Route

For post-deploy player reports of rotated/split/missing visuals or rejected connections, use `references/post-deploy-client-pack-parity.md` to separate client-pack parity, runtime failure, and persisted world-state mutation before rollback or repair.

For a gameplay report with no crash and no log evidence — "is this mechanic supposed to behave this way?", "why did I end up in someone else's area?" — answer it from the mod jar's bytecode before touching a server. Use `references/portal-rider-bytecode-trace.md` for the string-table and constant-pool extraction workflow, the design-intent boundary, and the rule to falsify the reporter's stated premise first. A report built on an inverted premise (the owner insisting a system is shared when the jar shows it instanced) is usually explained by that premise, not by the symptom, and a global admission gate inside a per-instance subsystem is a recurring defect class worth checking for directly.

## Client-side visual defects (invisible / translucent / see-through blocks)

A render-only block symptom is a client defect class. Establish the affected client's stack before naming any cause, and treat connected-texture libraries as the first family to inspect.

1. **Confirm the pack and client identity first.** Ask which pack and which mod loader/version, or read it from the owner's own client. Do not select the target server because it happens to have the mod installed: the same mod commonly exists on several servers across different loaders and Minecraft versions.
2. **Read the client renderer config before theorising.** Sodium-family renderers (Sodium, Embeddium, Rubidium) gate translucent/transparency correctness behind a *non-default* setting. Read the shipped options file for `use_translucent_face_sorting` (Embeddium/Rubidium) or the equivalent translucent-sorting option and check its value; a `false` value is a direct, sufficient explanation for translucent faces rendering behind, through, or not at all. This is a one-file, owner-checkable cause and belongs ahead of any upstream issue hypothesis.
3. **Then map the CTM library for that exact loader.** Connected-texture rendering is loader-specific and the libraries are not interchangeable:
   - Fabric 1.21.x: Chipped CTM → **Athena** (Fabric Rendering API). Breaks under Sodium when no FRAPI implementation is present, because Fabric's Indigo renderer self-disables once Sodium is installed. On Sodium < 0.6 Indium supplies FRAPI; on Sodium >= 0.6 FRAPI is built in and Indium must NOT be added.
   - Forge 1.18.2: Chipped CTM → **ConnectedTexturesMod (CTM)**. Athena is not part of this lane. Do not carry a Fabric/Sodium/Indium conclusion into a Forge incident.
4. **Confirm the renderer actually loaded.** A pack can ship config files for a renderer it no longer uses, because a config persists after the mod is removed. Presence of `rubidium-options.json` and `embeddium-options.json` in the same pack does not prove both are loaded; Rubidium is the older Forge 1.16-1.18.2 Sodium port and Embeddium its successor. Require the client mod list to confirm which is active.
5. **Prefer the owner-runnable test.** When the fix is a video-settings toggle, state the exact setting and the one-minute check so the owner can confirm the cause themselves; treat the pack-level default as a separate candidate that needs its own approval.

Report the loader-specific branch explicitly, and state which client artifact you could not read. See `references/client-render-config-and-ctm-stacks.md` for the config-key table, per-loader CTM map, and the worked boundary.

## Pterodactyl mod-inventory mechanics (read before interpreting `/mods`)

The `list_installed_mods` result is alphabetically ordered and truncated (a `truncated: true` result returns only the leading slice, not a sample). Never infer absence from a truncated listing, and never conclude "mod X is not installed" from it.

- Use `find_installed_mod` with a `search` term for any presence/absence claim: it reports an un-truncated `match_count` and is authoritative. Return `match_count: 0` is real negative evidence; a missing entry in a truncated list is not.
- **Search on filename text, not the mod name.** The search matches the raw filename, where separators are stripped: a mod released as `Indium-1.21-1.0.34.jar` uploads and matches as `indium-1.21-1.0.34.jar` or `Indium-...` depending on the source, so search a short stem (`odium`, `ium`) rather than assuming a hyphenated or spaced form. A zero result for `sodium` plus a hit for `odium` means the first query was malformed, not that the mod is absent.
- The directory-listing tools ignore their path argument and echo the server root; use the file-manifest tool with an explicit `directory` for a real per-directory listing.
- `read_server_file` `line_contains` is a case-sensitive substring filter, not a regex, and returns zero matches silently against a single-line JSON file (a minified `manifest.json` is one line). For a single-line file, read a bounded head and parse it locally instead of filtering it.
- A server-side `manifest.json` is typically a *file* list, not a mod list. Do not treat it as the pack's mod inventory.

For disposable runtime gates, inspect the harness before trusting its result. A copied fixture can retain a predecessor’s absolute root, `Done`/status sentinel, PID/FIFO, or log files and return an immediate false pass while launching a different directory. Create a fresh disjoint root, rewrite every hard-coded runtime path, clear stale logs and sentinel state while preserving the world/config inputs, stage the exact artifact, and verify the gate’s working directory, root, artifact hash, log timestamps, and exact boot markers before counting the result. A zero-second completion is suspicious evidence requiring reconciliation, not automatic success.

Load the existing targeted reference for ownership/compatibility triage, portal rider bytecode, server-side candidate fixes, archive verification, or the Venix agent contract. Pair with `vonix-multiloader-runtime-evidence-gate` for acceptance and `pterodactyl-game-server-ops` for server operations. For a proposed third Isle of Berk async/performance companion, use `references/isle-of-berk-companion-threading-review.md` for the workload classification, exact Mixin collision matrix, honest naming boundary, and profile-before-async gates. For a narrow deadlock/watchdog companion audit, use `references/companion-deadlock-hardening.md` for exact thread-identity guards, sibling-path classification, stale-watchdog attribution, and the acceptance boundary.

## Deployed-guard identity vs. version-pinned source guard

When a crash stack names a mod AND a source-controlled guard for that exact mechanism already exists in the local tree, do not answer a "do we have a fix for this?" question from source presence. Resolve three separate identities read-only before characterizing the fix, because this repo shape routinely produces a guard that is authored, committed, documented — and neither shipped nor version-valid.

1. **Deployed artifact identity.** Read the live `/mods` inventory and pin the exact deployed companion JAR and version (`isleofberk-deadlockfix-1.0.1.jar`, 4287 bytes). A companion at an older minor may predate the guard entirely: the local tree can hold `1.1.2` source with a full `AltFollowGoal` mixin while the fleet runs `1.0.1` that contains only the earlier `isWaterBelow()` worldgen guard. Never describe an unshipped local guard as a fleet fix.
2. **Upstream target-version identity.** Pin the exact live upstream dependency version (`iobvariantloader-2.7.0-all.jar`, sha256 `429ddcce…`) and compare it to the version the guard was validated against. An optional-target adapter is a *version-pinned contract*, not a general guard: a mixin that shadows `tamable`/`navigation` fields and injects `m_8036_/m_8037_` was bytecode-validated against one tagged upstream release (2.6.4). The same class and methods can exist in the live version (2.7.0) while nothing has proven the shadow fields or descriptors still resolve. Same-shape source is a *compatibility hypothesis*, not validation.
3. **Release-gate identity.** Read the companion's own CHANGELOG/`gradle.properties` for the recorded validation boundary and build flags. A build flag such as `includeVariantLoader=false` means the optional adapter is compiled into a *separate soft-required artifact* that the regular release deliberately excludes — so a reader who inspects only the regular jar concludes the fix does not exist. State both artifacts.

Classify the answer explicitly as one of: `GUARD_DEPLOYED_AND_VERSION_VALID`, `GUARD_AUTHORED_NOT_DEPLOYED`, `GUARD_AUTHORED_NOT_VALIDATED_FOR_LIVE_VERSION`, or `NO_GUARD_EXISTS`. For the middle two, the honest answer to "is there a fix?" is "a fix exists in source but is neither shipped nor proven for the live version," followed by the four-step promotion path: build with the optional artifact enabled, bytecode-validate the shadow fields and injector descriptors against the *live* jar, packaged-boot-prove on a staged copy of the exact pack, then seek separate owner authority for the live swap. Report the exact target jar hash the validation must be pinned against.

Do not let the existence of a written, committed, changelog-documented guard shortcut steps 1–2. The changelog warning "do not ship the N-only adapter as a version-M fix" is the trap, not the clearance. Use `references/version-pinned-companion-guard-identity.md` for the three-identity checklist, the deployed-vs-authored classification, and the promotion path.

## Narrow deadlock-companion hardening and watchdog attribution

When a source-controlled companion exists to prevent a server hang, treat the work as a correctness/safety repair, not as general optimization. Pin the exact loaded base artifact, source commit, Minecraft/loader/Java cell, existing guards, and every Mixin target before editing. Enumerate all callers of the confirmed unsafe helper and inspect structurally similar helpers; add a sibling guard only when it protects the same proven unsafe operation and preserves ordinary AI, rideable, spawn, and player-triggered behavior.

At a world/chunk/entity access boundary, prefer an exact server-thread identity comparison—`Thread.currentThread() == <captured Minecraft server thread>`—over thread-name prefixes such as `startsWith("Worker-Main")`. Worker names can vary across versions and suffixes, while name matching can false-positive or miss renamed executors. Exercise main-thread, named worker, unrelated worker, and null/uninitialized-server paths. Keep the guard constant-time and allocation-free; do not introduce global listeners, synchronization, scans, background work, or broad async world access.

If a sibling path is hardened preventatively without an independently reproduced incident, report it as `preventative sibling hardening`, not as a second confirmed deadlock. A watchdog report with no usable server-thread stack, especially alongside `DestroyJavaVM` and an immediately preceding main-thread exception, may be a stale follow-on after the owner thread exited. Verify the watchdog lifecycle from exact local bytecode/source and correlate report timestamps; preserve the missing-stack attribution gap and do not manufacture a second fix target from the timeout symptom.

Acceptance requires fresh deterministic gates: clean build, exact JAR/class/resource inspection, packaged dedicated-server runtime for every relevant variant, safe optional-target behavior, guard behavior across thread cases, regression checks for unchanged normal behavior, and one independent read-only review of the pinned candidate. Separate candidate acceptance from publication, upload, deployment, restart, or live installation. If concurrent reproduction or matched MSPT/GC profiling was not run, state that explicitly as unverified rather than implying the candidate is performance-proven.

For NeoForge disposable candidate runs, use `references/disposable-neoforge-candidate-runtime.md`. It captures candidate-copy boundaries, production-JAR discovery proof, manifest/config/linkage gates, and launch-argument pitfalls.

For Minecraft/NeoForge 26.1.x candidate ports, use `references/neoforge-26.1-26.1.2.93-porting.md`. It records the verified ModDevGradle/Java toolchain, fresh-target architecture, minimal-first build gate, jar inspection requirements, and known API-adapter families. For server-only compatibility patches preserving unmodified clients, use `references/neoforge-server-only-patching-26.1.2.93.md` for the mechanism-selection, Mixin-resource, dedicated-server, jar, and e4mc handshake gates. For reusable mod-update provenance, archive metadata, Mixin-package, access-transformer, and removal-vs-patch checks, use `references/mod-update-candidate-audits.md`.

## Persistent-data migration and command-name regressions

When a mod upgrade is reported to have lost persistent player data and a related command is missing or renamed, separate startup, JAR discovery, lifecycle execution, migration counts, command literals/aliases, permission gates, feature gates, and real player-path behavior. Inspect the exact deployed JAR and the historical producer schema, not only a README or local source tree. Verify the world-root mapping from live configuration, inspect one-time migration markers and partial-failure behavior, and treat text-only inability to read SQLite as a hard evidence gap—never infer row counts from file size or reset the marker during diagnosis. Keep semantic behavior (for example, independent normal-back and death-return stores) separate from command spelling compatibility (for example, an expected `/deathback` alias missing while `/backdeath` exists). Use `references/persistent-data-migration-and-command-regression.md` for the reusable sequence, evidence boundary, and remediation gates.

## Mixin package-boundary failures

When startup reports `IllegalClassLoadError` saying a class in a defined Mixin package cannot be referenced directly, classify it first as a package-boundary defect rather than a generic loader or Java failure. Pin the exact loaded JAR and inspect the Mixin JSON `package` value, the failing class path, its bytecode interfaces/superclasses, and every source reference. Normal runtime interfaces, helpers, marker types, and APIs must live outside the declared Mixin package; keep that package limited to actual Mixin classes listed or intentionally discovered by the configuration. Move the normal type to a non-Mixin package, update imports and casts, remove stale source/resources, and add a structural test that rejects the old package path in both source and the packaged JAR.

If only one modpack reproduces the failure, classify the pack or loader/mod composition as the trigger that exposed a latent packaging defect—not as proof that the other packs make the artifact safe. Rebuild every affected loader/version cell, inspect the final archive, and run a disposable packaged startup with the failing loader/mod stack when available. A clean compile or a launch in another pack is not acceptance for a Mixin class-loading repair.

## Static modpack compatibility audits and matched baselines

When the owner asks whether a threaded-chunk/worldgen candidate supports a large modpack, reduce the runtime matrix before launching anything, but never promise universal support from archive inspection alone.

1. Freeze the exact pack root, Minecraft/loader/Java lane, candidate source commit, candidate JAR path/size/SHA-256, effective configs, and whether the exact historical artifact is still available. If a historical JAR is missing, do not substitute a rebuilt successor silently; label every result with the exact artifact that was actually inspected or launched.
2. Inventory every pack JAR as a ZIP. Parse `META-INF/mods.toml`, Mixin JSONs, access transformers, service/coremod metadata, and declared resources. Resolve Mixin classes to their actual `@Mixin` targets with bytecode (`javap` or a pinned parser); filenames, mod IDs, and source trees are only locators.
3. Build an exact target-overlap matrix against the candidate. Prioritize shared `ChunkMap`, `ServerChunkCache`, `ServerLevel`, `WorldGenRegion`, `ChunkAccess`/`LevelChunk`, storage, lighting, generator, structure, random, and scheduler targets. Treat overlap as a review target, not proof of conflict; inspect transformed-class ordering and activation/skipping evidence before naming causality.
4. Separate the upstream project from a loader-specific derivative before reporting support. For example, an upstream Fabric C2ME reference and a Forge derivative/port are different artifacts and compatibility contracts; do not transfer upstream support claims to the derivative.
5. Build under the declared Java major explicitly, verify `java -version`, run clean deterministic tests/builds, inspect the final production JAR, and record non-fatal mapping or packaging warnings as evidence rather than silently ignoring them.
6. Launch one fresh packaged full-pack cell in a disjoint disposable root: use a fresh world, bounded unused local ports, cleared logs/sentinels, exact staged JAR hashes, and a read-back of the effective config. Capture mod discovery, Mixin applied/skipped markers, readiness, clean stop, all-dimension save markers, a real process exit, and fatal/linkage/config/resource errors separately; then reopen or reload the saved world when the candidate touches structures, entities, registries, or persistence. `Done` is boot evidence only.
7. If the candidate run emits a suspicious signature, run one matched baseline with the same pack/world/loader/Java lane and the candidate absent. Compare signature counts and exact stacks, not only exit status, and include clean save plus reopen/readback in both cells when persistence is involved. A candidate-only signature is a reproduced compatibility candidate; a signature present in both cells is a pack/runtime issue not yet attributable to the candidate.
8. Treat a recovered worker exception, async warmup NPE, Mixin overwrite conflict, malformed data resource, or missing registry reference as a blocker or candidate finding even when the server reaches `Done`. For asynchronous lifecycle features, inspect initialization order and companion-owned caches before proposing a guard or deferral.
9. Keep crash families separate: core threading/worldgen, storage, renderer/client parity, entity/AI lifecycle, pack-data integrity, and external update-check/network noise require distinct owners and gates. Do not use the full-pack boot to accept an unrelated dragon AI repair, and do not use an entity fix to claim chunk-thread safety.
10. Only after static overlap and the matched baseline are clean should the matrix expand to targeted user-path probes such as chunk generation, structure placement, teleport, save/reopen, client login, and the historically affected entity lifecycle. Do not run one runtime test per mod when a shared target-family cell covers the risk.

Use `references/automated-runtime-matrix-diagnosis.md` for the minimal cell structure and `references/cross-mod-resource-ownership-review.md` for exact Mixin ownership, ordering, and transformed-class evidence. Keep acceptance, deployment, publication, restart, and live-world authority separate.

## Asynchronous chunk-save and shutdown stalls

When a candidate server reaches `Stopping the server` and `Saving worlds` but never reaches vanilla `Saving chunks`, while a matched baseline shuts down normally, inspect candidate save/unload hooks before blaming world data or the launcher. Search the exact loaded-source path for server-thread `CompletableFuture.join()`, `get()`, or unbounded managed waits inside chunk-save methods. An asynchronous storage write must not be synchronously joined from the server thread: retain the chunk's dirty/generation state until the completion callback reports durable success, track the future, and wait only at explicit unload/flush barriers that are designed to drain storage work. Verify the repair with a fresh packaged boot, `Done`, all-dimension save markers, clean process exit, and a reopen/readback check; unit tests for the storage worker alone do not prove server-thread shutdown safety.

### The inverse defect: deferred durability with no barrier at all

The mirror case of the join-on-server-thread stall is a save path that *removes*
the durability guarantee and never re-establishes it. A mixin that hides
synchronous disk writes behind a flag, coalesces writes, or returns from the save
before the bytes are durable converts vanilla's "save returned → data is on disk"
contract into a best-effort queue. The visible signature is a clean-looking
shutdown that still loses recent writes; the mechanism is that a stop, crash, or
restart between the enqueue and the drain silently discards them.

- **Treat altering the durability of an existing save path as at least R3, and
  R4 when it touches world or player persistence.** A server that has never
  tested a restore has an unproven backup, regardless of how many archives exist.
- **The safe enablement of any such feature is: keep the durability-affecting
  mixin off.** Throughput-only optimizations in the same mod are independent and
  may stay. State the exact mixin/class that must remain disabled so a future
  session does not re-enable the whole mod.
- **Never re-enable a deferred-durability chunk mod on a live world without a
  verified restore and a controlled stop test first.** When a player-facing
  incident and a mod install share a window, the mod does not get to stay enabled
  merely because its diagnostics were silent — that silence is expected of a
  deferred-write defect.
- **The durable repair is to remove the unsafe option, not to document it.** When
  the owner's requirement is that a failure cannot recur "even through a user
  config setting," do not ship a config key defaulting to safe — a default is a
  recommendation, and a system property or config file can still override it.
  Delete the override path entirely: ignore the constructor/parameter value and
  assign the safe constant unconditionally. An opt-out that exists can be taken;
  a durability guarantee with an escape hatch is not a guarantee.
- **Prove the removal in the built bytecode, not the source.** Inspect the shipped
  class with `javap -p -c` and require the assignment to compile to an
  unconditional constant store with **no** `getProperty`, `getenv`, or
  `parseBoolean` call present in the method. A source grep proves intent; the
  disassembly proves the shipped artifact cannot branch. Quote the instruction
  list in the report.
- **Add structural tests that fail the build if the opt-out returns**, driven off
  the *source text* of the mixin and the mixin-registration config: assert the
  absence of every re-introduction route (system property, environment, config
  class, string-to-boolean parse) and assert the correction mixin is still
  registered. A future contributor re-adding the convenience flag then breaks CI
  instead of a world.

### Strengthening a save barrier: drain, do not sample

When repairing a save/shutdown barrier, the defect is usually a **single-sample
idle check** rather than a missing wait: `while (!tracker.isIdle())` or an
`isIdle()` predicate observed once can read the momentary gap between a completing
store and the follow-on store that its own completion callback schedules. It then
reports the world saved with writes still outstanding — the exact path that lets
a process exit before the queue drains.

1. **Require the count to reach zero AND remain zero across a quiet window.**
   A few consecutive zero-reads spaced by a short interval, with any new arrival
   resetting the confirmation. This is what closes the completion-scheduled
   follow-on gap; a bare zero-read cannot.
2. **Fail closed on timeout.** Return a boolean and log an error when the barrier
   cannot confirm, so a caller can never mistake "gave up" for "durable." A
   bounded drain that reports success with work outstanding is the defect shape,
   not a safety feature.
3. **Drain the storage layer, then re-confirm.** Order must be: join the mod's
   own in-flight work → flush the underlying storage (which holds its own buffer
   the mod's tracker cannot see) → join again, so a store scheduled *during* that
   flush cannot slip past the barrier.
4. **Keep the performance contract.** The added waiting belongs only at existing
   unload/flush barriers; do not synchronously join the async write from the tick
   path or restore blocking saves. State explicitly in the changelog that no
   throughput or tick-path behaviour changed, and why the only added cost is at
   shutdown.
5. **Regression-test the exact gap.** A test that chains store→completion→next
   store reproduces what a single sample misses; add a companion test that the
   barrier must report *failure* when it cannot drain, and that an already-idle
   barrier returns promptly rather than burning the timeout.

## Artifact-update candidate audits

When auditing a mod update or compatibility patch, pin the exact upstream version ID, loader/game-version metadata, filename, size, and cryptographic hash; inspect the downloaded JAR rather than trusting its filename or manifest claims. Compare every declared resource path, especially NeoForge access-transformer paths, with actual archive entries and record mismatches as blockers. For Mixin repairs, treat the crash report as authoritative, keep the mixin package isolated, and place the `@Mod` entry point outside the namespace owned by the mixin config. Build in a disjoint candidate root, inspect resulting JAR classes/resources, and run both an in-development disposable gate and a packaged-artifact gate when supported. A server reaching `Done` proves only server readiness; keep unchanged-client login/relogin, command/permission-path, and independent verification as separate gates.

## Forge launch-classpath completeness

When a Forge server fails before `Forge mod loading` or before the first Minecraft server log, validate the launch classpath as a file-tree contract before changing mods, configs, Java flags, or world data. A present `unix_args.txt`, `server-...-unpacked.jar`, or Forge universal JAR does not prove that the generated runtime is complete; missing SRG/server artifacts can surface only as a later `Class.forName`/`CommonServerLaunchHandler` failure. Compare the target `libraries/` tree against a known-good runtime pinned to the same Minecraft, Forge, mappings, and Java lane using relative paths, sizes, and SHA-256 hashes. Treat missing, extra, or content-different entries as separate findings.

Restore only missing exact files from the pinned matching runtime after preserving a rollback copy or proving the target path is absent; never substitute a similarly named version, rerun an unrelated installer, or delete the existing library tree. Read back every restored path and require the complete library manifest to match before testing. Reproduce in a fresh disjoint root with the exact production mod/config set, then require Forge mod-loading evidence, a real `Done (...)` marker, clean stop, and no launch-classpath exception. Keep later mod warnings or resource errors separate from the classpath repair. Use `references/forge-library-tree-repair.md` for the manifest, exact-file restore, and disposable full-pack verification recipe.

## Inhabited-time trim and filtered-NBT diagnosis

When an inhabited-time trim reports zero deletions unexpectedly, treat zero as an observed filter/reader result—not proof that no chunks match. Inspect the exact loaded JAR/source path and read the actual Anvil region headers plus chunk NBT from the target world in a bounded read-only probe. For Minecraft 1.18.2, `xPos`, `zPos`, and `InhabitedTime` are normally inside the root `Level` compound; a filtered reader that scans only root fields marks valid chunks unreadable and can safely delete none. Verify selector direction (`inside`/`outside`) and threshold units separately: 3 minutes is 3,600 ticks, while strictly below 3 minutes requires 3,599 when the comparison is inclusive.

Inspect optional POI/entity sidecars separately from the required terrain region. A missing or zero-byte optional sidecar can represent an empty sidecar and should be skipped without rewriting it or aborting an otherwise valid terrain trim; keep non-empty malformed or undersized sidecars fail-closed before terrain mutation. Add regression fixtures for the real nested `Level` layout, zero-byte optional sidecars, and non-empty malformed sidecars. Rerun focused and full tests, rebuild the exact loader artifact, and verify its hash before replacing a deployed JAR. Keep JAR replacement, server restart/activation, and destructive world trimming as separate owner-authorized effects; a replaced artifact is not runtime activation or proof of a successful trim. Use `references/large-archive-verification-and-mcaselector-trim.md` for the bounded region/NBT evidence and rollback recipe.

## Disposable candidate runtime gates

When repairing a rejected mod stack, do not rerun the original tree in place. Copy the exact source/build inputs to a disjoint candidate root, apply only candidate-local changes, rebuild, and record hashes for every mod and dependency before launch. A Gradle `runServer` that uses `InDevFolderLocator` proves source/class-directory loading, not packaged-JAR discovery; stage rebuilt production JARs into the disposable server `mods/` directory and verify log entries such as `jar(mods/<exact-name>)` plus the runtime mod list.

For NeoForge metadata, treat an unrecognized `FMLModType` as a hard discovery failure: inspect `META-INF/MANIFEST.MF` and remove stale or invalid metadata in the candidate build configuration before rebuilding. For generated/autosaved configs, validate the loaded config object or a durable post-load file check rather than assuming an immediate existence check is race-free. For linkage failures, inspect both the production JAR entry list and runtime classloader evidence for the missing class; source presence is insufficient.

Use a fresh world and bounded local port. Run with the launcher's default headless behavior unless the wrapper documents supported argument pass-through; an incorrectly forwarded `--args='--nogui'` may be interpreted as a class name and abort before runtime evidence. Capture boot readiness, exact mod discovery, initialization, command registration, permission integration, fatal/linkage/config scans, user-path probes, and clean shutdown as separate gates. If any required gate is not exercised, report `blocked` rather than inferring completion from partial boot logs.

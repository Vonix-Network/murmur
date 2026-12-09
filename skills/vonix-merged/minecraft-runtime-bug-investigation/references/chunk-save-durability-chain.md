# Chunk-save durability chain (async per-chunk I/O)

Use when a threaded/async chunk-storage mod loses container or block-entity data across a restart, or when auditing a save-path repair. The chain below is the set of links that must each hold; a green unit suite proves none of them by itself.

## 1. A completed store future is not an fsync

Writing region bytes through `FileChannel.write` and then completing the store future leaves dirty pages in the OS. A join over store futures is a *scheduling* barrier, not a durability barrier. Durability comes only from the region flush, reached through the platform's flush path (`ChunkStorage.flushWorker` is `IOWorker.synchronize(true).join()`, whose `true` branch runs `RegionFileStorage.flush` → `RegionFile.flush` → `FileChannel.force(true)`).

- When replacing an unbounded `join` with a bounded, typed wait, keep the *same storage action*: still call `synchronize(true)`. Never `synchronize(false)` and never drop the flush — a bounded wait on the wrong branch passes an ordering test while doing nothing durable. Assert the `iconst_1` in the compiled call site, not just that `synchronize` appears.
- Treat a successful `flushWorker` return as "durable" only when a flush/fence ran after the last queued store. If a retry can queue a store *after* the storage flush, a post-retry fence is mandatory; dropping it silently restores the unforced-write window.

## 2. Translate storage failures into one project-specific exception type

- A catch clause keyed on a generic type matched by **message substring** will swallow another mod's unrelated exception that happens to carry the same words. Raise exactly one dedicated exception type from your own barrier code and catch only that type; everything else must propagate unchanged.
- Preserve the cause when translating (failed future → `ExecutionException` → your type). A bare re-wrap loses the diagnosis.
- Do not broaden to `catch (Throwable)` to make a path "continue": it converts unrelated `IllegalStateException`/`NullPointerException`/`Error` into an apparently-handled save failure. A synchronous throw that the original code never reached is not the failure you confirmed.

## 3. Continuation must preserve the platform's other saves

An exception thrown from the chunk-save call exits the level's save before entity saves and before later dimensions run. Redirect the chunk-save invocation at the narrowest point so that **only** the typed barrier failure is caught and logged there: entities and remaining dimensions still save, the pass still returns a failure result (not the vanilla "a level ran" true), and the success log lines are withheld rather than printed for a failed pass.
- The per-dimension success line and the aggregate line are usually emitted from different loops; patch both, and keep a failure in dimension A from labelling a healthy dimension B.
- A pass that reports success while a chunk is still dirty is worse than a throw: verify the returned flag and the log, not just that the process stayed up.

## 4. Failure registries must be owner-scoped

A **static/global** retry set shared by every dimension is a cross-dimension corruption path: the first tick to drain the set can submit dimension A's chunk through dimension B's `ChunkMap`/worker and write it into B's region files. Scope the failed-save set to the owning chunk map, key it by identity (two positions that compare equal must stay distinct), and make each barrier see only its own owner's pending work. Add a test that the owner of the drain cannot observe a foreign failure.

## 5. Generation/ABA discipline for dirty flags

- Capture the chunk's mutation generation at save admission and clear `unsaved` only when the completing store's captured generation is **still current**. A stale completion that clears a newer mutation's flag is the classic silent-data-loss interleave.
- Never reset the counter to zero on success: a reused number lets a later stale completion match a fresh mutation. Monotonic counters, and the only reset path is explicit removal of a dead key.
- Coalesce duplicate admissions for the same generation. Vanilla `saveAllChunks(true)` calls `save` until it returns false, so a `save` that keeps returning true while the store is in flight enqueues duplicates until the future cap rejects a later chunk and strands it dirty with no store queued.
- Grep for **direct field writes** to the dirty flag that bypass the setter (structure-start/reference edits often do this). Each one is a mutation that never advances the generation.

## 8. Read the saved bytes before arguing about causes

Source reading settles which defects exist. It does not settle which one emptied a world, and it cannot separate "two real defects" from "two mods interfering". The saved region files do, and they are cheap to parse: run `scripts/mca_be_scan.py <world>/region [<world>/DIM-1/region ...]` against an extracted snapshot (`region/`, `DIM-1/region`, `DIM1/region`, `level.dat`; skip `entities/` and `poi/`, which carry no container NBT).

Three format facts that produce plausible garbage instead of an error:

- 1.18+ chunk NBT is flattened: `sections` / `block_states{palette,data}` plus `block_entities` — not `Sections`/`BlockStates`. Read both spellings or every block resolves to `null`.
- `block_states.data` is a tag-12 **LongArray**. A parser that skips unknown array tags returns `[]`, so every block reads `null` and every container is falsely orphaned. Materialise int/long arrays as values.
- Packed values are stored in **signed** longs; mask to 64 bits before shifting. Palette size 1 carries no `data` — return the single entry.

Validate before trusting any finding: on clean chunks the orphan count must be 0. A non-zero orphan count from an unvalidated parser is parser noise, not evidence.

Interpretation:

- **Duplicate item fingerprint across positions** (same item-id+count multiset in two or more containers) = shared-inventory / cross-wiring signature. Report group count, group sizes, and positions.
- **Orphaned container block entity** (BE present, block at that position absent or not the matching block) = a rollback or edit removed the block without its block entity.
- **Empty vs populated ratio** separates "container reverted to an older copy" (empty but structurally present) from "block entities lost" (positions missing).
- Scan a **pre-incident** snapshot with the same script and diff the totals. One snapshot proves current state; the delta between two proves what was lost, restored, or still wrong.
- Report state, not causality. A container-level read proves what is in the world now and does not name the mod that emptied it.

## 9. Incident-conclusion discipline (multi-session world-loss work)

These incidents span days, several context windows, and several wrong verdicts. The failure mode is drift, not missing evidence.

- Keep one canonical incident record per incident. Never restate a verdict that a later turn superseded, and when the owner recalls an earlier conclusion, quote what is actually established and mark the rest open. Do not reconstruct a tidier story than the record supports.
- Label three different claims every time: **the defect exists in source** (readable), **the defect can produce this symptom** (mechanism), and **this defect caused this incident** (damaged artifact or reproduction). Hardening a defect never upgrades the third claim.
- When the damaged artifact is destroyed, close the forensic gate `INCONCLUSIVE` and state what evidence would have settled it. "We fixed real bugs" is not "we know what happened".
- A preserved copy that lives only as an unlabeled directory on a game panel is not preservation — panel migrations delete such directories. Copy it off the panel before anything else, record path plus hash, and treat loss of that copy as a finding to report immediately.
- Verify an archive's member list before asserting it holds the evidence. `gzip` is sequential, so a name check is a full decompression pass on multi-GB archives: run it detached with a completion notification, and expect a whole-server archive to contain only what its author chose to include. A world snapshot is not a server snapshot.
- Restoring player data and proving the mechanism are different jobs. A pre-incident backup answers recovery; only the damaged state answers causality. Say which one a given archive is.

## 6. Regression instrument for ordering/failure classes

A unit fixture cannot construct a mixin call order or a real region failure, so split the evidence:

- **Compiled-bytecode contract:** disassemble the production class (`javap -c -p`) and assert the exact call order plus the *absence* of the predecessor's call. This fails on the predecessor bytes for the right reason and cannot be satisfied by a helper-tier change.
- **Helper contract:** separately assert failure → typed exception, timeout, interrupt, and null/expired-deadline translation.
- **Packaged runtime:** a healthy save/restart probe proves the happy path only. State plainly that the failure path was not injected, and keep forced-failure and player-GUI paths as explicitly UNRUN gates rather than implying them from a healthy boot.

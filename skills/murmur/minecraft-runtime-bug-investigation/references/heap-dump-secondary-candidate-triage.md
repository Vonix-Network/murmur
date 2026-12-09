# Heap-dump secondary-candidate triage

Use this reference after a Minecraft HPROF/class-histogram review finds a dominant retention candidate and the owner asks whether another patch belongs in the next performance update.

## Evidence sequence

1. Pin the HPROF path, byte count, streamed hash, panel-reported hash if available, capture time, server ID, Minecraft/loader/Java lane, and exact loaded mod inventory.
2. Record the class histogram by both shallow payload and instance count. Keep the top classes together with their owning package.
3. Separate class-level evidence from retained/dominator evidence. A shallow class total does not prove that the class is retained by the suspected cache or that it is independently patchable.
4. For each possible secondary, inspect the exact JAR with `jar`/`javap` or pinned source. Identify fields, mutation methods, persistence behavior, and lifecycle/removal methods.
5. Cross-check live state: persisted file size and modification time, current config, active profiler window, and relevant log signatures.
6. Classify the result as `PRIMARY`, `SAME_CLUSTER`, `NORMAL_RUNTIME_STATE`, `TOOLING_OVERHEAD`, `SECONDARY_CANDIDATE`, or `NOT_ACTIONABLE`.

## Worked structure-cache pattern

A structure-heavy dump may show a group such as:

- `StructureTemplate$StructureBlockInfo` — the dominant object population;
- `BlockPos` — one of the repeated fields carried by those records;
- generic `Object[]` arrays — possible collection/backing storage for the same template data.

Do not turn each row into a separate patch. Verify the exact `StructureManager.structureRepository` implementation and any ModernFix cache replacement first. A bounded cache candidate should remain isolated while the A/B test is incomplete. Keep structure-generation CPU activity, heap retention, and MSPT correlation as separate evidence lanes.

## Worked persistent-data pattern: Lootr

A large population of `noobanidus.mods.lootr.data.AdvancementData$UUIDPair` objects is a legitimate secondary candidate when the exact Lootr JAR uses a `Set<UUIDPair>` in `SavedData`, exposes `add`/`contains` without a corresponding removal API, and the live server has a large `Lootr-ScoreData.dat` or related file. The set can be both a long-term memory population and a possible save-time serialization cost because the saved-data writer walks every pair and creates NBT records.

This is still not proof of a leak or MSPT cause. The pair set may intentionally preserve per-player/per-container scoring semantics. Arbitrary size caps, age expiry, LRU eviction, and player logout cleanup can allow loot or score state to be re-created and are unsafe by default.

The safe candidate shapes are:

- a separate source-controlled companion or upstream fork that removes pairs only when the corresponding container record is proven permanently deleted;
- an offline, backup-derived maintenance tool that correlates pair UUIDs with existing durable Lootr container records before pruning;
- instrumentation-only work that counts score-set growth and profiles save serialization before changing semantics.

Do not hook `ChestData.clear()` solely because its name sounds like deletion. Confirm its bytecode and callers; in the examined Lootr path it clears per-player inventory entries, not necessarily the durable chest record.

## MSPT correlation gate

If a persistent file is large, profile the save boundary separately. Compare:

- ordinary warmed-up tick MSPT;
- autosave or explicit-save MSPT;
- saved-data serialization duration and allocations;
- file size and pair-count growth over the same workload;
- a baseline and the exact secondary candidate in separate disposable runs.

A single maximum MSPT value is an outlier, not attribution. A candidate that reduces RSS or file size but changes gameplay state is not an accepted performance fix.

## Reporting pattern

Report the dominant candidate first, then the strongest secondary candidate, then why other top classes are not actionable. State whether the secondary is ready for a candidate, investigation-only, or blocked by missing dominator/lifecycle evidence. Keep unrelated fixes out of the same artifact when that would prevent attribution.

Record any HPROF hash mismatch as an evidence-quality blocker. The dump can still prioritize investigation, but exact leak acceptance requires an identity-matched artifact or a fresh capture with reconciled hashes.

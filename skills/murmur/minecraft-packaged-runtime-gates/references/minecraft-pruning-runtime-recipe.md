# Minecraft pruning/trim runtime recipe

Use this recipe when a Minecraft candidate changes chunk pruning, region-file handling, command registration, cancellation, or related sidecar cleanup.

## Qualification sequence

1. **Freeze the exact candidate.** Record source HEAD/tree, candidate ID, primary artifact path/size/SHA-256, Minecraft/loader/Java versions, runtime root, loopback port, and every evidence path. Keep the source worktree immutable during independent review.
2. **Run deterministic gates first.** Use the exact target Java executable, run a clean build and all relevant tests, enumerate the actual JAR emitted by that build, inspect archive metadata/classes, and recompute the artifact hash. Update the manifest, parent gates, and pin from those observed values; never assume a previous patch-version filename remains current.
3. **Verify platform registration.** Run the platform-specific development task (`:forge:runServer`, `:fabric:runServer`, or `:neoforge:runServer`) only as a diagnostic. Exercise the real platform command syntax against the running server. If old Loom does not expose a common module to the dev mod classpath, use the platform's native `loom.mods`/module wiring rather than copying classes or adding a dev-only scaffold, then rebuild.
4. **Stage the exact packaged runtime.** Use the loader's generated server closure, exactly one primary candidate JAR, loopback-only networking, a unique disposable level, accepted EULA, bounded heap, and no production files. Launch through the packaged loader script/arguments rather than Gradle when the question is release-artifact behavior.
5. **Build a meaningful fixture.** Include at least one region with an eligible chunk, one neighboring chunk that must be retained, and—when supported—POI/entity sidecars. Include a loaded/force-loaded case when the feature claims protection for it. Record pre-operation region/sidecar hashes and chunk presence so a zero-deletion run cannot be mistaken for a deletion test.
6. **Exercise the command path.** Run the extended command exactly as users will invoke it, verify the confirmation/maintenance warning, run the operation, and capture processed-region, deleted-chunk, failure, cancellation, and sidecar counts. Test both inside and outside forms when both are registered. A command that only emits confirmation is a registration gate, not a behavior gate.
7. **Prove mutation and read-back.** Stop cleanly, hash/read the mutated region and sidecar files, restart the same world with the same exact JAR, and verify that eligible chunks remain deleted, protected chunks remain present, and the server reaches its real readiness marker without candidate-specific errors. If the fixture deletes zero chunks, mark physical deletion and sidecar behavior unavailable.
8. **Exercise cancellation separately.** Start a scan large enough to remain active, issue cancellation and shutdown paths, and verify no later region/terrain/POI/entity mutation occurs after cancellation is observed. Treat an already-held bounded mutation as allowed to finish, but require a final cancellation recheck before each subsequent mutation or whole-region deletion.
9. **Measure honestly.** Use the same generated region bytes, payload shape, JVM flags, warmups, and iteration count for filtered and full-reader comparisons. Report elapsed time and peak RSS/heap independently. If repeated runs disagree on timing, claim only the stable memory or allocation result and do not advertise a throughput improvement.
10. **Record scope.** Separate static acceptance, exact packaged-runtime smoke, populated deletion/read-back, sidecar, loaded-chunk, backup/restore, soak, and production-effect authority. Do not promote a successful empty-world scan to live-server readiness.

## Reusable evidence fields

- `candidate_id`, `source_head`, `artifact_sha256`, and `runtime_artifact_sha256` must be identical across the pin, runtime wrapper, and acceptance record.
- Record the exact command, confirmation response, regions processed, chunks deleted, sidecar changes, cancellation result, readiness marker, shutdown result, restart result, and post-restart protected-chunk result.
- Preserve pre/post file hashes for each mutated region and sidecar; retain raw logs by path/hash but give independent reviewers a compact deterministic excerpt ledger.
- Record unavailable gates explicitly instead of inferring them from zero counts, process exit status, or source presence.

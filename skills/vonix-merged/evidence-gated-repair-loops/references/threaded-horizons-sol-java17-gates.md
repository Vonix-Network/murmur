# Threaded Horizons SOL findings and Java 17 gate recipe

This reference captures the reusable session pattern for Forge 1.18.2 / Java 17 Threaded Horizons candidates. It is evidence guidance, not acceptance.

## Parent gate

Run from the exact candidate root:

```text
JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew clean test build --offline --no-daemon --rerun-tasks
```

Record the complete test count, `COMPLETION_SCAN_PASS`, `BUILD SUCCESSFUL`, warnings, artifact path, and SHA-256. A green build remains candidate evidence only.

## Focused SOL review contract

Ask exact SOL to inspect named current source files and directly referenced tests only. Require structured JSON with candidate root/HEAD, verdict, findings, recommended fixes, required tests, deferred items, constraints, acceptance, and effects. The report must distinguish:

- `ADVISORY_REPAIR_REQUIRED`
- `ADVISORY_NO_FINDINGS`
- `BLOCKED`

## Reusable findings pattern

The Threaded Horizons candidate exposed these classes of issue:

- pipeline admission cancellation and same-chunk lease ownership;
- strong-key dirty-generation lock retention requiring identity-weak reference-queued state;
- combined-lock cancellation/requeue/duplicate-dispatch lifecycle;
- scheduler raw-task starvation behind replenished lock work;
- shutdown ordering and quiescence before global executor/logging termination;
- outer biome-sampler retention despite sampler-aware inner keys;
- no-tick update budget off-by-one and mutation-during-iteration;
- duplicate stacktrace allocation despite a unique-retention cap.

Repairs must preserve threaded worldgen/features, reduced lock radius, disabled async chunk request, vanilla WorldGenRegion read visibility, Beardifier/variant adaptation, and fail-closed behavior. Do not use local queue drops, guessed view-distance constants, empty reads, swallowed errors, widened locks, or async entity/world access.

## Runtime boundary

Static source review and Java 17 build do not prove MSPT/RAM improvement or packaged runtime activation. Require matched runtime profiling and packaged-artifact/user-path evidence separately. A predecessor artifact or prior SOL report cannot accept a successor candidate.

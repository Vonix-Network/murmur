# Parent-gate repetition and runtime-resource closure

Use this reference after a worker mutates a concurrency-sensitive Minecraft/Forge candidate.

## Exact-candidate parent closure

1. Treat the worker report as implementation evidence only. Re-enumerate the live candidate and compare changed paths and per-file hashes against the worker report and prior pin.
2. Run the parent-owned exact command from the live candidate, normally:

   ```text
   JAVA_HOME=<pinned-java-17> ./gradlew --no-daemon clean test build
   ```

   Record exit code, actual test count, failures, skipped tests, completion-scan result, and the rebuilt artifact hash. A worker hash is not authoritative; JAR manifest timestamps or rebuilds may change it.
3. Run filtered tests for diagnosis, but do not use them as full-suite closure. For concurrency/state-machine candidates, force repeated full executions. Gradle `test` can be `UP-TO-DATE`; use `cleanTest` or another exact invalidation for each repetition. Three successful full executions are a useful minimum for a race found only under suite interaction.
4. For future/queue/accounting races, add a deterministic regression that observes state from the future completion boundary (for example, a `whenComplete` observer). Prove the required admission/pending state is already released when the externally visible future becomes terminal. Require a RED run before the production fix and GREEN focused plus repeated full-suite runs afterward.
5. Run packaged runtime closure against the exact parent artifact hash, not a worker or predecessor JAR. Stage only that hash, capture connector/mixin activation, exercise the real startup/world-generation path, require `Done` and clean shutdown, and keep isolated logs/status paths. Any OOM, missing `Done`, crash, or hard failure is a failed gate even if an earlier artifact passed.

## Resource preflight for heavy packaged gates

Before launching a Forge world-generation gate, record RAM available, swap total/used, disk availability, and short memory-pressure/swap-I/O observations. A populated swap device is not proof of active thrashing: inspect swap-in/out (`si`/`so`) and PSI. Conversely, an OOM during the exact packaged run is a real gate failure; do not relabel it as harmless environmental noise without evidence.

Do not disable swap merely to make an OOM disappear. If the owner explicitly authorizes a swap change, make the smallest scoped change, preserve a mode/ownership-safe fstab backup before a persistent edit, validate fstab, reload systemd when needed, and re-check available RAM before starting another high-memory runtime. If headroom is insufficient for the declared JVM heap plus native overhead, stop and report the owner action instead of risking unrelated services. Keep the exact OOM evidence and prior-artifact distinction in the candidate report.

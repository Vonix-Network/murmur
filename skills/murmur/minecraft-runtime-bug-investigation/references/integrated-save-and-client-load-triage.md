# Integrated save and client-load triage

Use for Forge 1.18.2 reports combining slow world entry, FastQuit waiting screens, integrated-server save stalls, or multiple custom companions.

## Evidence sequence

1. Pin observed versus controlled runtime separately: Minecraft, Forge, Java, exact loaded JAR hashes, effective configs, world identity, and time window. A Java/Forge mismatch is a confounder, not a diagnosis.
2. Read `latest.log`, `debug.log`, and stderr together. Extract first/last save markers, `all dimensions are saved`, FastQuit completion/wait markers, ModernFix phase timings, watchdog/tick debt, and exception counts. Do not equate a ModernFix process-total metric with one world-open duration.
3. Attribute UI separately from the blocked operation. FastQuit owns its waiting screen; the underlying save owner requires server-thread/IOWorker evidence. A later world saving normally proves the stall is conditional, not that the stack is healthy.
4. Separate parser/resource faults from save faults. Repeated GeckoLib `MathBuilder`/`MolangParser` exceptions identify a parser/input path; inspect the exact resource/JAR owner before attributing them to a performance companion.
5. During an unfinished integrated save, capture three `jcmd <pid> Thread.print -l` dumps five seconds apart, plus JFR through world open and shutdown. Stop a disposable reproduction at a bounded timeout after evidence capture; never force-kill first.

## Minimal attribution matrix

Run three repetitions per case on an immutable world clone with Minecraft 1.18.2, Forge 40.3.11, Java 17:

- Full pack + exact candidates, required Threaded Horizons behavior enabled.
- Full pack without Threaded Horizons (attribution-only test; never a production workaround).
- Full pack without the separate performance companion (attribution-only test).

Compare blocked stacks, phase timings, and save completion—not only whether the UI returns. Capture client/server logs, configs, hashes, thread dumps, and JFR for every case.

## Confirmed-versus-plausible rules

- FastQuit waiting screen is confirmed as a UI owner, not proof of the underlying save blocker.
- A save-future join, IOWorker termination wait, or autosave path is only a repair target after a dump or repeated A/B binds it to the stall.
- GeckoLib parser exceptions confirm the throw path; malformed animation ownership still requires resource ID/path attribution.
- A renamed or rebuilt successor invalidates prior artifact acceptance and requires fresh exact identity review.

## Research notes from the 2026-08-19 review

- FastQuit documents background saving and waiting when necessary: https://modrinth.com/mod/fastquit
- FastQuit source reference: https://github.com/contariaa/FastQuit
- GeckoLib 3.0.57 is listed for Forge 1.18.2: https://modrinth.com/mod/geckolib/version/3.0.57
- Exact Threaded Horizons candidate save boundaries observed in source: `MixinThreadedAnvilChunkStorage.java` synchronous store/save-future draining and `MixinStorageIoWorker.java` executor termination waiting. These are hypotheses until runtime evidence identifies the blocked task.

## Required repair closure

If evidence binds the fault to Threaded Horizons, preserve durability, fail-closed behavior, threaded worldgen/features, reduced lock radius, and required async behavior. Add regressions for active writes during shutdown, multiple dimensions, consecutive FastQuit worlds, failed stores remaining dirty, unload during save, autosave requeue, no dropped futures, all dimensions saved, and executor shutdown. Any source or artifact change creates a successor pin and requires fresh parent gates plus independent SOL review.
# Client-side stall and memory-retention triage

Use this reference when one Minecraft player reports FPS drops, freezes, or lag in a particular dimension, after teleporting, or after repeated deaths. It complements server-side tick and container-memory forensics; it does not replace a server profile when the symptom is rubber-banding.

## 1. Identify the evidence boundary

1. Read the launch banner and thread names. `Render thread`, `Sound engine`, Iris/Sodium, client GUI, or `ClientLevel` records identify a client log; `Server thread`, `Can't keep up!`, MSPT, watchdog, or server tick timings identify server evidence.
2. Keep the claims separate:
   - client log: render/input/client heap/resource/pipeline behavior;
   - server log or Spark profile: tick cost, entity AI, world generation, chunk load, and server-side network pressure;
   - packet/timeout lines: transport symptoms, not proof of their source.
3. If the only artifact is a client log, explicitly state that server TPS is unverified rather than filling the gap with client-side inference.

## 2. Build one event timeline

Extract exact timestamps and line numbers for these families:

- the affected player's deaths, respawns, joins, logouts, and clone events;
- teleport, home, death-location, or previous-location messages;
- dimension transitions and resource/render-pipeline creation or destruction;
- chunk-worker stop/start, chunk access, map/minimap, and resource reload events;
- `Received synced attachments from unknown entity` or equivalent entity/packet warnings;
- AllTheLeaks or another client memory monitor's baseline/current/delta and retained-object counts;
- `Can't keep up!`, MSPT/tick timing, timeout, watchdog, disconnect, OOM, and GC indicators.

When a search tool caps results, use a bounded Python parser over `Path.read_text(...).splitlines()` and write a scratch TSV/Markdown summary. Count every match, preserve source line numbers, and read the summary back before interpreting it.

## 3. Recognize the death/teleport retention pattern

Treat this sequence as a high-confidence client-lifecycle trigger:

`death -> attachment/entity warning -> dimension exit -> render pipeline destroy/create -> chunk-worker restart -> automatic return to death/previous location -> death`

A repeated cycle can retain old `LocalPlayer`, `ClientLevel`, render pipeline, or chunk objects even though the player sees a normal respawn. The hostile entity is the trigger for the cycle; do not call its model or AI the memory-leak owner without a profiler or an A/B test.

Correlate the cycle rather than blaming the first noisy line. Iris/Sodium pipeline messages show participation in the transition, not ownership of the leak. VSU or another teleport helper may amplify the loop by returning the player to the same unsafe location, while NeoForge attachment warnings indicate respawn/entity timing churn; neither is conclusive alone.

## 4. Measure retention without overclaiming

Use multiple snapshots from the same JVM. Report the detector's values exactly, for example `B: ... / C: ... / Diff: +...`, and trend:

- rising `LocalPlayer` or `ClientLevel` instance counts;
- rising `ChunkAccess`/`LevelChunk` counts, noting transient spikes separately from a persistent rise;
- rising reported memory delta and any explicit high-memory alert;
- clone/level-update counts increasing alongside dimension transitions.

A single large sample is a burst, not automatically a leak. A rising floor across repeated snapshots plus stale player/world instance counts supports retention. Do not convert the detector's delta into a heap limit, GC rate, or time-to-OOM unless JVM metrics or a profiler establishes those values.

## 5. Separate secondary signals

- If the log says shaders are disabled, do not prescribe disabling shaders; inspect the actual Iris setting first.
- Treat Sodium GPU workarounds or an old-driver warning as a possible frame-rate reduction, not an explanation for a multi-snapshot memory climb.
- Treat JEI/EMI recipe reload timings as startup or reload hitches unless they recur during the affected play window.
- Treat repeated `ERROR`/`WARN` lines as relevant only when their timestamps and thread match the stall; startup data-validation spam is not automatically the runtime cause.

## 6. Verify with the smallest reversible A/B test

1. Stop the automatic death-location/previous-location return or move the player to a safe location outside the hostile loop.
2. Restart the client to clear already-retained client objects; this is a reset, not a fix.
3. Reproduce the same dimension entry without repeated death/teleport cycling and keep the memory detector active.
4. Compare at least two snapshots from the same JVM. A flat player/world count with return disabled confirms the loop as the trigger; a continued climb means the next suspect needs isolation.
5. If the player still reports rubber-banding after the client loop is removed, collect a server Spark profile or server log. Do not attribute that symptom to the client leak without server evidence.

## 7. Report the result cleanly

Use confidence labels:

- **High confidence:** observed retention trend or explicit client high-memory alert, with a correlated lifecycle loop.
- **Medium confidence:** a teleport/respawn or dimension subsystem is the trigger, but the owning mod is not isolated.
- **Unproven:** server TPS, network root cause, exact leaking mod, or GPU-driver causality without the matching artifact.

Give the immediate mitigation separately from the permanent fix, and state whether any server/client state was changed during the investigation.

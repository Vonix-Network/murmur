# JVM and Performance

`applies_to`: Java Edition dedicated servers; flags and supported Java lines are target-sensitive.
`source_fetched_utc`: 2026-08-07T02:33:48Z
`primary_sources`: https://docs.gradle.org/current/userguide/toolchains.html ; target loader/Minecraft docs; Spark project documentation at use time.

## Pin first

Record exact Minecraft/loader, Java major, heap limits, container memory, CPU allocation, view/simulation distance, player count, and pack identity. Do not prescribe flags from mod count alone.

## Signals

Use MSPT/TPS as symptoms, not diagnoses. Correlate with CPU, memory, GC pauses, disk/chunk I/O, entity counts, chunk generation, and representative workload. Separate server-thread stalls from client rendering, network delay, and panel telemetry.

## Evidence

Capture fresh bounded samples and profiler identifiers/artifacts, not a claim that a profiler was run. For watchdogs preserve multiple dumps and the deepest non-vanilla frames. For OOM/GC classify heap pressure, leak/retention, allocation spikes, and container limits before changing Xms/Xmx.

## Build/runtime split

Gradle toolchains make compiler/runtime intent explicit, but a build toolchain does not prove the production JVM is correct. Verify both. Keep JVM flags minimal, target-verified, and reversible; record the candidate diff and post-change measurements.

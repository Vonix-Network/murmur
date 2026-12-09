# Live panel memory-retention investigation

## Purpose

Reusable evidence procedure for deciding whether a suspected Minecraft memory-retention problem is still observable in a recent Pterodactyl run. This is a diagnostic reference, not deployment authority.

## Evidence matrix

| Question | Required evidence | Safe interpretation |
|---|---|---|
| Which server was inspected? | Live server inventory, human name, compact ID, full UUID | The compact ID is valid only after name/UUID reconciliation. |
| Is the process present? | Fresh snapshot/state | `running` proves process presence, not a healthy player path or leak absence. |
| Is memory high? | Fresh snapshot/utilization plus configured panel memory | Report the raw value and calculate the ratio if the endpoint denominator is absent/zero. |
| Is memory increasing? | At least two fresh snapshots with timestamps | Short-window drift is directional evidence only; it is not a controlled leak proof. |
| Is the suspected code active? | Exact loaded JAR/mod identity plus spark thread tree | CPU activity supports workload association, not object retention. |
| Is an object retained? | Fresh heap dump/heap summary, dominator or retained-size analysis, matched baseline | Required before calling the leak confirmed or the fix proven. |
| Was the repair applied? | Live runtime mod list and exact artifact identity | Source, filename, local build, or accepted candidate is not deployment evidence. |

## Collection sequence

1. Enumerate live servers and reconcile the target by human name and full UUID.
2. Take a fresh read-only snapshot and utilization sample. Record exact UTC timestamps, memory bytes/MB, configured memory, CPU, state, and uptime.
3. List `/logs` and `/config/spark`. Prefer targeted directory reads over an unbounded root manifest.
4. Read `latest.log` with exact substring filters for separate signatures: `OutOfMemory`, `Java heap`, watchdog markers, clean-stop markers, and relevant mod/candidate names. The Pterodactyl `line_contains` parameter is a literal substring filter; do not assume it accepts regex alternation. If a bounded read is large, parse the saved local read-back rather than repeatedly downloading the same remote file.
5. Read `config/spark/activity.json` and select the newest relevant entry by its epoch timestamp. Distinguish `Profiler (live)`, `Heap dump`, and `Heap dump summary`.
6. Verify the exact runtime mod identity from the profile metadata and/or live mod inventory. Record both the suspected dependency and the repair companion; absence of the intended candidate is itself important evidence.
7. Interpret CPU sampler stacks as workload evidence only. Separate structure/chunk/worldgen paths, entity AI, and historical candidates such as dragon-follow maps.
8. If no fresh heap artifact exists, stop at `unresolved/plausible`; request or schedule a controlled heap capture and matched comparison rather than claiming confirmation.

## Raw spark profile route

On 2026-09-03, the public spark viewer page for a live profile returned only a JavaScript shell (`Downloading...`). The working read-only fallback was:

- Viewer: `https://spark.lucko.me/<code>`
- Default raw payload host discovered from the viewer bundle: `https://spark-usercontent.lucko.me/<code>`
- Request `Accept: application/x-spark-sampler` and inspect the returned content type.
- The payload is a protobuf binary. The spark viewer's generated classes identify `spark.SamplerData` as the full sampler tree and `spark.SamplerDataLite` as a metadata-oriented message. A pinned decoder can load the viewer's generated protobuf definitions without treating the public page as authoritative data.

For a reusable decoder, load the exact viewer chunks that contain the generated protobuf definitions, register their webpack modules in an isolated Node VM, obtain the `spark.SamplerData` message class, and call `fromBinary` on the raw bytes. Emit only bounded summaries: start/end epoch, interval, tick count, loaded source versions, thread count, and aggregated nodes matching `structure`, `chunk`, `worldgen`, `DragonFollowPlayerFlying`, `tailingDragons`, `GC`, or `memory`. Do not print or persist the full profile unnecessarily.

## Worked Isle of Berk boundary

The September 3, 2026 panel inspection used server `a0b7f085` (`Isle of Berk (Claws of Berk)`). The newest spark activity was a live profile created at `2026-09-03T16:34:36Z`, covering `2026-09-03T12:55:18Z` through `2026-09-03T16:34:34Z`, with a 10-second interval and 263,017 ticks. Its runtime metadata included Isle of Berk `1.2.0`, ModernFix `5.18.0+mc1.18.2`, `memoryleakfix` `1.0.0`, and the loaded companion `isleofberkperformance` `1.3.4`; the unfinished 1.3.5 structure-cache candidate was not present.

The decoded CPU tree showed approximately:

- 23,920 structure-related samples, including `StructureFeatureManager` activity.
- 8.9 million chunk-related samples.
- 140 `DragonFollowPlayerFlying` samples.

At `2026-09-03T17:01:30Z`, the panel reported 30,486.4 MB against the configured 32,768 MB allocation. The utilization endpoint displayed a zero denominator, so the approximately 93.04% ratio was calculated against the configured limit. A prior sample at `16:55:54Z` was 30,485.0 MB. The current log had no `OutOfMemory`, `Java heap`, or watchdog matches.

Correct conclusion: the memory symptom remained operationally concerning and the structure/chunk path remained active, but the run did not contain a fresh heap-retention artifact. The result was `unresolved/plausible`, not `confirmed leak` and not `fix proven`. The only heap dump visible in `/config/spark` was the older `heap-2026-08-29_09.10.05.hprof`; a definitive decision still required a new high-water heap dump and matched retained-size comparison against the earlier baseline.

## Reporting pattern

Lead with the decision:

- `No current symptom` only when fresh resource and workload evidence support it; do not equate no OOM with no leak.
- `Unresolved/plausible` when RSS is high or rising and the relevant path is active, but retention evidence is missing.
- `Confirmed retained-memory issue` only when a fresh heap analysis identifies the exact retained path and the evidence is independent of the implementing candidate.
- `Fix proven` only after a matched before/after heap or runtime comparison with the exact candidate bound and all required gates passed.

Always state what was not changed. Keep deployment, restart, heap capture, and production remediation as separate owner-authorized effects.
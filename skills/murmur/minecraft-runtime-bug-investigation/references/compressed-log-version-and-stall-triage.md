# Compressed-log version identity and abrupt-stall triage

Use this reference when a Minecraft incident arrives as uploaded `.log.gz` files, especially when rotated debug logs and restart logs may belong to different launches.

## 1. Extract and preserve before interpreting

- Preserve each original compressed upload unchanged.
- Decompress every supplied file into a separate, deterministic evidence directory.
- Do not identify a file only by its user-facing basename; uploads can contain repeated names such as `debug-4.log.gz`. Keep the document identifier and mapped local path.
- Record compressed/decompressed size, line count, first/last timestamp, and a content hash where available.

## 2. Prove the exact loaded mod artifact

Use two independent runtime signals, in this order:

1. **Forge discovery evidence** — prefer the exact line:

   ```text
   Found valid mod file <filename>.jar with {<modid>} mods - versions {<declared-version>}
   ```

   This proves what Forge discovered for that launch. A `TH_MIXIN_APPLIED` line alone proves mixin activity, not the artifact version.

2. **Runtime stack binding** — a stack frame that includes the exact JAR filename and declared version binds that artifact to the code path that executed, for example:

   ```text
   ...StructureGeneration.ensureGenerated(...) ~[threaded-horizons-...-<candidate>.jar:0.1.0-alpha.5]
   ```

A source filename, local candidate, prior build report, or user statement is not a substitute for either runtime signal. If a log has only mixin names and no discovery/version line, report the version as unknown rather than inferring it from timing or a neighboring upload.

## 3. Separate launches and failure classes

Build a timestamped launch table before aggregating findings. It is valid for one upload set to contain:

- an older restart attempt with a startup `InvalidMixinException`/AASTORE failure;
- a later launch that discovers a repaired candidate;
- a player-loaded runtime that uses the repaired candidate and then stalls.

Never attribute the old startup exception to the later gameplay window merely because both mention the same mod. Conversely, do not claim the old failure is excluded from all causality until the live runtime is proven to have loaded a different artifact and the relevant old failure is absent from that window.

## 4. Classify abrupt endings conservatively

Use explicit labels:

- **Server-thread stall proven:** repeated `Can't keep up` warnings with increasing delay, or an equivalent measured tick backlog.
- **Runtime subsystem involvement strongly supported:** the exact candidate appears in a stack or worker path adjacent to the stall, and the same subsystem continues operating in the incident window.
- **Process loss/crash proven:** requires an independent termination signal such as a watchdog report, JVM fatal/OOM/native marker, clean or forced shutdown read-back, panel process transition, or a fresh-start boundary that is independently correlated to the prior process. A log that simply ends is not enough.
- **Partial shutdown/process-loss candidate:** the log ends without `Stopping the server`, watchdog, or crash report, and a later fresh launch exists, but no independent process-state evidence explains how the prior launch ended.

`Done (...)` proves startup readiness only. It does not prove healthy multiplayer operation. A later fresh boot supports a launch boundary but does not identify whether the prior process crashed, was killed, or was manually stopped.

## 5. Bound causal language

For each proposed cause, label the claim:

- **PROVEN:** directly observed in the exact launch and timestamp window.
- **STRONGLY SUPPORTED:** multiple independent signals align, but alternative mechanisms remain.
- **PLAUSIBLE ONLY:** technically consistent correlation without causal proof.
- **UNSUPPORTED:** the required runtime or termination evidence is absent.

Examples:

- Exact JAR/version in Forge discovery: `PROVEN`.
- Exact JAR/version in a runtime stack frame: `PROVEN`.
- Async worldgen/structure work adjacent to escalating lag: `STRONGLY SUPPORTED` involvement.
- A cache NPE caused the stall: `PLAUSIBLE ONLY` unless a causal trace or controlled differential proves it.
- “The process crashed” from an abruptly ending log alone: `UNSUPPORTED`; at most `PARTIAL SHUTDOWN/PROCESS-LOSS CANDIDATE` with a correlated later launch.

## 6. Reporting and effect boundary

Return exact local evidence paths and line numbers, sanitized excerpts, launch boundaries, candidate identity, and unresolved alternatives. Keep the candidate disabled in production when the runtime causal boundary is unresolved. Do not turn a successful isolated boot or a later clean restart into multiplayer acceptance, and do not restart, upload, or enable a production candidate as part of read-only diagnosis.

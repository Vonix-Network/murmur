# Multi-server crash triage

Use this reference when an owner asks whether recent crashes share the same cause across Pterodactyl-backed Minecraft servers.

## Read-only collection

1. Pin the date/time window, server names/IDs, Minecraft versions, loaders, Java lanes, and the excluded fleet targets.
2. Enumerate `/crash-reports` per allowed server. Count only files whose crash-report filename date falls inside the requested window; do not treat an existing directory or panel `running` state as an incident.
3. Read each report's header and first causal stack. Record `Time`, `Description`, exception/error, `Suspected Mods`, top application frames, and the exact loaded JAR/version where present.
4. Read the relevant `latest.log` window to distinguish the incident from a subsequent automatic restart. A new `ModLauncher` sequence after the report is restart evidence, not proof that the next process had the same cause.
5. Inspect the live `/mods` inventory and relevant config files. A published or locally verified fix is not deployed evidence; compare the exact active filename/version/hash and active config values.

## Classification

Group reports by mechanism, not by filename or broad exception class:

- **Direct crash:** a reproducible application stack such as `LookControl <- AltFollowGoal` with an exact null dereference.
- **Startup/mod-loading failure:** `ModLoadingCrashException`, loader mismatch, missing class, or dependency/event-bus incompatibility.
- **Watchdog timeout:** `ServerHangWatchdog` proves that one tick exceeded the limit, not why. Require the actual `Server thread`/worker stack and the preceding log window before assigning a mod or deadlock cause.
- **I/O stall:** a watchdog stack ending in file/stat/config writes is a separate filesystem or persistence candidate from chunk/worldgen contention.
- **Chunk/threading stall:** `ChunkMap`, `ServerChunkCache`, chunk loading, or async worldgen frames are a separate candidate family from entity AI or file I/O.

A shared `ServerHangWatchdog` label is not shared causality. If the report says `Suspected Mods: NONE`, lacks the server-thread owner stack, or only contains the watchdog thread, classify the root cause as **unverified** and preserve the evidence gap.

## Remediation boundaries

- Fix a direct compatibility crash at the exact loaded mod boundary. For third-party Minecraft JARs, use a source fork, companion, or explicit overlay; never edit the third-party JAR in place.
- If a companion release exists but an older filename is active, report the deployment gap separately and require backup, exact artifact/hash verification, authorized upload, and separately authorized restart before changing production.
- For a configurable feature, a reversible disablement can be proposed as an immediate workaround, but do not apply it during read-only triage.
- Investigate watchdog families independently: capture a fresh dump with the server-thread stack, then use a disposable A/B runtime to isolate chunk/threading candidates and separate storage/I/O checks for file-write stalls.
- For loader failures, correct the loader-specific JAR set and dependency versions; do not apply an unrelated runtime compatibility patch.

## Owner-facing report shape

When the owner asks for a simple response, lead with a direct yes/no, list each crash family in short bullets, then give the smallest actionable fix per family. Do not narrate routine tool calls or include hashes and long stack traces unless requested. Always state what was **not** changed (no restart/upload/config edit) when the live system was inspected read-only.

# Read-only log collection and startup evidence

Use this reference when the user only asks what a modded Minecraft server log shows. Keep the operation read-only: do not restart, send console commands, or edit files.

## Collection pattern

1. Pin the exact server with a fresh snapshot and record the observation time.
2. Read `/logs/latest.log` with bounded `max_bytes` and `max_lines`. An empty or rotating latest log is not evidence that no log exists.
3. If it is empty or incomplete, enumerate `/logs`; inspect the newest non-empty current log and `/logs/debug.log`.
4. Query targeted filters separately: `ERROR`, `FATAL`, `Exception`, `Caused by`, `Failed`, `Stopping`, and `Done`. Respect the effector's line limit (for this Pterodactyl reader, `max_lines` must be no more than 2048).
5. If a tool result is truncated and persisted locally, parse the spillover file rather than repeating the same remote read. Extract both matching signatures and the last returned lines.
6. Inspect the newest `/crash-reports` files. Read their contents; a zero-byte report is an empty artifact and cannot explain a crash.
7. Re-read the fresh server snapshot after log collection. State can change during inspection.

## Interpretation boundary

- `Done (...)!` in the current startup log plus a fresh `running` snapshot is startup evidence.
- Panel `running` alone is not boot/readiness proof.
- Malformed JSON, unknown recipe items, invalid loot tables, missing optional mixin classes, trust metadata warnings, and compatibility exceptions are separate findings. Do not call them the boot cause when the log reaches `Done`.
- An empty `latest.log` may be a rotation/race; use the non-empty current log and debug log before concluding no evidence exists.
- Distinguish `started with content errors`, `startup incomplete`, and `crashed with a populated report`.

## Forge log signatures observed in practice

A Forge 1.18.2 startup can reach `Done` while reporting: a client-only mod loaded on a dedicated server, auto-correction of `fml.toml`, a missing optional Quark class, trust-manager messages logged at `FATAL` while assuming JARs are trusted, malformed JSON data, unknown recipe item IDs, malformed/unknown loot-table entries, and a reflective `NoSuchMethodException`. These should be reported as content/config/compatibility findings and ranked by causal proximity, not conflated into a fatal boot diagnosis.

A prior dated server log may also contain an isolated player-stat JSON parse warning. Treat that as a minor data-file issue unless it correlates with the failure window.

## The crash report's own environment block identifies the host it ran on

A crash report embeds a `-- System Details --` section that pins the runtime that
crashed, and it can disagree with the server you are looking at now. Read it
before attributing a crash to current state:

- `Memory: <used> / <committed> up to <max>` and the `JVM Flags` line (`-Xms`,
  `-Xmx`) record the **heap the crash actually ran under**.
- `Processor Name`, `CPUs`, and `Swap memory` record the **host hardware**.
- `Minecraft Version`, `Java Version`, and the mod table record the stack.

This is decisive after a host migration or RAM upgrade: a report whose `-Xmx` is
the **old** allocation (e.g. `-Xmx18381M` on an 8-core Zen3 box) predates the
move/upgrade and is **historical**, even when the mod set matches today's install
and the filename timestamp looks recent. Cross-check the report's heap/hardware
against the current panel `limits` (authoritative allocated RAM) before claiming
the incident reflects live capacity, and say plainly when the two disagree
rather than reporting the crash as current.

Note the asymmetry: the crash report's own fields are authoritative for *the run
that crashed*; the panel `limits` are authoritative for *current allocation*. Do
not read one as evidence for the other.

## Reporting

Report the exact log path(s), observation timestamps, fresh state, readiness marker, and categorized findings. Sanitize excerpts: omit player IPs, signed URLs, credentials, and unnecessary player-identifying details. Do not disclose raw logs when a concise sanitized diagnosis is sufficient.

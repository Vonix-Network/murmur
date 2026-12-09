# Agent-created live-effect attribution

Use when the owner disputes having initiated a live effect such as a service stop/restart, transient unit, detached helper, deployment, or cleanup.

## Evidence order

1. Pin the exact event timestamp from the service journal, including unit, old/new PID, invocation ID, exit status, and signal.
2. Inspect the current and rotated system logs around that timestamp; capture shell/audit records without exposing credentials.
3. Search durable Hermes session/tool history for the exact transient-unit name, description, script path, and effect command. Search by distinctive command fragments and unit names, not only natural-language summaries.
4. Read back the referenced script/helper and record path, owner, mode, creation time, and exact effecting command.
5. Map the initiating session to its model/profile only after the evidence binds the session/tool record to the script or command.
6. Check current state for recurrence: cron, timers, transient units, enabled units, process tree, and persisted helper paths.

## Attribution rules

- A worker's report is not proof of owner authorization.
- A systemd description is not attribution; it identifies the unit, not who created it.
- Session history can bind a tool call to a producer, but must be correlated with current journal/source evidence.
- Keep profile boundaries explicit: distinct `HERMES_HOME`, systemd unit, process command line, and messaging identity are separate domains.
- If the exact producer/effect binding is missing, report `ATTRIBUTION_UNPROVEN`; do not name an agent or user from timing alone.
- Once a one-shot is complete, prove it is not recurring before declaring the trigger removed. Preserve forensic artifacts for owner review.

## Reporting

Lead with: attribution status, exact effect, recurrence status, preserved evidence paths, and owner action. Keep command excerpts minimal and never include secret values.

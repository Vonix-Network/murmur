# Gateway trigger attribution

Use this reference when a Discord or other Hermes gateway turn appears to have started itself, especially when the model mentions an old scheduled operation.

## Attribution order

1. **Trusted ingress:** find the first `inbound message` or explicit gateway injection in the gateway log and correlate its sender, chat/thread, session, and UTC timestamp with the transcript.
2. **Transcript start:** inspect the first assistant plan and first tool calls after that event. A short numeric reply can inherit stale context and be interpreted as an operational confirmation; assistant prose is not proof of a schedule firing.
3. **Scheduler surfaces:** inspect all independently:
   - profile Hermes cron state, including `enabled`, `state`, `next_run_at`, `last_run_at`, `deliver`, and job origin;
   - systemd timers (`systemctl list-timers --all`);
   - host/user cron and cron directories;
   - watch-pattern or file-event injections;
   - async delegation completion injections.
4. **Service lifecycle:** read `ActiveState`, `SubState`, `NRestarts`, and `ExecMainStartTimestamp`. Housekeeping messages and a running service do not constitute a trigger.
5. **Final classification:** call it scheduled only when a live/eligible job or explicit injection has a matching execution record and time window. Otherwise classify it as direct ingress, resumed/inherited session behavior, restart recovery, or unresolved. Keep old completed jobs separate from active jobs.

## Evidence rules

- A model statement such as “checking the scheduled stop” is a hypothesis until matched to scheduler state and execution evidence.
- A one-shot job with `enabled=false`, `state=completed`, and `next_run_at=null` cannot explain a later turn.
- A lone `1`, `yes`, or `confirm` is not sufficient authorization for a consequential action when the current turn has no active job identity; require explicit disambiguation and a live lookup.
- Service health and turn health are separate. A connected Discord bot with `NRestarts=0` can still host a runaway turn.

## Prevention pattern

For unattended profiles, enable Hermes tool-loop hard stops rather than warning-only behavior:

```yaml
tool_loop_guardrails:
  warnings_enabled: true
  hard_stop_enabled: true
  hard_stop_after:
    exact_failure: 5
    same_tool_failure: 8
    idempotent_no_progress: 5
```

Use tighter thresholds when the tool is a reversible memory/consolidation tool. Runtime behavior must treat a tool result marked terminal (for example `done: true` with “stop retrying”) as a turn-level stop condition; do not rely only on the model to obey the text. Reduce or disable gateway progress bubbles separately to contain user-visible noise; that does not fix the underlying loop.

## Safe scope

Do not reset a session, delete transcript state, or restart the gateway solely because progress bubbles are noisy. First preserve read-only evidence and distinguish direct ingress, scheduler execution, session inheritance, and service recovery. If a reset is later authorized, use the gateway session-repair procedure and archive/verify all routing layers.

# Gateway auto-resume and restart triage

Use when a Discord/gateway session was interrupted and the user asks why Hermes stopped, whether it auto-continued, or how to make restart recovery more autonomous.

## What Hermes already does

- Gateway sessions interrupted during shutdown/restart can be marked `resume_pending` with reasons such as `restart_timeout`, `shutdown_timeout`, or `restart_interrupted`.
- On startup, the gateway enumerates fresh `resume_pending` sessions and logs lines like:
  - `Scheduled auto-resume for N restart-interrupted session(s)`
- Freshness is controlled by config:
  - `agent.gateway_auto_continue_freshness` in seconds.
  - `0` disables the freshness gate, meaning old resume markers can remain eligible.
- Source/config landmarks seen in current installs:
  - `gateway/session.py`: `HERMES_AUTO_CONTINUE_FRESHNESS` / freshness window.
  - `gateway/run.py`: startup scheduling (`_schedule_resume_pending_sessions`) and the restart-recovery system note.
  - `hermes_cli/config.py`: default config comments for `gateway_auto_continue_freshness`.

## Important nuance: auto-resume may not mean auto-continue old work

Some Hermes versions deliberately inject conservative recovery guidance for a blank startup-resume event:

- report that the session was restored,
- ask what the user wants next,
- do not re-execute old tool calls,
- skip unfinished work from history.

So a log line saying auto-resume was scheduled can still produce a user-facing “restored; what next?” response rather than continuing the interrupted build. If the user wants Devin-like autonomous continuation, propose a config/code toggle rather than hardcoding the behavior globally.

Safe design for that toggle:

```yaml
agent:
  gateway_empty_resume_mode: continue   # vs conservative/default
```

The `continue` prompt should instruct the agent to:

1. inspect durable state first (repo files, status docs, logs, workdir state),
2. continue from the latest safe checkpoint,
3. never re-run gateway restart/shutdown commands,
4. never blindly duplicate external side effects,
5. summarize what was resumed and what was skipped.

## Restart/root-cause triage checklist

1. Check service state and supervisor source:
   - `systemctl status hermes.service --no-pager`
   - `journalctl -u hermes.service -n 120 --no-pager`
2. Check Hermes logs for lifecycle lines:
   - `Received SIGTERM`
   - `Shutdown context`
   - `drain timed out`
   - `Exiting with code`
   - `Starting Hermes Gateway`
   - `Scheduled auto-resume`
3. Distinguish gateway restarts from provider failures:
   - Gateway restart: SIGTERM/SIGKILL/shutdown/startup lines, system boot records, service PID change.
   - Provider/stream failure: repeated `Responses API returned status 'failed'`, `429`, `overloaded`, `Invalid API response after N retries`, but service remains active.
4. Check boot history when systemd is the parent:
   - `who -b`
   - `last -x | head`
5. Check unit timeout/drain mismatch:
   - Hermes may warn if `TimeoutStopSec` is shorter than `agent.restart_drain_timeout + headroom`.
   - A safe override can set `TimeoutStopSec=210` for a 180s drain.

## Safety rules

- Do not restart/stop the gateway from inside a running gateway turn. It kills the process handling the command and can strand work. Run `systemctl restart hermes.service` or `hermes gateway restart` only from an external shell.
- If provider failures are the cause, do not diagnose them as gateway crashes. Recommend lowering concurrency, adding durable cron/script wrappers, or switching/fallback-routing the model instead.
- If memory use is high, note it as a risk factor, but do not claim OOM unless kernel logs or service status prove it.

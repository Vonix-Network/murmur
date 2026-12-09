# Announced Restart Workflow (player-present maintenance windows)

Canonical procedure for restarting a Pterodactyl game server **with players online**: branded in-game countdown, monotonic-clock orchestration, Discord status-channel announcements before+after, and graceful recovery if anything stalls.

**Replaces:** the old `vonix/server-restart-maintenance` skill (absorbed 2026-06-30).

## When this fires

- User requests a delayed/scheduled server restart ("restart in 30 min", "stability restart", "maintenance window").
- Any multi-step countdown (warn → warn → warn → execute).
- Any planned downtime touching a server where `list` reports players > 0.

## HARD RULE: 15-minute minimum when players are online

**Never schedule a player-present restart with less than a 15-minute warning window.** `--minutes 15` is the floor — `--minutes 5` / `--minutes 10` are NOT acceptable for player-present servers no matter how "urgent" the fix feels. Standing directive from WeedMeister (2026-06-30).

The only exceptions:
- (a) Empty server (0 players, verified via `list` console — not just log-tail heuristics).
- (b) WeedMeister explicitly approves a shorter window this turn.

If a config change is "critical enough to need 5 min," it's critical enough to either (i) wait 15 min, or (ii) be staged for the next natural restart window.

## Approach: single-process orchestrator (preferred), cron as fallback

**Owner-safe default:** use the single-process `scripts/safe_restart.py` for player-present or data-loss-sensitive maintenance. It accepts configurable warning minutes and `--reason`, then performs the T-30-second save/kick sequence, graceful stop/start, stuck-stop recovery, and verification. This preserves the one-PID/one-log operational model without token-heavy cron jobs.

Use `scripts/announce_restart.py` only for an explicitly accepted announcement/power-only window; it does not perform the pre-stop save/kick sequence. The detailed steps below describe that lighter announcement-only path.

## Steps — script-based (RECOMMENDED)

### 1. Identify the server + confirm panel

If you don't already know which panel hosts the server, `mcp_pterodactyl_list_servers` and `mcp_pterodactyl2_list_servers` (parallel) until you find it. See `references/multi-panel-fleet-ops.md` for the discipline.

### 2. Verify player presence (don't guess from logs)

```python
mcp_pterodactyl_send_console_command(server_id="<id>", command="list")
# Wait ~1.5s, then read /logs/latest.log tail and parse "Players Online: N/MAX"
# OR use scripts/ptero_fleet.py which does this for you across the fleet.
```

If 0 players AND user pre-authorized: skip the warning sequence, go straight to restart. If >0 players: confirm window length with user, then launch the orchestrator.

### 3. Launch the orchestrator in the background — keep stdout attached

The script lives at `scripts/announce_restart.py` in this skill. Run it via `terminal` with `background=True` and `notify_on_complete=True`.

**MUST launch the script directly. MUST NOT wrap it in `exec > logfile`.** Redirecting stdout/stderr away from Hermes makes the background watcher report `exited (exit code None)` while the countdown is still alive. The script now:

- heartbeats on stdout every 15s so the Hermes pipe stays live;
- writes a durable log to `/tmp/<server-id>-announce-window.log`;
- writes liveness JSON to `/tmp/<server-id>-announce-window.status.json`.

```
terminal(
  command='/root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/'
          'announce_restart.py --server-id <id> --minutes 15 --reason "<why>"',
  background=True,
  notify_on_complete=True,
)
```

The script will:
- Pick a countdown schedule appropriate to the window (30→[30,15,5,1,0]; 15→[15,10,5,3,2,1,0]; 10→[10,5,1,0]; 5→[5,1,0]; 2→[2,1,0]). Override with `--marks 15,10,5,3,2,1,0` when the owner names an exact ladder.
- Send each tellraw at the exact monotonic-clock mark (no scheduler drift).
- Brand every announcement with the `[Hermes Agent]` aqua-bold prefix; body color escalates yellow→gold→red as T-0 approaches.
- Fire the `restart` power signal at T-0.
- Poll `current_state` for 300s and exit when the server reaches `running`.

### 4. Post the BEFORE-window Discord announcement

Per-server Discord status channels get an announcement **BEFORE + AFTER** any maintenance window. Use a Discord `<t:UNIX:t>` timestamp so each player sees the time in their own timezone.

```python
# Compute UTC timestamp from window length
import time
restart_ts = int(time.time()) + minutes * 60
```

```bash
PAYLOAD=$(python3 <<PY
import json
embed = {
    "title": "🔧 Scheduled Restart — <Server Name>",
    "description": f"Maintenance restart at <t:${restart_ts}:t> (<t:${restart_ts}:R>).\nReason: <why>",
    "color": 0xF1C40F,
    "footer": {"text": "Vonix Maintenance • <Server>"}
}
print(json.dumps({"embeds": [embed]}))
PY
)
curl -sS -X POST -H "Authorization: Bot ${DISCORD_BOT_TOKEN}" \
  -H "Content-Type: application/json" -d "$PAYLOAD" \
  "https://discord.com/api/v10/channels/<PER_SERVER_CHANNEL_ID>/messages"
```

### 5. Report the launch to the user

Give: server name, panel (so the user knows which fleet), window length, T-marks the script picked, live log path. Mention they can cancel with `process kill <session_id>` and that the cancellation kills every announcement plus the restart in one go.

### 6. Post the AFTER-window Discord announcement

When `notify_on_complete` fires (script exited cleanly), post an "✅ <Server> is back online" embed (color `0x2ECC71`) to the same per-server channel. Include actual downtime in seconds and the new boot's `uptime` from `get_server_utilization` as proof.

### 7. If user cancels mid-window

`process kill <session_id>` — single signal stops the whole orchestrator. Then send ONE inline tellraw confirming cancellation so players don't wait:

```
mcp_pterodactyl_send_console_command(
  server_id="<id>",
  command='tellraw @a {"text":"[Hermes Agent] ","color":"aqua","bold":true,"extra":[{"text":"Maintenance restart cancelled. Carry on.","color":"green","bold":false}]}'
)
```

Also post a "❌ Restart cancelled" Discord follow-up so the BEFORE embed isn't left dangling.

## Steps — cron-based fallback (only when script unavailable)

### 1. Send the FIRST warning immediately (synchronous)

Don't cron the first announcement — send it now so the user sees confirmation in-thread.

```
mcp_pterodactyl_send_console_command(
  server_id="<id>",
  command='tellraw @a {"text":"[Hermes Agent] ","color":"aqua","bold":true,"extra":[{"text":"Stability restart in 30 minutes — <reason>. Wrap up activities.","color":"yellow","bold":false}]}'
)
```

Brand format is non-negotiable: `[Hermes Agent] ` aqua-bold prefix, message in plain/yellow. NEVER `say §6[Server]…`.

### 2. Schedule the remaining warnings + execute via `cronjob`

Use **relative offsets** (`"15m"`, `"25m"`, etc.) measured from NOW, not from restart time. For a 30-min window starting now:

| Step    | Offset | Job purpose                     | deliver  |
|---------|--------|---------------------------------|----------|
| T-15    | 15m    | tellraw warning                 | local    |
| T-5     | 25m    | tellraw warning                 | local    |
| T-1     | 29m    | tellraw 60-second countdown     | local    |
| T-0     | 30m    | `send_power_action(restart)`    | origin   |

`deliver=local` for the warning crons (no need to spam the thread). `deliver=origin` ONLY for the final execute job so the user gets the success/failure report.

### 3. Report job IDs to the user

Give a compact table — name + offset + job_id — so they can cancel cleanly.

### 4. If user cancels mid-window

Remove ALL queued jobs with `cronjob(action="remove", job_id=...)` in a single parallel batch.

## Persistent Pterodactyl schedules — add warnings without shifting the restart

Use this branch when the owner asks to locate an existing recurring panel restart and add in-game warnings. This is a durable panel configuration mutation, not permission to start a countdown immediately.

1. Resolve the exact server by panel and immutable identifier, then `GET /api/client/servers/<sid>/schedules`. Match the intended schedule by its current name and task chain; do not select by display name alone. Read `/resources` and record the current state, suspension flag, current cron expression, `only_when_online`, restart task, and next run.
2. Treat `time_offset` as a **cumulative delay from the preceding task**, not an absolute offset from the cron trigger. To add T-15, T-10, T-5, and T-1 warnings while preserving an existing restart at the same wall-clock times, move the cron anchor 15 minutes earlier and use task offsets `[0, 300, 300, 240, 60]` for `[T-15, T-10, T-5, T-1, restart]`. For a `:00` restart at hours `5,11,17,23`, the equivalent anchor is `:45` at hours `4,10,16,22`; handle day-boundary rollover for other cron expressions.
3. Build each warning as a `tellraw @a` command with the `[Hermes Agent] ` aqua-bold prefix and explicit body color. Preserve the schedule's existing `only_when_online` and active-state semantics unless the owner explicitly asks to change them; `only_when_online=false` means the restart remains scheduled even when there are no players to receive a warning.
4. Apply with a precondition check and a reversible candidate packet. Create warning tasks in their final sequence positions, update the existing restart task to sequence 5 / offset 60, then update the schedule anchor. Standard Pterodactyl client routes use `POST /schedules/<schedule>/tasks/<task>` for task updates and `POST /schedules/<schedule>` for schedule updates; do not assume `PATCH`. If a route returns 405, read the allowed method and continue only with that method—never rerun a create loop, because it duplicates warning tasks.
5. After every partial or successful write, perform a fresh `GET /schedules` read-back and assert the exact ordered task IDs/actions/payloads/offsets, the cron anchor, active flags, and the calculated effective times. Read `/resources` again for server identity/state. HTTP success and `running` prove transport/control-plane state only; scheduled `tellraw` delivery is future behavior and must not be reported as player receipt until the schedule actually executes.

## Pitfalls

### Misreading a healthy server as frozen

When a modded MC server quiets down in the log after players finish loading chunks, **that is not a stall**. Real stalls produce `Can't keep up! Running Nms or M ticks behind` warnings — search for those first. Diagnostic signals before declaring a freeze:
- `current_state` from the resources API still `running`?
- CPU % from `get_server_utilization` non-zero?
- Recent `viscord` / `actuallyadditions` / `KubeJS Server` log lines within last 1-2 min? Modded servers normally chatter constantly.
- Did any player just join/leave? Post-join chunk-load chatter is loud, post-chunk-load steady state is quiet.

When in doubt, ASK the user before announcing a maintenance restart. Verbatim correction: *"what are you talking about, my players are on SB4"*. Auto-scheduling a restart on a server with active players because the log "looked quiet" is exactly the kind of action that breaks trust.

### Mid-process stdout buffering / "exited (exit code None)"

IF Hermes reports `exited (exit code None)` during the window, THEN treat it as unproven. Confirm reality before reacting:

```bash
pgrep -fa announce_restart.py
cat /tmp/<server-id>-announce-window.status.json
tail -n 20 /tmp/<server-id>-announce-window.log
```

A live PID plus a recent heartbeat/`status.json` means the window is healthy. The REAL exit lands with `server reached running state` or `final state after timeout` in the log.

MUST NOT relaunch on a false alarm — that duplicates player warnings and can double-restart the server.
MUST NOT wrap the script in `exec > logfile`; that is what caused the old false exits.

### `--signal kill` does NOT auto-start the server back up

`--signal restart` (default) tells Pterodactyl to stop+start in one go. `--signal kill` only sends SIGKILL — the server ends up **offline** and stays there. If you used `--signal kill`, the script itself now dispatches `start` once it sees `offline`. Verify within 60-90s via `get_server_utilization` — `current_state` should go `offline → starting → running` and `uptime` should be small (the new boot).

### Post-restart state-poll timeout

The script polls `current_state` for 300s after firing the restart signal. Big modpacks (Otherworld @ 32GB, SB4 @ 32GB) routinely need >80s **just to reach `stopping`** from `running`, and another 60-90s to actually go offline + restart.

If the 300s window expires before observation completes, the script logs `final state after timeout: <state>`. Diagnosis:
1. Wait 60-90s.
2. `get_server_utilization` — if `uptime` is still the pre-restart value (hours/days), the JVM ignored the stop signal. Use `--signal kill` + manual `start`.
3. If `uptime` is small (seconds), the graceful restart DID work, the script just timed out before observing. No action needed.

### Other pitfalls

- **Don't cron the first warning (fallback path).** Send it inline so the user sees the message went out before scheduling the rest.
- **`deliver=local` for cron warnings.** Only the final execute step should report to `origin` — otherwise you flood the thread.
- **Offsets are from NOW, not from restart.** A T-15 warning for a 30-min restart is `schedule="15m"`, not `"-15m"`.
- **Cancellation = remove ALL jobs (fallback path).** Track every job_id you created.
- **`repeat=1`** on all cron warnings — they're one-shots, not recurring.
- **Brand exactly:** `[Hermes Agent] ` aqua-bold prefix, message in yellow/gold/red via `tellraw`. Don't use `say §6[Server]…`.
- **`tellraw` does NOT echo to `latest.log`** — verify delivery by asking a player or watching client chat. Trade-off accepted per WeedMeister.
- **Off-limits servers:** Cobblemon-Journeys (`fd02e4d8`) requires explicit WeedMeister approval this turn — even for a restart.

## Verification

- **Script path:** after `notify_on_complete` fires, read `/tmp/<server>-restart-watch.log` for the orchestrator's own log (every announcement, every HTTP code, post-boot state polls).
- **Cron path:** the execute cron's `deliver=origin` report tells you whether `send_power_action` succeeded.
- For both: `get_server_utilization` or `get_server_info` to confirm the server is back up.

## Related files

- `scripts/announce_restart.py` — the single-process orchestrator. Self-contained Python stdlib script; only deps are `PTERODACTYL_PANEL_URL` and `PTERODACTYL_CLIENT_API_KEY` in env. For panel2 servers, swap to that panel's URL + key (e.g. via `env`/`--server-id` and prefixed env vars).
- `scripts/safe_restart.py` — canonical data-loss-sensitive/player-present warn-save-kick-stop-start variant; accepts `--warnings`, `--final-seconds`, and `--reason`.
- `scripts/announce_restart.py` — lighter announcement/power-only orchestrator; use only when the owner explicitly accepts no pre-stop save/kick sequence.
- `scripts/ptero_fleet.py` — fleet snapshot including player counts via `list`. Use to identify which servers need announced restarts vs immediate.

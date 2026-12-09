# Stuck-on-stopping fleet pattern

`POST /power {"signal":"stop"}` and `{"signal":"restart"}` both return 204 *immediately* — the JVM has not exited yet. On a healthy server it transitions `running → stopping → offline → (if restart) starting → running` over ~10–30s.

**On many of our servers it just sits at `stopping` forever.**

## Confirmed servers (as of 2026-06-30)

Earlier sessions pegged this as "Otherworld + BMC5 only." The 2026-06-30 v1.1.0 deploy wave confirmed the pattern is wider:

| Server | SID | Panel | Symptom |
|---|---|---|---|
| Otherworld | `bbd71a5e` | servercheap | Stuck `stopping` >90s (origins-mod state dumps, possible custom shutdown hooks) |
| BMC5 | `58bc95ef` | kineticpanel | Stuck `stopping` >90s (scheduled-restart daily ~12:33 UTC crashes are this hitting watchdog) |
| FTB Architects | `9d78d4e1` | servercheap | Stuck `stopping` >90s (newly observed 2026-06-30; empty server, no players) |

Likely more across the fleet — none of the others were exercised in the same window. **Default assumption now: ANY restart in the deploy wave may stick, regardless of which server.**

## Root cause (varies, doesn't matter operationally)

- Mod-internal shutdown hooks that deadlock (most common — e.g. backup mods doing a final sync, origins-mod state writers, custom rank-sync flushes)
- `save-all flush` not finishing because a chunk save is wedged on a tick-thread
- Server-side hangs that ServerHangWatchdog would normally catch — but Watchdog is OFF during shutdown

You don't need to know which one. The workaround is the same.

## Workaround (mandatory for any restart on this fleet)

```
1. send `save-all flush`         (async write completion guarantee)
2. sleep 5–8s                     (let flush actually finish — DO NOT skip)
3. send `restart` signal          (POST /power {"signal":"restart"})
4. poll `current_state` every 15–30s
5. if still `stopping` after 90s → send `kill` signal
6. wait ~12s, re-poll. TWO normal outcomes (see next section).
7. poll until `current_state: running`.
```

### Post-kill recovery is NOT uniform — branch on state

After sending `kill`, Wings sometimes auto-recovers into the start phase and sometimes doesn't. **Always re-poll, never assume.** Two outcomes seen in the 2026-06-30 wave:

| Post-kill state | Meaning | Action |
|---|---|---|
| `starting` | Wings carried the original `restart` semantic forward — start half is already running. | Wait for `running`. Done. |
| `offline` | `kill` succeeded but Wings interpreted it as a terminal `stop`, not a `restart`. | Send `start` explicitly via `mcp_pterodactyl_send_power_action(sid, "start")`. Then wait for `running`. |

Linggango 2026-06-30 hit case 1 (kill → starting). Otherworld 2026-06-30 hit case 2 (kill → offline → needed explicit start). Both servers had been issued `restart`, not `stop`, before the kill — so the divergent outcome appears non-deterministic at the Wings level. Treat them both as expected.

**`kill` after `save-all flush` is SAFE** — no inflight chunk corruption because the flush completed before SIGTERM hit. The kill just bypasses the deadlocked shutdown hook.

**`kill` WITHOUT prior `save-all flush` risks the unsaved-window rollback** — same as a crash. See `references/minecraft-rollback-mitigation.md` for cadence.

## Where this is already codified

- `scripts/safe_restart.py` — handles the 90s timeout + kill fallback. Use this for jar-swap windows.
- `scripts/announce_restart.py` — handles the player-present 15-min countdown PLUS the 90s timeout + kill fallback. Use this when players are online.

If you have to do it manually (e.g. one-off ad-hoc restart, no script handy), the MCP-call sequence is:

```python
mcp_pterodactyl_send_console_command(sid, "save-all flush")
# wait 5-8s
mcp_pterodactyl_send_power_action(sid, "restart")
# poll mcp_pterodactyl_get_server_utilization every 15-30s
# if current_state still "stopping" after 90s:
mcp_pterodactyl_send_power_action(sid, "kill")
# wait, Wings recovers automatically
```

## Anti-patterns

- **`restart` and walk away.** Empty servers are the easiest victims because there's no player-feedback signal that "shutdown is hung"; you only notice when the next operation (jar list, console command, restart) returns `503 server is not running` or the dashboard shows it spinning indefinitely. Multiple deploys in this state will pile up "stopping" containers that never come back without intervention.
- **`stop` then `start` for jar swaps.** Use `restart` — it's atomic, doesn't leave you holding an `offline` server, and Wings handles the start half automatically after kill.
- **Bypassing `save-all flush`** because "the server was idle, no one was on." Players who logged off recently still have unflushed playerdata — saving costs nothing.
- **Re-issuing `restart` while already `stopping`.** The first restart's stop phase hasn't completed; the second one queues up and confuses Wings. Send `kill` instead.

## Smell test before any fleet-wide restart wave

> "If I issued this `restart` to N servers and walked away, would the deploy still be done in 10 minutes?"

For this fleet, the answer is no — at least 1–2 will stick. Build the kill-fallback into the deploy script before dispatching the wave.

## Real session — 2026-06-30 v1.1.0 deploy wave

| Server | First action | Result | Recovery |
|---|---|---|---|
| FTB Architects | `restart` after upload | stuck `stopping` >90s | `kill` → Wings auto-recovered (state went `starting` → `running` in ~3 min) |
| BMC5 | `restart` after upload | stuck `stopping` >90s | `kill` → Wings auto-recovered (state went `starting` → `running` in ~3 min) |
| Linggango | announced restart at T+0 | stuck `stopping` >90s | `kill` → went `starting` (case 1, auto-recover) |
| Otherworld | announced restart at T+0 | stuck `stopping` >90s | `kill` → went `offline` (case 2) → explicit `start` → `running` |
| Sunlit Cobblemon | announced restart at T+0 | clean graceful shutdown | none — fell through, just `restart` |
| Stone Block 4 | announced restart at T+0 | clean graceful shutdown | none — fell through, just `restart` |

4 of 6 stuck. 1 of those 4 required the explicit `start` fallback after `kill`. The "Wings always auto-recovers after kill" assumption is wrong — see "Post-kill recovery is NOT uniform" above.

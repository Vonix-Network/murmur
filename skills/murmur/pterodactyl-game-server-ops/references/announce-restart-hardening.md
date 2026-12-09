# announce_restart.py — hardening pass (2026-06-30)

This document captures the hardening lessons learned during the
VG v1.1.0 → v1.1.2 + DragonGuard v1.0.1 fleet rollouts on 2026-06-30.
Both got embedded into the script; kept here for context on WHY.

## Baseline behavior (pre-hardening)

Script contract: single subprocess orchestrates a full maintenance
window (T-N countdown → tellraw at each mark → power-restart → poll
until running). Reads `PTERODACTYL_PANEL_URL` +
`PTERODACTYL_CLIENT_API_KEY` from process env. One PID = one kill
switch, one log = one source of truth.

## Hardening added

### 1. `--stuck-stop-secs` autonomous watchdog (default 120)

Problem: `power-restart` occasionally leaves the server hung in
`stopping` state — the JVM's shutdown hook stalls on a mod's save
flush or a deadlocked worker thread. Prior behavior: script waits
`polling state for 300s` and gives up. Operator has to manually
`kill` + `start`.

Fix: if the state stays in `stopping` for `--stuck-stop-secs`
seconds after the power-restart dispatch, the script itself
dispatches `power-kill`, sleeps briefly, then dispatches `start`.

Default 120s is right for most modpacks. Berk (100+ mods) needs
`--stuck-stop-secs 180`. Set higher if the modpack has known slow
shutdown behavior (SavedData writes on huge worlds, dimension unload
hooks, etc.).

Verified 2026-06-30: Otherworld and Linggango both auto-recovered via
this watchdog during the v1.1.1 rollout. Log line to look for:

    stuck in stopping for >= 120s — dispatching kill

### 2. Socket-error catchall in `request()`

Problem: on 2026-06-30 during the Sunlit T-1 tellraw, the panel API
call raised `TimeoutError: The read operation timed out` from
`ssl.py`'s `recv_into`. This is a bare `OSError` subclass, not
`urllib.error.URLError`, so the existing try/except missed it. The
entire countdown script crashed with a traceback; T-1 tellraw and
T-0 restart never fired.

Fix: catch `(TimeoutError, OSError)` as a soft failure returning
`(-1, "socket-error: ...")` and let the countdown loop continue. Also
added a bare `Exception` last-resort catchall for any transport bug
that escapes the specific handlers. Callers that get `code <= 0`
know the send failed; the next mark's retry usually succeeds.

Pattern:

```python
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", errors="replace")
except urllib.error.HTTPError as e:
    return e.code, e.read().decode("utf-8", errors="replace")
except urllib.error.URLError as e:
    return -1, str(e)
except (TimeoutError, OSError) as e:
    # Read-side timeouts escape URLError. Soft failure.
    return -1, f"socket-error: {e}"
except Exception as e:  # pylint: disable=broad-except
    return -1, f"unexpected-error: {type(e).__name__}: {e}"
```

A single failed tellraw is not worth crashing the whole window.

## Panel-selection: use the mux, not env swapping

The old workaround for panel2 (kineticpanel) servers was to inject
the panel2 URL + key inline via a Python YAML reader before invoking
the script:

```bash
# DON'T DO THIS ANYMORE (fragile, secret-adjacent):
PANEL_URL=$(python3 -c "import yaml; ...")
PANEL_KEY=$(python3 -c "import yaml; ...")
env -i HOME=$HOME PATH=... \
    PTERODACTYL_PANEL_URL="$PANEL_URL" \
    PTERODACTYL_CLIENT_API_KEY="$PANEL_KEY" \
    announce_restart.py --server-id 58bc95ef ...
```

Now that the pterodactyl-mux MCP handles multi-panel routing at the
MCP layer, the recommended pattern for BMC5 (or any panel2 server)
during a maintenance window is:

1. Send tellraws via `mcp_pterodactyl_mux_send_console_command` from
   the main thread (the mux auto-routes).
2. Dispatch power actions via `mcp_pterodactyl_mux_send_power_action`.
3. Schedule the countdown ticks via Hermes cron with `deliver: local`,
   or drive them inline with `sleep` between tool calls.

`announce_restart.py` itself will grow a mux-aware panel selector in
a future pass; for now it targets whatever `PTERODACTYL_PANEL_URL`
resolves to, i.e. panel1.

See `references/multi-panel-mcp-multiplexer.md` for the mux design.

## Pitfalls

- **Watch-pattern echoes are stale on the next turn.** When Hermes's
  background-process watch fires on `Done (` or `DragonGuard`, the
  same match may re-notify on subsequent turns as more lines match.
  If you already handled the event, respond briefly ("stale echo,
  already handled") and continue. Don't re-verify the same thing.
- **`polling state for 300s` overlap with `--stuck-stop-secs`.** The
  watchdog runs inside the polling loop, not after it. If the poll
  timeout expires while the server is still in `stopping`, the
  watchdog IS what recovers — don't reduce the poll timeout below
  `stuck-stop-secs` or the watchdog won't get its chance.
- **`polling state` reports `running` instantly on power-restart
  before the old JVM has actually stopped.** The panel's initial
  state read races the restart dispatch. Trust `uptime` (ms since
  JVM start) more than `current_state` for the first 30s.

# `announce_restart.py` resilience patterns

The countdown script at `scripts/announce_restart.py` runs as a background
process for the full 15-minute window. A single unhandled network blip
during state polling or a tellraw HTTP call must NOT abort the loop —
players downstream of the failed mark get no warning, the restart power
signal never dispatches, and the operator has to manually drive the rest
of the cadence from chat.

## The crash that motivated this reference

VonixGuardian 1.1.1 rollout (2026-06-30, ~21:25 UTC). Four Vonix MC
servers were running their 15-minute announce countdowns in parallel.
Sunlit Cobblemon's process crashed at T-1 inside the tellraw call with:

```
File "/usr/local/share/uv/python/.../ssl.py", line 1326, in recv_into
    return self.read(nbytes, buffer)
File "/usr/local/share/uv/python/.../ssl.py", line 1178, in read
    return self._sslobj.read(len, buffer)
TimeoutError: The read operation timed out
```

The `request()` helper was wrapped in `try/except urllib.error.URLError`
but the actual exception was a bare `TimeoutError` raised from the SSL
recv at the socket layer — it escapes `URLError` entirely. T-1 didn't
deliver. T-0 didn't deliver. The restart power signal never fired.
Manually had to drive T-1, T-0, save-all flush, power-restart via MCP
from the main thread.

## The patch

Catch the broader hierarchy under the same code path as `URLError`. All
non-HTTP failures normalize to `(-1, "...")` and the caller treats
`code <= 0` as a soft failure that should not abort the countdown:

```python
def request(method, path, body):
    # ... (build req) ...
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as e:
        return -1, str(e)
    except (TimeoutError, OSError) as e:
        # Read-side timeouts (e.g. ssl.read) escape URLError.
        return -1, f"socket-error: {e}"
    except Exception as e:  # pylint: disable=broad-except
        # Last-resort safety net: keep the announce loop alive on
        # unexpected transport errors.
        return -1, f"unexpected-error: {type(e).__name__}: {e}"
```

Already applied to `scripts/announce_restart.py` (2026-06-30 session).

## Verification

After patching, smoke-test by temporarily blackholing the panel domain
(or just reading the `--help` to confirm the script still parses):

```bash
python3 ~/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/announce_restart.py --help
```

Real-world verification was the next-wave fleet redeploy: Linggango and
Otherworld both hit the `--stuck-stop-secs 120` watchdog autonomously
during the v1.1.1 → v1.1.2 dialect-fix run; no manual intervention,
both auto-recovered to `running`.

## The stuck-stop watchdog (companion feature)

The `--stuck-stop-secs N` flag (default 120) was added in the same
session. When a `restart` signal hangs in `stopping` for >= N seconds,
the script auto-dispatches `kill` and then polls until the server
returns to `running`. Tuned higher for heavyweight modpacks:

| Modpack scale | `--stuck-stop-secs` |
|---|---|
| Vanilla / small (< 30 mods) | default 120 |
| Vonix VG fleet (forge/neoforge, ~30 mods + audit engine) | 120 |
| Vonix Isle of Berk (100+ mods, dragon AI, heavy world save) | 180 |
| Better MC 5 (very large NeoForge modpack) | 180 |

If you're not sure, start at 120 and watch for `stuck in stopping for
>= 120s — dispatching kill` log entries. If that line fires every
single restart (suggesting the modpack legitimately needs more time to
flush its world save), bump the value for that server.

## Pitfall: stale Hermes background-process notifications

Hermes' background-process completion notifications can fire on stale
watch patterns or process exits after the work has already been driven
manually. When a notification arrives referencing an announce_restart
log that you ALREADY drove past via MCP, do not retry the deploy steps —
verify current server state via `mcp_pterodactyl{,2}_get_server_utilization`
and read the actual `latest.log` for VG/DG online before assuming the
script's last reported state is current.

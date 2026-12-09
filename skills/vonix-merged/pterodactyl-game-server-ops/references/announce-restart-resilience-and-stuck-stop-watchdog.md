# `announce_restart.py` resilience patches (2026-06-30)

Two failure modes hit the script during the VonixGuardian fleet rollout.
Both are now fixed in-tree. Future agents should know about both because
they shape how to reason about a countdown that "looks running but didn't
deliver."

## Failure mode 1 — read-side socket timeouts crash the countdown

**Symptom:** the script silently exits mid-countdown with a Python
traceback like:

```
File ".../ssl.py", line 1326, in recv_into
    return self.read(nbytes, buffer)
TimeoutError: The read operation timed out
```

**Root cause:** `urllib.request.urlopen(req, timeout=30)` controls only the
connect timeout; a slow read on the SSL socket layer raises a bare
`TimeoutError` / `OSError` that escapes both `urllib.error.HTTPError` AND
`urllib.error.URLError`. The original `request()` helper only caught those
two, so any post-connect read stall killed the whole script.

**Fix (already applied 2026-06-30):** broaden the except chain in
`request()`:

```python
except (TimeoutError, OSError) as e:
    return -1, f"socket-error: {e}"
except Exception as e:  # pylint: disable=broad-except
    return -1, f"unexpected-error: {type(e).__name__}: {e}"
```

Both return `code=-1` so the caller treats it as a soft failure. The
next countdown mark retries; `state()` polling falls back gracefully.

**Operator implication:** if a countdown log shows `socket-error: ...`
or `unexpected-error: ...` between marks, the script is still alive and
will deliver the next mark on schedule. Don't kill it and re-launch —
you'll double the announce stream to players.

## Failure mode 2 — graceful-stop hang on heavy modpacks

**Symptom:** after `power-restart` dispatches, the server enters
`stopping` state and stays there forever. Pterodactyl's panel times out
after several minutes; the world is on disk but the JVM is wedged on a
save-flush, a deadlock-on-shutdown, or a chunk-region writer.

**Fix (already applied 2026-06-30):** the script now ships a
`--stuck-stop-secs N` flag (default 120). After `power-restart` dispatch,
it polls `current_state`. If the server is still in `stopping` for `N`
seconds, it dispatches `power kill` autonomously, sleeps briefly, and
re-issues `power start`. The recovery is logged as:

```
[HH:MM:SS] stuck in stopping for >= 120s — dispatching kill
[HH:MM:SS] power-kill HTTP 204
[HH:MM:SS] state: starting
```

**Tuning:** raise the threshold for big modpacks. Berk (100+ mods, 1.18.2,
forge) needed `--stuck-stop-secs 180`. Stone Block 4 (vanilla-ish 1.21.1
neoforge) was fine on the default 120. Rule of thumb: 30s per major
content/world-gen mod + 30s baseline, rounded up to the nearest minute.

**Operator implication:** the script no longer needs manual `kill` +
`start` intervention for the common stopping-hang case. When you're
running a fleet of countdowns in parallel, just set
`--stuck-stop-secs` once per call and don't watch the procs — the
notifications will tell you `state: running` either way.

## Failure mode 3 — VG-style "boot succeeded but the audit engine didn't"

This isn't an `announce_restart.py` bug, but it bites operators who
declare a deploy green based on `state: running` alone. After the script
hits `server reached running state` you still need to grep the actual
log for:

```
"<ModName> online"     == 1
"Failed to boot"       == 0
"SQLSyntaxError"       == 0
"Failed to get driver" == 0
```

per mod that's expected to come online. The `state: running` poll only
tells you the JVM is up and Minecraft itself is serving connections; a
mod that fail-boots silently degrades the audit/admin surface but
doesn't crash the server. Always re-fetch `/logs/latest.log` and
verification-grep before posting a green Discord embed.

## Combined recipe (fleet rollout)

```bash
# Per server, parallelisable:
set -a; . /root/.hermes/.env; set +a
/root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/announce_restart.py \
    --server-id <sid> \
    --minutes 15 \
    --reason "<mod> v<X.Y.Z>" \
    --stuck-stop-secs 180 \
    2>&1 | tee /tmp/restart-<short-name>.log &

# After T-0 + 2 min: re-fetch each server's log and grep:
#   "<ModName> online"     == 1   (success)
#   "Failed to boot"       == 0
# Per-cell verification per the canonical Vonix mod build workflow
# (see skill: vonix-mod-build-workflow §"Deploy phase").
```

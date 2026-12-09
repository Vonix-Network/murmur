# `announce_restart.py` failure modes & autonomous recovery

The bundled `scripts/announce_restart.py` is the canonical countdown-and-restart runner for populated servers (T-15 / T-10 / T-5 / T-1 / T-0 tellraw cadence then `power restart`). Two real production failure modes have shown up; both have explicit defenses now and you should understand both before relying on the script for unattended fleet rollouts.

## Failure mode 1 — read-side socket timeout escapes `urllib` error classes

**Symptom:** the script crashes mid-countdown with an unhandled `TimeoutError` from `ssl.SSLSocket.recv_into` after several minutes of clean operation. The countdown was firing T-15, T-10, T-5 correctly, then T-1's tellraw call hits a read-side TCP/SSL timeout and the script exits with a Python traceback. T-0 never fires. The restart never dispatches. Players got T-5 warning ~4 min ago and now there's silence.

**Root cause:** `urllib.request.urlopen(req, timeout=30)` sets a transport timeout, but read-side timeouts (the panel takes too long to flush the HTTP response body) raise a bare `socket.timeout` / `TimeoutError` that escapes the existing `urllib.error.HTTPError` and `urllib.error.URLError` catch arms. Pterodactyl panel WAFs / shared-host network paths to `usXX.thegamehosting.com:8080` are occasionally slow.

**Fix (already shipped):** the script's `request()` function catches `(TimeoutError, OSError)` and a last-resort `Exception` net, both returning `code=-1` so the countdown loop continues. A single failed mark must not abort the whole restart. Verify on the live script: `grep -A 5 "TimeoutError, OSError" scripts/announce_restart.py`.

**Manual recovery if it ever crashes again:**

1. Identify how far the countdown got from the log file (`/tmp/restart-<tag>.log`).
2. Re-send any missed marks via direct MCP `send_console_command` (skip the broken HTTP path).
3. At T-0 time, send the final tellraw + `save-all flush` + `power restart` manually via the MCP tools.

This is exactly what happened with Sunlit on 2026-06-30 mid-fleet rollout — script crashed at T-1 due to ssl.read timeout, T-0 + restart was fired by hand via the MCP path while the other four countdowns continued unaffected.

## Failure mode 2 — server stuck in `stopping` after `power restart` dispatched

**Symptom:** the post-restart state poll loop sees `state: stopping` for >2 minutes; the JVM is in some shutdown hook and not exiting. The script would historically just keep polling indefinitely until its 300s budget ran out, returning `<HTTP timeout>` and leaving the server dead.

**Fix (already shipped):** `--stuck-stop-secs N` flag (default 120). When the state poll has seen `stopping` for N seconds, the script auto-dispatches `power kill`, sleeps briefly, then `power start`, and resumes state polling. Verified working autonomously on Otherworld + Linggango 2026-06-30 — both went `stopping (>120s) → kill → start → running` with zero operator intervention.

**Tuning notes:**

- Default 120s is conservative; you can lower to 60-90s for faster fleet rollouts if you know the modpack.
- Forge 1.18.2 + LuckPerms-MySQL has historically been the worst case (slow LP shutdown flushing audit-log to MySQL). 120s catches most cases.
- The watchdog does NOT fire on normal restart (the script just sees `stopping → starting → running` and never trips the timer). It only fires when stopping stretches past the threshold.

## Failure mode 3 — modpack boot hang (POST-recovery)

**Symptom:** server is in `running` per panel utilization, but uptime is high (5-10+ min) and `cpu_absolute` is near zero. The JVM is stuck in some early-init code path that's not crashing but not progressing. The mod log file's last timestamp is several minutes old.

**The script does NOT auto-recover this** — it can't, because the panel reports the JVM is healthy. The script's job ends at `state: running`. Boot hangs are a separate operator concern.

**Detection (when verifying after a script run):**

```
mcp_pterodactyl_get_server_utilization → uptime_ms / 1000 = uptime_secs
if uptime_secs > 240 and cpu_absolute < 5 and state == "running":
    likely_hung = True
```

**Recovery:** `power kill` → wait 12 s → `power start`. Linggango did this on 2026-06-30 — modpack hung at FML init for ~11 min, manual kill+start recovered it cleanly. This is normal for large 100+ mod packs and not a bug in DragonGuard / VG / whatever was just deployed; it's a known Forge/cold-cache failure shape.

## Multi-panel limitation — script is single-panel only

The script reads `PTERODACTYL_PANEL_URL` + `PTERODACTYL_CLIENT_API_KEY` from the process env (or `.env` file). On servercheap these are the panel1 creds. **panel2 (kineticpanel for BMC5) credentials live in `~/.hermes/config.yaml mcp_servers.pterodactyl2.env` as `${PTERODACTYL2_*}` placeholders** that Hermes resolves only when MCP starts — they are NOT in `.env`.

**Consequence:** running `announce_restart.py --server-id 58bc95ef` (BMC5) hits HTTP 401 because the auth header carries panel1's key. Workarounds in order of preference:

1. **MCP-driven countdown:** post T-15 manually via `mcp_pterodactyl2_send_console_command` for the tellraw, then schedule T-10 / T-5 / T-1 / T-0+restart as four `cronjob action=create` one-shots that each call the MCP tool at fire-time. Works today, no .env changes. See 2026-06-30 BMC5 deploy for the worked recipe.
2. **Add panel2 keys to `.env`** as `PTERODACTYL2_PANEL_URL` and `PTERODACTYL2_CLIENT_API_KEY` AND patch `announce_restart.py` to read alternate panel creds based on a `--panel` flag. Requires script change; flagged but not done.

For one-off BMC5 ops, path 1 is fine. For routine BMC5 inclusion in fleet rollouts, path 2 is the proper fix.

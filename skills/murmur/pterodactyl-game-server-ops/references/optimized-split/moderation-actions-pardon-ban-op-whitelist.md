# Moderation actions: pardon / ban / op / whitelist

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

### Always verify the player name against the live server file BEFORE issuing the command

Usernames are easy to mishear, misspell, or type wrong (TC_Shanks vs **TC_Shankz**, Crit1st vs **Chip1st**, common z↔s and 1↔l swaps). The Minecraft server's own JSON files are the canonical source of truth for **who is currently in what state**:

| File | Read with | What's authoritative |
|---|---|---|
| `/banned-players.json` | `mcp_pterodactyl_read_file` | Banned player UUIDs + names, ban source, ban reason, expiry |
| `/banned-ips.json` | same | Banned IPs |
| `/whitelist.json` | same | Whitelisted players |
| `/ops.json` | same | Operators + permission level |

**Pattern for any pardon/unban/whitelist-remove/deop request:**

1. Read the relevant JSON file BEFORE issuing the console command.
2. Confirm the exact spelling (and UUID if multiple similar names exist).
3. If the user-provided name doesn't match, surface the discrepancy and confirm — do not silently "correct" the name without telling the operator.
4. Issue the console command with the verified spelling.
5. After ~3s, re-read the JSON file to verify the player no longer appears (pardon/whitelist-remove) or now appears (ban/whitelist-add).

The JSON files update within ~1-2 seconds of the console command. They are the only delivery confirmation for console actions that don't echo to `latest.log` in a verifiable way (vanilla `pardon` does echo, but `tellraw`-only mod commands may not — checking the JSON works for either).

Example (TC_Shankz unban, Isle of Berk 2026-06-28):
```python
# 1. Read banned-players.json — user said "TC_Shanks" but file shows "TC_Shankz"
# 2. Confirm with operator OR proceed with the verified spelling from the file
# 3. send_console_command(server_id="a0b7f085", command="pardon TC_Shankz")
# 4. read_file("/banned-players.json") again → confirm entry is gone
```

### Timed bans without EssentialsX/tempban — edit `banned-players.json` `expires` directly

**Vanilla Minecraft's `banned-players.json` natively supports timed bans via the `expires` field**, even though vanilla `/ban` does NOT expose a duration argument. The server auto-expires entries on the listed timestamp at load. This means you can convert an existing `forever` ban to a timed ban WITHOUT installing EssentialsX, plugins, or a tempban mod — useful on remote servers we can't directly drive (e.g. BMC5 on the other VPS) where the operator can edit the file but isn't installing new mods.

File shape:
```json
[
  {
    "uuid": "<player-uuid>",
    "name": "<player-name>",
    "created": "2026-06-29 22:02:38 +0000",
    "source": "Server",
    "expires": "2026-07-06 22:02:38 +0000",
    "reason": "1 Week disrespect"
  }
]
```

Format is `YYYY-MM-DD HH:MM:SS +0000` (space-separated, UTC offset). Same shape as `created`. `forever` means permanent; any valid timestamp = timed.

**⚠️ Critical pitfall — never edit `banned-players.json` while the server is RUNNING.** The JVM holds the ban list in memory and flushes it back to disk on shutdown / `/reload` / `/save-all`, **overwriting your file edit**. Symptom: file looks right after edit, server runs for hours, operator restarts later, `expires` is back to `"forever"`. The fix never landed.

Two safe paths:

1. **Edit while stopped** (preferred): stop server → edit `banned-players.json` → start server. Entries load with the new expiry and auto-clear at the timestamp.
2. **Console-only with plugin**: if the server actually has EssentialsX, run `/tempban <name> 7d <reason>` — plugin owns the duration. Vanilla `/ban <name> <date> <reason>` does NOT accept a date arg — it just folds the date into the reason string.

**Verification after restart**: `/banlist` should show both entries with their new expiries, or re-read the JSON via Pterodactyl `read_file` and confirm the timestamps held.

When the operator says "unban X in 1 week" on a server where we don't have console access (remote VPS), this is the deliverable: hand them the exact JSON-shape replacement strings + the "stop server first" warning, since the alternative (a `cronjob` firing `pardon` later) requires console reachability we don't have.

### Scheduled moderation actions (pardon at a future time)

Common request shape: "announce the ban now, unban at 7:54pm EDT tomorrow." Two distinct deliverables, do NOT collapse them:
  date -u -d '2026-06-28 23:54:00 UTC' +%s   # use after TZ conversion
  # Or convert from NY directly:
  TZ=America/New_York date -d '2026-06-28 19:54:00' +%s
  ```
- **Action (later):** A one-shot `cronjob` scheduled for the same UTC instant. Use `cronjob action=create` with an ISO timestamp in UTC — Hermes' scheduler is UTC-internal, so always pass the converted UTC time, never the local wall time directly.

**Cron-prompt pattern for moderation actions.** Two flavours — choose by branching needs:

**Flavour A — `no_agent=true` script-only (PREFERRED for simple pardon/ban/whitelist).** WeedMeister's standing preference: save tokens with deterministic ops. Zero LLM cost per run. Use when the action is a single console command + a single JSON-file verification with no conditional branching.

```bash
# ~/.hermes/scripts/<sid>_<player>_pardon.sh — silent on success, loud on failure
#!/bin/bash
set -euo pipefail
set -a; . /root/.hermes/.env; set +a
: "${PTERODACTYL_PANEL_URL:?}"; : "${PTERODACTYL_CLIENT_API_KEY:?}"
SID="a0b7f085"; PLAYER="TC_Shankz"
BASE="${PTERODACTYL_PANEL_URL%/}/api/client/servers/${SID}"
AUTH=*** Bearer ${PTERODACTYL_CLIENT_API_KEY}"
STATE=$(curl -sS -H "$AUTH" -H "Accept: application/json" "${BASE}/resources" \
        | python3 -c "import sys,json;print(json.load(sys.stdin)['attributes']['current_state'])")
[ "$STATE" = "running" ] || { echo "[FAIL] state=$STATE"; exit 2; }
HTTP=$(curl -sS -o /dev/null -w "%{http_code}" -X POST \
       -H "$AUTH" -H "Content-Type: application/json" -H "Accept: application/json" \
       -d "{\"command\":\"pardon ${PLAYER}\"}" "${BASE}/command")
[ "$HTTP" = "204" ] || { echo "[FAIL] pardon HTTP=$HTTP"; exit 3; }
sleep 3
BANS=$(curl -sS -G -H "$AUTH" -H "Accept: application/json" \
       --data-urlencode "file=/banned-players.json" "${BASE}/files/contents")
echo "$BANS" | grep -q "\"name\": \"${PLAYER}\"" \
  && { echo "[FAIL] still banned"; echo "$BANS"; exit 4; }
exit 0  # silent success
```

Then:
```python
cronjob action="create" no_agent=True script="<sid>_<player>_pardon.sh" \
        schedule="2026-06-28T23:54:00" repeat=1 deliver="origin"
```

The `no_agent=true` cron treats empty stdout as silent (no delivery) and non-zero exit / non-empty stdout as a failure ping. That matches the moderation watchdog shape perfectly: succeed quietly, scream when broken.

**Flavour B — agent-driven (use when branching/reasoning is required).** E.g. \"pardon if they appealed via Discord, otherwise extend ban,\" or multi-step with conditional follow-up. Pay the tokens for the flexibility.

Cron prompt:
```
1. Call mcp_pterodactyl_get_server_utilization for server_id="<sid>".
   If current_state != "running", abort and report.
2. Call mcp_pterodactyl_send_console_command with the action
   (e.g. "pardon <Verified_Name>").
3. Wait ~3 seconds, then mcp_pterodactyl_read_file the relevant JSON
   (banned-players.json / whitelist.json / ops.json) to verify the change.
4. Report: command sent (yes/no), verification result, file contents.
```

Leave `enabled_toolsets` UNSET on agent-driven moderation crons — the Pterodactyl MCP tools are not part of any single toolset bundle and a restrictive list will strip them. The default toolset includes the MCP tools.

### Cross-server moderation audit (cheap, high signal)

When handling a moderation action on one server (pardon, ban, op, whitelist), proactively check `/banned-players.json` (or the relevant JSON) on **every server in the fleet** before reporting back. One `read_file` per server, ~7 calls total for the Vonix mesh, surfaces:

- **Smurf accounts / repeat offenders** banned on multiple servers under the same or similar names.
- **Cross-server ban consistency** — if a player is banned on Berk for griefing but unbanned on Sunlit, the operator probably wants to know before issuing the pardon.
- **OFF-LIMITS servers** are excluded from the sweep (e.g. `fd02e4d8` Cobblemon-Journeys per WeedMeister) — call out the skip explicitly in the report rather than silently omitting.

Output as a compact table (server / banned? / one-line note). Lead with the affected server, then list the others. Verified 2026-06-28: TC_Shankz unban on Berk → swept all 6 accessible servers, confirmed clean elsewhere → reported with explicit \"Cobblemon-Journeys not checked unless authorized.\"

**Default deliver** to the same chat (`deliver` omitted) so the operator sees the verification report when it runs.

### Discord moderation embed pattern (post-now)

Direct Discord REST API call (faster than going through `send_message` for embeds — gives full control over fields, color, footer, timestamp fields):

```bash
# Read DISCORD_BOT_TOKEN from environment — service loads it from .env.
# NEVER cat the .env file; the env var is already exported in agent / cron context.
PAYLOAD=$(python3 <<'PY'
import json
embed = {
    "title": "⚖️ Moderation Notice — <Server>",
    "description": "**<Player>** has been **banned** for ...",
    "color": 0xE74C3C,         # red for ban, 0x2ECC71 green for unban
    "fields": [
        {"name": "Offense", "value": "...", "inline": False},
        {"name": "Server", "value": "...", "inline": True},
        {"name": "Status", "value": "🔒 Banned", "inline": True},
        {"name": "Unban Scheduled", "value": f"<t:{UNIX_TS}:F> (<t:{UNIX_TS}:R>)", "inline": False}
    ],
    "footer": {"text": "Vonix Moderation • <Server>"}
}
print(json.dumps({"embeds": [embed]}))
PY
)
curl -sS -X POST -H "Authorization: Bot ${DISCORD_BOT_TOKEN}" \
  -H "Content-Type: application/json" -d "$PAYLOAD" \
  "https://discord.com/api/v10/channels/<CHANNEL_ID>/messages"
```

Color conventions (Vonix house style):
- 🔴 `0xE74C3C` — ban / strike / warning
- 🟢 `0x2ECC71` — unban / pardon / approval
- 🟡 `0xF1C40F` — maintenance / warning notice
- 🔵 `0x3498DB` — info / status update
- 🟠 `0xE67E22` — escalation / appeal

### Pitfall: "announce X tomorrow" is ambiguous

When the operator says "announce X at <future_time>," the default reading should be **"post the announcement NOW that includes the future time as a Discord dynamic timestamp."** The alternate reading ("schedule the announcement to post at that future time") is rarely what's wanted for moderation — players need to see the notice immediately, with the future action time shown live. If genuinely ambiguous, restate the literal request before acting:

> "I'll post the embed now announcing the ban + scheduled unban time (7:54pm EDT), and queue the actual `pardon` command for that time. Confirm?"

The two deliverables (post NOW, action LATER) are nearly always paired in moderation requests — don't conflate them into a single scheduled job.

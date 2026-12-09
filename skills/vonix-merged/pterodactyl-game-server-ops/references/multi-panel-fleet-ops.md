# Multi-Panel Fleet Ops (mcp_pterodactyl_* vs mcp_pterodactyl2_*)

Vonix now runs game servers across **two** Pterodactyl panels, each exposed to Hermes via its own MCP prefix. This reference documents the discipline for choosing the right prefix, sweeping both panels in parallel, and avoiding the cross-panel server-id collision pitfall.

## Panel ↔ MCP-prefix decision table

| Panel | URL | MCP tool prefix | Servers (canonical set) |
|---|---|---|---|
| **servercheap** (main Vonix fleet) | `panel.thegamehosting.com` | `mcp_pterodactyl_*` | Sunlit Cobblemon, FTB Architect's Exodus, Otherworld, Linggango, Stone Block 4, Isle of Berk, Protocol Zero, Cobblemon-Journeys (off-limits), etc. |
| **kineticpanel** (Better MC fleet) | `kineticpanel.net` | `mcp_pterodactyl2_*` | Better MC 5 (`58bc95ef`) |

**Decision flow for any operation on a named server:**

1. If the user names a server you've operated on this session → use the prefix you used before. Don't re-discover.
2. If unsure → **sweep both panels in parallel** (see "Mass lookup" below) and grep for the name.
3. If the user gives only an 8-char server_id and no name → **also sweep both**, because the id namespace is NOT globally unique (see pitfall).
4. Never call `mcp_pterodactyl_get_server_info` with a server_id from panel2 — wrong tool, wrong panel, wrong answer. The call may return 404, or worse, return a different unrelated server that happens to share the prefix.

## Mass-lookup recipe: fleet status across both panels

"Show me utilization across the whole fleet" = parallel `list_servers` on both prefixes, then per-server `get_server_utilization` in batched parallel.

```
# Step 1: list both fleets in parallel (one assistant turn, two tool calls)
mcp_pterodactyl_list_servers()
mcp_pterodactyl2_list_servers()

# Step 2: for each (panel, sid) pair, get_server_utilization in parallel.
# In one assistant turn batch up to ~8-10 calls:
mcp_pterodactyl_get_server_utilization(server_id=sid1)
mcp_pterodactyl_get_server_utilization(server_id=sid2)
...
mcp_pterodactyl2_get_server_utilization(server_id=panel2_sid)

# Step 3: compose the result table. Group by panel; lead with worst offender.
```

For richer per-server info (player count via `list`, MC version, mod count), `scripts/ptero_fleet.py` does this for panel1; clone the pattern for panel2 by re-pointing the env vars at the panel2 URL+key.

## Mass-action recipes

### Fleet-wide console-command broadcast ("say <msg> to every server")

When the user asks to broadcast a notice across the entire fleet (e.g. "let everyone know the network is going into a global maintenance"):

1. `list_servers` on BOTH prefixes (parallel).
2. Filter out OFF-LIMITS servers (`fd02e4d8` Cobblemon-Journeys on panel1, unless WeedMeister authorizes this turn).
3. For each remaining server, `send_console_command` with the branded `tellraw` payload — batched in parallel up to ~8 at a time.
4. Use the `[Hermes Agent]` aqua-bold prefix per the standing brand rule. Never `say §6[Server]…`.

### Announced restart across a mixed-panel set

If the user wants "restart all 1.20.1 Forge servers" and that set spans both panels:

1. Identify the set via `list_servers` on both (look at egg/loader info if exposed, else cross-reference against a known map).
2. Launch one `announce_restart.py` instance per server with `background=True, notify_on_complete=True`. The script doesn't currently know about multiple panels — for panel2 servers, override env via a wrapper:
   ```
   PTERODACTYL_PANEL_URL=https://kineticpanel.net \
   PTERODACTYL_CLIENT_API_KEY=<panel2_key> \
   /root/.hermes/skills/.../scripts/announce_restart.py --server-id 58bc95ef --minutes 15 --reason "..."
   ```
   (If the panel2 key isn't yet in `/root/.hermes/.env`, fall back to a one-off cron pattern or ask the user to provision it.)
3. Track each `session_id` returned by the background launch; report a table to the user.
4. On cancellation, kill all sessions in parallel.

### Cross-panel moderation audit

When pardoning/banning on one server, the cross-server sweep described in main SKILL.md ("Cross-server moderation audit") should also include panel2 servers. Single `mcp_pterodactyl2_read_file(server_id=58bc95ef, file="/banned-players.json")` extra call. Surface the panel2 result alongside the panel1 table — note `[panel2]` in the row.

## Pitfalls

### Server-id namespace is NOT globally unique across panels

Pterodactyl mints the short 8-char server identifier per-panel from the server UUID. Two different panels CAN coincidentally produce the same 8-char prefix. Real example to watch: a server_id like `58bc95ef` exists on panel2 (BMC5). If panel1 ever spawns a server whose UUID happens to start `58bc95ef-...`, both prefixes resolve and you'd silently operate on the wrong one.

**Discipline:** when the user gives only a short id and you don't already know which panel:
- Sweep both `list_servers` outputs and grep for the id.
- If it appears on exactly one panel, use that prefix.
- If it appears on BOTH, ask the user to clarify by name or panel URL — don't guess.

### "Wrong panel" calls don't always fail loudly

`mcp_pterodactyl_get_server_info(server_id="58bc95ef")` against panel1 may:
- Return 404 (best case — you notice immediately).
- Return data for an unrelated panel1 server (worst case — you act on it).

Always validate the response by name/MC-version/egg against what you expected. If it doesn't match the user's described server, STOP and re-verify which panel.

### Adding a third panel later

If Vonix adds a third Pterodactyl panel:

1. Drop a new `mcp_pterodactyl3_*` (or named) block into the Hermes `config.yaml` MCP servers section with the panel's URL + client API key.
2. Update the decision table at the top of this file with the new row.
3. Update `scripts/ptero_fleet.py` to take a `--panel` arg or be cloned per-panel.
4. Update the `mass-lookup` and `mass-action` recipes above to include the new prefix in parallel calls.
5. Watch out for the server-id collision risk growing — the more panels, the more likely a coincidental 8-char overlap.

### Env-var convention

Panel1 credentials live at `PTERODACTYL_PANEL_URL` + `PTERODACTYL_CLIENT_API_KEY` in `/root/.hermes/.env`. Panel2 credentials should follow a parallel naming convention (e.g. `PTERODACTYL2_PANEL_URL` / `PTERODACTYL2_CLIENT_API_KEY`) — verify with `grep -lE '^PTERODACTYL2?_' /root/.hermes/.env` (single-key check, trust-gate compatible). If panel2 keys aren't in `.env` yet, the MCP tools still work (they're configured at the MCP-server level in `config.yaml`), but standalone scripts like `announce_restart.py` need env to talk to panel2 — provision before running cross-panel scripts.

## Quick reference: which tool for which panel

| Operation | Panel1 (servercheap) | Panel2 (kineticpanel) |
|---|---|---|
| List servers | `mcp_pterodactyl_list_servers` | `mcp_pterodactyl2_list_servers` |
| Get info | `mcp_pterodactyl_get_server_info` | `mcp_pterodactyl2_get_server_info` |
| Utilization | `mcp_pterodactyl_get_server_utilization` | `mcp_pterodactyl2_get_server_utilization` |
| Send console | `mcp_pterodactyl_send_console_command` | `mcp_pterodactyl2_send_console_command` |
| Power action | `mcp_pterodactyl_send_power_action` | `mcp_pterodactyl2_send_power_action` |
| List files | `mcp_pterodactyl_list_files` | `mcp_pterodactyl2_list_files` |
| Read file | `mcp_pterodactyl_read_file` | `mcp_pterodactyl2_read_file` |
| Write file | `mcp_pterodactyl_write_file` | `mcp_pterodactyl2_write_file` |

Every tool that exists for panel1 exists with the `_2_` infix for panel2.

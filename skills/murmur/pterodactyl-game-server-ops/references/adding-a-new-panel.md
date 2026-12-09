# Adding a new Pterodactyl panel to Hermes (multi-panel setup recipe)

How to wire a second/third Pterodactyl panel into Hermes so its tools become `mcp_pterodactyl<N>_*` alongside the existing `mcp_pterodactyl_*`, and how to avoid the secret-leak failure mode that bit 2026-06-30.

## When to use this

- User has a second hosting account on a different Pterodactyl install (kineticpanel.net, etc.) and wants Hermes to drive both fleets.
- User says "deploying to a new panel" / "second panel" / "another panel" / "how do I add the panel".
- A new server moved between hosts and Hermes only knows about the old host.

## The recipe (4 steps, ~3 minutes)

### 1. Get a client API key from the new panel

In the panel UI:
- **Account → API Credentials → Create API Key**
- Description: "Hermes Agent MCP" (or similar — for audit traceability)
- Allowed IPs: leave blank, or pin to the Hermes host IP if the user wants belt-and-braces
- Copy the `ptlc_...` token IMMEDIATELY — most panels show it once

For admin/fleet operations (server creation, node management) also grab an **application API key** from `/admin/api`. Skip this for client-tier ops (start/stop/files/console/backups).

### 2. Put the secret in `~/.hermes/.env` (env-var indirection, NEVER raw in config.yaml)

```bash
nano ~/.hermes/.env       # or printf >>; never echo with the token visible
# Add one line:
PTERODACTYL_<NAME>_API_KEY=ptlc_...
```

Pick a self-describing var name: `PTERODACTYL_KINETIC_API_KEY`, `PTERODACTYL2_CLIENT_API_KEY`, etc. The `<NAME>` here is purely the env-var label — the MCP server still reads it as `PTERODACTYL_CLIENT_API_KEY` internally.

Lock perms:

```bash
chmod 600 ~/.hermes/.env
```

### 3. Add an `mcp_servers:` block in `~/.hermes/config.yaml`

Drop a sibling block next to the existing `pterodactyl:` entry. Use `${VAR}` indirection, never the raw key:

```yaml
mcp_servers:
  pterodactyl:
    command: /opt/pterodactyl-mcp/.venv/bin/python
    args:
      - /opt/pterodactyl-mcp/pterodactyl_mcp_server.py
    env:
      PTERODACTYL_PANEL_URL: https://panel.example.com
      PTERODACTYL_CLIENT_API_KEY: ${PTERODACTYL_CLIENT_API_KEY}
      PTERODACTYL_APPLICATION_API_KEY: ${PTERODACTYL_APPLICATION_API_KEY}
      PTERODACTYL_TIMEOUT: '30'
      PTERODACTYL_VERIFY_SSL: 'true'
    enabled: true
  pterodactyl2:                                  # ← new block
    command: /opt/pterodactyl-mcp/.venv/bin/python
    args:
      - /opt/pterodactyl-mcp/pterodactyl_mcp_server.py
    env:
      PTERODACTYL_PANEL_URL: https://newpanel.example.com
      PTERODACTYL_CLIENT_API_KEY: ${PTERODACTYL_KINETIC_API_KEY}
      PTERODACTYL_TIMEOUT: '30'
      PTERODACTYL_VERIFY_SSL: 'true'
    enabled: true
```

Naming convention: name the MCP server `pterodactyl2`, `pterodactyl3`, ... in numeric order, NOT by host name. The numeric suffix becomes the tool-prefix infix (`mcp_pterodactyl2_list_servers`), which stays stable even if the user later renames a panel or moves servers between providers.

### 4. Restart Hermes and smoke-test

```bash
# however the user runs Hermes — systemd, a `hermes` CLI session, etc.
systemctl restart hermes   # or exit + relaunch
```

After restart the new MCP server registers and you should see `mcp_pterodactyl<N>_*` tools. First call:

```
mcp_pterodactyl2_list_servers
```

Auth success = key is wired correctly. Auth failure (HTTP 401) = the env var didn't make it into the MCP subprocess; check `.env` parsing and that `${VAR}` matches the var name exactly.

## Secret hygiene — the trap that bit 2026-06-30

When helping a user add a panel, **never read raw API keys into the agent's context**. The failure mode:

1. User pasted the raw `ptlc_...` key into `config.yaml` directly instead of `${VAR}` indirection (often without realising it was sensitive — the convention isn't obvious from one example block).
2. Agent later `grep -nA 12 "pterodactyl2:" ~/.hermes/config.yaml` to confirm the block looked right — the raw key landed in the agent's context.
3. Agent echoed the block back to the user in chat to suggest the env-indirection refactor — raw key now in the chat transcript AND the session dump under `~/.hermes/sessions/`.

**Rules to avoid this:**

- When you need to confirm an `mcp_servers:` block exists or has a particular shape, use **structure-only** reads via Python (`yaml.safe_load` + walk keys), NOT `grep -A/-B/-C` or `cat`. Example:
  ```python
  import yaml
  cfg = yaml.safe_load(open(os.path.expanduser('~/.hermes/config.yaml')))
  print(list(cfg.get('mcp_servers', {}).keys()))   # just the panel names
  ```
  Trust-gate is wired to refuse `grep -A`/`cat` against `~/.hermes/config.yaml`'s mcp env blocks; if you see a `trust-gate: refusing` error, that's the gate doing its job — switch to structure-only reads.
- When proposing config blocks back to the user, use **placeholders** (`REPLACE_ME_PANEL2_KEY`) or `${VAR}` indirection in chat, never the user's actual value even if you already saw it.
- If a raw key DID enter context (yours or any subagent's), **say so out loud, advise rotation immediately, and add the rotation step to your todo list**. Don't hope the user didn't notice. Same key in chat + on-disk session dump = standing leak until rotated.
- After rotation: the env-indirection refactor (`config.yaml` → `${VAR}`, `~/.hermes/.env` → raw key) makes the leak recur-proof for future sessions. Do it the same turn.

## Panel-prefix discipline once wired

Once a panel is added, the `mcp_pterodactyl<N>_*` tool surface is the ONLY way to operate on its servers. Two pitfalls:

- **Server IDs are not globally unique across panels.** A `58bc95ef` could exist on both panels. ALWAYS specify which prefix matches which panel before issuing a power action or file write — calling `mcp_pterodactyl_get_server_info` with a panel2 ID returns 404 (best case) or operates on a different server with a colliding ID (worst case).
- **Don't write conditional code that picks a prefix from a server name.** Maintain the panel↔prefix mapping in `references/multi-panel-fleet-ops.md` and update that file when a new panel is added.

## Pitfalls

- `~/.hermes/.env` must end with a newline. Some Hermes builds skip the last line if it doesn't.
- `${VAR}` substitution happens at MCP-spawn time, not config-load time. Restart Hermes after editing `.env`; just touching `config.yaml` is not enough.
- Application API key is OPTIONAL. Omit the line entirely (don't set it to empty) if the user only granted client-tier access — some MCP server builds fail to start when `APPLICATION_API_KEY` is present but empty.
- Pterodactyl `utilization` API's `uptime` field is **milliseconds**, not seconds. `301311` is ~5 minutes, not 3.5 days. Convert before reporting to the user.

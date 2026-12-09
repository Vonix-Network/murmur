# Multi-panel Pterodactyl MCP multiplexer

The industry-grade pattern for operating Pterodactyl fleets that span
multiple panels (e.g. TheGameHosting + kineticpanel). Replaces the
per-panel MCP entries in `~/.hermes/config.yaml` with ONE
multiplexer MCP that auto-routes every tool call by owning panel.

## Why not per-panel MCPs

Original setup: `mcp_pterodactyl_*` (panel1) + `mcp_pterodactyl2_*`
(panel2) as two separate MCP servers, each hardcoded to one panel URL.
Problems:

- The agent has to remember which panel owns each server_id and pick
  the right tool prefix. Every tool call is a lookup + potential
  miss (used the wrong prefix → 404 or 401).
- Scripts like `announce_restart.py` read `PTERODACTYL_PANEL_URL` +
  `PTERODACTYL_CLIENT_API_KEY` from the process env, which only points
  at ONE panel. Running the script against a panel2 server_id with
  panel1 env = 401. Workarounds (shell env swapping, Python YAML
  readers) are error-prone.
- Fan-out reads (`list_servers` across the whole fleet) require
  calling both MCPs and merging by hand.

## Architecture

```
Hermes  →  pterodactyl-mux (single MCP server)  →  panel1 (tgh)
                                               →  panel2 (kinetic)
                                               →  panelN...
```

- **Zero fork of upstream.** Imports `pterodactyl_mcp_server` module
  verbatim. Reuses `PterodactylClient` + `PterodactylConfig`
  transports. All 90+ `@mcp.tool()` decorated functions serve
  unchanged.
- **Routing at the transport layer.** `MuxPterodactylClient` wraps
  the upstream client and intercepts every `request(method, endpoint)`.
  A regex extracts `server_id` from paths like
  `/api/client/servers/<id>/...` and dispatches to the owning panel's
  client.
- **Persistent server-id index.** At startup, fan-out to every panel's
  `list_servers` and cache `{server_id → panel_name}` to
  `~/.hermes/pterodactyl-mux/index.json`. TTL-driven refresh; auto-
  refresh on cache miss so newly-provisioned servers surface
  automatically.
- **Fan-out on `list_servers`.** Bare `/api/client` (no server_id)
  merges results from every panel, tagging each row with
  `attributes.panel_name` so the agent can tell them apart.
- **Declarative panel config.** `PTERODACTYL_MUX_PANELS` env is a
  JSON array. Adding a third panel = one entry, no code change.
  `api_key_env` references the ENV VAR NAME holding the key (never
  the raw key in the JSON).

## Files

- `/opt/pterodactyl-mux/pterodactyl_mux_server.py` — the multiplexer.
  ~460 LOC, all in one file. Reuses upstream module from
  `/opt/pterodactyl-mcp/` via `sys.path.insert()` + `import`.

## Wire-in (`~/.hermes/config.yaml`)

Replace the two per-panel entries with one mux entry (leave the old
two blocks with `enabled: false` as fallback during transition):

```yaml
mcp_servers:
  pterodactyl:      # KEPT for fallback only
    enabled: false
    # ... existing block ...
  pterodactyl2:     # KEPT for fallback only
    enabled: false
    # ... existing block ...
  pterodactyl_mux:
    command: /opt/pterodactyl-mcp/.venv/bin/python
    args:
      - /opt/pterodactyl-mux/pterodactyl_mux_server.py
    env:
      PTERODACTYL_MUX_PANELS: '[{"name":"tgh","url":"https://panel.thegamehosting.com","api_key_env":"PTERODACTYL_CLIENT_API_KEY"},{"name":"kinetic","url":"https://kineticpanel.net","api_key_env":"PTERODACTYL_KINETIC_API_KEY"}]'
      PTERODACTYL_CLIENT_API_KEY: ${PTERODACTYL_CLIENT_API_KEY}
      PTERODACTYL_KINETIC_API_KEY: ${PTERODACTYL_KINETIC_API_KEY}
      PTERODACTYL_TIMEOUT: '30'
      PTERODACTYL_VERIFY_SSL: 'true'
    enabled: true
```

The agent-visible tool prefix becomes `mcp_pterodactyl_mux_*`. Every
tool that took `server_id` in the old MCPs works unchanged — the mux
picks the panel from the server_id.

## Mux-native introspection tools

- `mux_info` — dump configured panels + current index size + index
  path + TTL. Sanity-check when routing looks off.
- `mux_refresh_index` — force a full re-index. Use after
  provisioning a new server on any panel.

## Smoke test (before wiring into config)

Quick out-of-band verification with real credentials:

```python
# Set PTERODACTYL_MUX_PANELS JSON in env, then:
sys.path.insert(0, '/opt/pterodactyl-mux')
from pterodactyl_mux_server import (
    _load_panel_specs, ServerIndex, MuxPterodactylClient,
    PterodactylConfig, PterodactylClient, _normalize_panel_url,
    DEFAULT_INDEX_PATH, DEFAULT_INDEX_TTL,
)
# Build clients, index, mux — see /opt/pterodactyl-mux/README.md for
# the full test harness pattern. Assertions to run:
#   1. Fan-out list_servers → all N servers, all panel_name tags set
#   2. Routed get_server_info(panel1 sid) → correct name
#   3. Routed get_server_info(panel2 sid) → correct name
#   4. Routed .../resources sub-path → routes correctly
```

Verified working 2026-06-30 against tgh (7 servers) + kinetic (1
server) = 8 total indexed, all four assertions passed on first run.

## Pitfalls

- **`PterodactylClient.request()` signature must match upstream
  exactly.** Upstream's shape is `request(method, endpoint,
  api_type='client', data=None, params=None, raw=False,
  max_bytes=None) -> Any`. Return is the parsed JSON, NOT
  `(status, body)`. Match this signature on the mux wrapper or
  every tool call breaks.
- **Regex must catch both API surfaces**:
  `^(https?://[^/]+)?/api/(?:client|application)/servers/([A-Za-z0-9-]{8,})(?:/|$)`.
  The optional origin prefix handles both absolute URLs and paths.
- **Index cache-miss = full refresh, not per-server probe.** Simpler
  and hits every panel's `list_servers` once regardless. A stale
  index with a hot workload only pays this cost when a new server_id
  is seen.
- **Fan-out `list_servers` merges `data` arrays.** If a panel
  responds with an error, log it in `meta.errors` but continue —
  partial results beat total failure.
- **Panel names must be unique.** The mux rejects duplicate names in
  `PTERODACTYL_MUX_PANELS` at startup with a clear error.
- **UUIDs don't collide across independent panels** — each Pterodactyl
  install generates its own. No need for a `panel:sid` escape hatch.

## When to reach for this vs. the single-panel setup

Use the mux when:
- More than one Pterodactyl panel is in scope.
- A script or tool needs to iterate over the whole fleet without
  knowing which panel owns each server.
- Adding a new panel should be a config change, not a code change.

Stick with a single per-panel MCP when:
- There's genuinely only one panel and no expansion plan.
- The panel needs application-key auth for some tools (mux currently
  routes client-key only; app-key routing is a future extension).

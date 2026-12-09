# Pterodactyl MCP Walkthrough — June 2026

Worked example of the `hermes-mcp-integration` pipeline applied to `defunSm/pterodactyl_mcp_server`, deployed for WeedMeister against `panel.thegamehosting.com`.

Treat this as a concrete instance of the pipeline. All the *general* rules live in the parent SKILL.md; this file just shows what the actual numbers and gotchas looked like in one real session.

## Upstream state (defunSm/pterodactyl_mcp_server, 2 commits)

Found via GitHub link. Initial audit results:

| # | Finding | Severity |
|---|---|---|
| 1 | `except:` bare clause swallowed KeyboardInterrupt | low |
| 2 | `send_console_command(server_id, ctx, command)` — ctx in middle, LLMs misfire | medium |
| 3 | `app_create_user(..., ctx: Context = None)` — None default dereferenced | medium |
| 4 | No input validation on `server_id` / paths | medium |
| 5 | No panel URL validation (accepted `http://`, sub-paths) | low |
| 6 | **~15% API coverage** — missing backups, schedules, allocations, subusers, file write/delete/rename/chmod, startup vars, all app-level CRUD | major |

Decision: full rewrite, not 6 patches. ~1960 lines, 98 tools registered after first pass, 99 after adding `get_panel_permissions`.

## Production-hardening pass (after user said "make sure it supports everything")

Added on second pass:

- Retry with exp backoff + jitter on 429 / 500 / 502 / 503 / 504 / 408 / 425 / timeouts. Honors `Retry-After` header.
- `follow_redirects=False` + explicit error if panel returns redirect (prevents Auth header leak)
- Response cap: 2 MiB general, 256 KiB for `read_file` (game-server logs can be hundreds of MB)
- `User-Agent: pterodactyl-mcp/1.0.0` (lets host trace, not anonymous)
- Connection pool capped (10/5)
- `verify_ssl=false` logs a loud warning telling user never to use it on public hosts
- `pull_remote_file` validates URL scheme (was unchecked)

## thegamehosting.com specifics

- Panel URL: `https://panel.thegamehosting.com` (Cloudflare-fronted, confirmed by `Server: cloudflare` header)
- DNS: `panel.thegamehosting.com → 104.26.12.9` (Cloudflare)
- API key tiers available to end users: **Client API only**. No Application API ever (those are panel-admin keys held by the host).
- Live handshake test with fake key returned `Pterodactyl API 401: AuthenticationException: Unauthenticated.` — confirms Laravel error format is what the server's parser expects.

## Conditional tool registration

Added `_require_app_key()` decorator that registers tools only when `_HAS_APP_KEY` is true. Result:

- Client-only mode (thegamehosting): **63 tools**, 0 `app_*`
- Full mode (self-hosted with admin key): **99 tools**, 36 `app_*`

Tested both via in-process `list_tools()` before involving Hermes.

## The "Connection closed (10599ms)" debugging session

User ran `hermes mcp test pterodactyl` and got:
```
✗ Connection failed (10599ms): Connection closed
```

Diagnostic path:

1. Ran the server outside Hermes with a clean env:
   ```bash
   env -i PATH=/usr/bin:/bin HOME=/root /opt/pterodactyl-mcp/.venv/bin/python /opt/pterodactyl-mcp/pterodactyl_mcp_server.py
   ```
   Output: `ERROR: PTERODACTYL_PANEL_URL is required.` → env block broken.

2. Inspected `~/.hermes/config.yaml`:
   ```yaml
   PTERODACTYL_PANEL_URL: ${PTERODACTYL_PANEL_URL:-https://panel.thegamehosting.com}
   ```

3. Inspected `/usr/local/lib/hermes-agent/tools/mcp_tool.py::_interpolate_env_vars`:
   ```python
   def _interpolate_env_vars(value):
       if isinstance(value, str):
           def _replace(m):
               return os.environ.get(m.group(1), m.group(0))
           return _ENV_VAR_PATTERN.sub(_replace, value)
   ```
   Pattern only matches `${VAR_NAME}` — `:-default` is literal text inside the braces, so the regex didn't match at all, and the whole string passed through verbatim.

4. Fixed by hardcoding the URL in config:
   ```yaml
   PTERODACTYL_PANEL_URL: https://panel.thegamehosting.com
   ```

5. Re-tested: `✓ Connected (964ms)` + `✓ Tools discovered: 63`.

## The "99 tools instead of 63" bug

After step 4 above, the first re-test showed 99 tools instead of the expected 63 (client-only). Investigated:

- `~/.hermes/.env` had `PTERODACTYL_CLIENT_API_KEY=*** but NOT `PTERODACTYL_APPLICATION_API_KEY`
- Config had `PTERODACTYL_APPLICATION_API_KEY: ${PTERODACTYL_APPLICATION_API_KEY}`
- Hermes' interpolator passes unmatched `${VAR}` through verbatim → subprocess saw literal string `"${PTERODACTYL_APPLICATION_API_KEY}"` as the value
- Python `bool("${PTERODACTYL_APPLICATION_API_KEY}")` → `True`
- `_HAS_APP_KEY = True` → all `app_*` tools registered

Fix in the server module (defensive against any launcher with this gotcha):

```python
def _cleanish(v):
    """Strip empty / unexpanded ${VAR} placeholders that some launchers
    pass through verbatim when the source variable is unset."""
    if not v: return None
    s = v.strip()
    if not s: return None
    if s.startswith("${") and s.endswith("}"): return None
    return s

_APP_KEY_PRESET = _cleanish(os.getenv("PTERODACTYL_APPLICATION_API_KEY"))
_HAS_APP_KEY = bool(_APP_KEY_PRESET)
```

Re-tested: `✓ Connected (964ms)` + `✓ Tools discovered: 63` (correct — 36 app tools excluded).

## Final config block (anonymized)

```yaml
mcp_servers:
  pterodactyl:
    command: /opt/pterodactyl-mcp/.venv/bin/python
    args:
    - /opt/pterodactyl-mcp/pterodactyl_mcp_server.py
    env:
      PTERODACTYL_PANEL_URL: https://panel.thegamehosting.com
      PTERODACTYL_CLIENT_API_KEY: ${PTERODACTYL_CLIENT_API_KEY}
      PTERODACTYL_APPLICATION_API_KEY: ${PTERODACTYL_APPLICATION_API_KEY}
      PTERODACTYL_TIMEOUT: '30'
      PTERODACTYL_VERIFY_SSL: 'true'
    enabled: true
```

## SDK compatibility and panel IP allowlist notes (2026-07-31)

- The upstream example currently resolves `mcp==2.0.0`, but this server imports the MCP 1.x path `mcp.server.fastmcp`. Pin the isolated venv to `mcp[cli]>=1.0.0,<2.0.0` unless the server is migrated to the v2 API.
- A successful stdio handshake does **not** prove panel authentication: FastMCP can discover tools without making a panel request. Run a real read-only `GET /api/client` or call `list_servers`.
- If both panels return `403 AccessDeniedHttpException` while unauthenticated requests return `401 AuthenticationException`, the API key is being recognized but its panel IP allowlist is denying the Hermes egress address. Fix the key's allowed-IP setting in the panel (blank/unrestricted or the actual stable Hermes egress IP), then repeat the read-only API check. Do not rotate keys merely for this 403 pattern.

Three rounds (initial audit + rewrite → "support everything" production pass → "Connection closed" debugging). Outcome: 63 tools live against panel.thegamehosting.com, 1015ms handshake, full Pterodactyl Client API coverage.

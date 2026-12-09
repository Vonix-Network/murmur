# Hermes `api_server` — the full-agent surface

Use when a client must drive a **complete** Hermes agent (shell, files, code
execution, delegation), which `hermes mcp-serve` structurally cannot expose.
First-party, in core: `gateway/platforms/api_server.py`.
Source and official docs outrank this page; verify against the live tree.

## Enable

**Activation and authentication load from different files.** Get this wrong and
the platform silently never starts, no matter how correct the profile `.env`
looks.

A machine-level gateway (`hermes-gateway.service`, `HERMES_HOME=~/.hermes`) builds
its platform set from `~/.hermes/config.yaml` + `~/.hermes/.env`. It does **not**
read `~/.hermes/profiles/<p>/.env` to decide which platforms to load. The
asymmetry is explicit in source: `agent/secret_scope.py` lists
`API_SERVER_ENABLED` / `_HOST` / `_PORT` / `_CORS_ORIGINS` among the **global**
env names (with the comment that a scoped runner reload must keep seeing them),
while `API_SERVER_KEY` is deliberately **not** there — it is a profile-scoped
credential.

So:

- listener settings (`ENABLED`/`HOST`/`PORT`/`CORS_ORIGINS`) → **`~/.hermes/.env`**
  and/or `gateway.api_server.enabled/host/port` in **`~/.hermes/config.yaml`**
- the credential → **each profile's own** `~/.hermes/profiles/<p>/.env`

Putting `API_SERVER_ENABLED=true` only in a profile `.env` is a no-op for
activation on a multiplexed host. Verify the listener afterwards, not the config
value: if `ss -tlnp | grep 8642` is empty the platform never loaded.

Env vars:

| Var | Default | Note |
|---|---|---|
| `API_SERVER_ENABLED` | `false` | key alone is also sufficient intent |
| `API_SERVER_KEY` | required | **adapter refuses to load below 16 chars** |
| `API_SERVER_HOST` | `127.0.0.1` | never widen; put the edge in front |
| `API_SERVER_PORT` | `8642` | |
| `API_SERVER_CORS_ORIGINS` | none | unset = CORS off; server-to-server needs none |
| `API_SERVER_MODEL_NAME` | profile name | default profile advertises `hermes-agent` |

Same settings mirror to `gateway.api_server:` in `config.yaml` (`enabled`,
`port`, `host`, `key`, `cors_origins`, `model_name`, `max_concurrent_runs`,
`history_tool_output_max_chars`). Also accepted under
`gateway.platforms.api_server:` or top-level `platforms.api_server:`.
Env wins over `config.yaml`.

Write the key without touching argv or the transcript. Split by destination —
the key to the profile, the listener to the machine env:

```bash
# credential — profile scope
umask 077
openssl rand -hex 32 > ~/.hermes/profiles/<p>/secrets/api-server-key
{ echo "API_SERVER_KEY=$(cat ~/.hermes/profiles/<p>/secrets/api-server-key)"
} >> ~/.hermes/profiles/<p>/.env

# listener — machine scope (this is what actually activates the platform)
{ echo "API_SERVER_ENABLED=true"
  echo "API_SERVER_HOST=127.0.0.1"
  echo "API_SERVER_PORT=8642"
} >> ~/.hermes/.env
```

On a multiplexed host every profile that should be reachable through `/p/<p>/`
needs its own distinct `API_SERVER_KEY`; default keys are rejected on named
prefixes. Confirm the two fingerprints differ rather than assuming.

Then have an operator run `hermes gateway restart` from a shell **outside** any
Discord/gateway-hosted session — restarting the hosting process kills the shell
mid-command and interrupts other profiles. A fresh key or a config edit is not
activation; the listener is.

## Toolset — the reason this surface exists

`hermes-api-server` resolves to the full core set:

```
_core_without("text_to_speech", "clarify", "computer_use", kanban=False)
→ terminal, process_manage, read_file, write_file, patch, search_files,
  execute_code, delegate_task, cronjob_manage, web_search, web_extract,
  browser_*, vision_analyze, image_generate, skills_*, memory, session_search
```

`_DEFAULT_OFF_TOOLSETS` (`spotify`, `discord`, `discord_admin`, `video`,
`video_gen`, `x_search`, `a2a`, `kanban`) are stripped unless the platform list
explicitly enables them. Pin or prune via `platform_toolsets.api_server` in the
active profile's `config.yaml` — that key is what
`gateway/platforms/api_server.py` reads (`_get_platform_tools(cfg, "api_server")`).

## Route table

Auth-gated: `/v1/chat/completions`, `/v1/responses`, `/v1/responses/{id}`,
`/v1/models`, `/v1/capabilities`, `/api/model/options`, `/v1/skills`,
`/v1/toolsets`, `/api/sessions*` (list/create/get/patch/delete/messages/fork/
chat/chat/stream/model), `/v1/runs*` (submit/status/events/steer/stop/approval/
clarity), `/api/jobs*`, `/v1/artifacts/upload`, `/v1/artifacts/download/{id}`,
`/v1/browser-control/register`, `/v1/browser-control/ws`, `/health`,
`/health/detailed`.

`/api/platforms/{platform}/events` is authenticated by the **target adapter's own
verifier**, not `API_SERVER_KEY` — do not assume the bearer covers it.

`GET /v1/capabilities` is the machine-readable feature probe a client should call
rather than assuming runs/streaming/cancel support from a version number.

## Multi-profile routing (`/p/<profile>/…`)

With `gateway.multiplex_profiles: true`, one listener serves every profile under
a `/p/<profile>/` prefix, and **auth binds to the routed profile**:

- `/p/<p>/v1/...` requires **that profile's own** `API_SERVER_KEY` from
  `~/.hermes/profiles/<p>/.env`.
- The default listener's key is **rejected** on named prefixes (401).
- A named profile with no key of its own **fails closed** — its prefix is
  unreachable until one is set.
- Unprefixed routes and `/p/default/...` keep the default profile's key.
- Runs are per-profile scoped: another profile's run id returns `404`, not `403`.

So on a multiplexed host there is no way to publish a named profile without
minting it a distinct key — decide the prefix and the key together.

## Security posture, and what the edge must add

Built in: bearer on every auth route with constant-time compare; 16-char minimum
key or the adapter will not start; `X-Content-Type-Options: nosniff` and
`Referrer-Policy: no-referrer` on all responses; CORS off by default;
`max_concurrent_runs` cap; security headers on SSE too.

**Not built in:** no DNS-rebinding `Host` allowlist, and no per-IP rate limit
(the only 429s are provider-exhaustion and concurrent-run caps). The MCP bridge
has both; this surface does not. The edge therefore has to carry host allowlisting,
rate limiting, and an exact-path allowlist — do not treat `API_SERVER_KEY` as the
whole boundary.

Full-agent exposure puts `terminal` behind one bearer token. Treat it as R4:
separate owner authority for the credential, for the restart, and for making the
endpoint public; prove auth and surface on loopback before any edge exists.

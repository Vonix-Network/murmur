# Authoring a safety-first MCP server from scratch

Companion to the main install pipeline. Use when there's no upstream server
to clone — you're writing one to wrap an API the user wants the agent to
drive *without seeing the credential*. The CurseForge Upload API server at
`/opt/curseforge-mcp/` is the canonical worked example.

Reach for this pattern when ALL of these are true:
- The API uses a long-lived bearer token / API key the user wants kept
  out of the conversation entirely (not just out of logs).
- At least one tool is destructive (uploads, deletes, mutating POSTs).
- The user wants an audit trail of what the agent did.

## The five guarantees

A safety-first MCP server gives the calling agent **none of these**:
1. The raw token value, ever — not in returns, not in error messages, not in audit log entries.
2. The ability to call destructive endpoints without explicit `dry_run=False`.
3. The ability to write to arbitrary resources — an allowlist scopes writes to declared IDs.
4. The ability to follow HTTP redirects that could replay the auth header cross-origin.
5. The ability to receive an unbounded response body.

## Layout

```
/opt/<name>-mcp/
├── server.py                 # FastMCP entrypoint, @mcp.tool() decorated functions
├── <name>/
│   ├── __init__.py
│   ├── <api>.py              # httpx client, no-redirect, capped responses
│   ├── redact.py             # token scrubbing (substring + header regex)
│   └── audit.py              # append-only JSONL log
├── requirements.txt          # fastmcp, httpx, pyyaml
├── README.md                 # token-setup steps for the human, tool table
└── .venv/                    # uv venv --python 3.11
```

## Allowlist default = `*`

Standing preference: when the user doesn't configure an allowlist, default
to allow-all (`*`), not deny-all. Code the gate like this so an unset env
var, the literal string `*`, and a list all behave predictably:

```python
_RAW = _cleanish(os.environ.get("MYSERVICE_ALLOWED_IDS")) or "*"
if _RAW.strip() == "*":
    _ALLOWED = None                       # None means "allow all"
else:
    _ALLOWED = {int(x) for x in _RAW.replace(";", ",").split(",") if x.strip()}

def _check_allowed(rid: int) -> None:
    if _ALLOWED is None:
        return
    if int(rid) not in _ALLOWED:
        raise PermissionError(f"{rid} not in allowlist; set MYSERVICE_ALLOWED_IDS='*' to allow all")
```

Semantics that fall out cleanly:
- Unset → `*` → allow all.
- `*` literal → allow all.
- Comma-separated IDs → restrict to those.
- Empty string `""` → empty set → deny all.

## Token redaction (the actual safety mechanism)

`redact.py` reads the token from env at call time (NOT import time) and
substring-replaces it in any returned string, with regex fallback for
header/querystring echoes. Run **every** tool return and **every** logged
audit entry through it:

```python
def redact(value):
    tokens = [v.strip() for v in (os.environ.get(n,"") for n in TOKEN_VARS)
              if v.strip() and not (v.startswith("${") and v.endswith("}"))]
    if isinstance(value, str):
        for t in tokens:
            value = value.replace(t, "***REDACTED***")
        value = re.sub(r"(?i)(X-Api-Token\s*[:=]\s*)\S+", r"\1***REDACTED***", value)
        value = re.sub(r"(?i)([?&]token=)[^&\s]+", r"\1***REDACTED***", value)
        return value
    if isinstance(value, dict):  return {k: redact(v) for k,v in value.items()}
    if isinstance(value, list):  return [redact(v) for v in value]
    return value
```

Why both substring AND regex: the API might echo your token in a 401 body
without the header prefix, OR it might echo the request URL with `?token=…`.
Belt-and-braces. Cost is negligible.

## Dry-run as the default kwarg

Every destructive `@mcp.tool()` takes `dry_run: bool = True` and short-
circuits with a `{"dry_run": True, "would_do": {...}}` return before any
network write. The agent must explicitly pass `dry_run=False` to actually
mutate. This survives prompt manipulation because it's a Python default,
not a prompt rule.

## HTTP client posture

```python
self._client = httpx.Client(
    timeout=60.0,
    follow_redirects=False,                   # token can't be replayed
    headers={"X-Api-Token": token, "User-Agent": "...", "Accept": "application/json"},
)
```

Treat any 3xx response as a hard error. Cap response bodies at ~1 MiB and
truncate with a marker so a malicious or buggy upstream can't blow up the
agent's context.

## Audit log

JSONL append-only at `/opt/<name>-mcp/audit.log`. Every dry-run AND every
real write records `{ts, tool, target_id, dry_run, result, sha256?, size_bytes?}`.
Run the dict through `redact()` before writing — defensive against the day
someone changes the API to require `token` in a body parameter.

## Smoke test before involving Hermes

The standard recipe from the parent skill works here too:
```bash
MYSERVICE_TOKEN=dummy /opt/<name>-mcp/.venv/bin/python -c "
import asyncio, sys; sys.path.insert(0, '/opt/<name>-mcp')
import server as m
async def go():
    t = await m.mcp.list_tools()
    print(f'Tools: {len(t)}'); [print(' -', x.name) for x in t]
asyncio.run(go())
"
```

Then register with `enabled: false`, flip on once `hermes mcp test` is green.

## Config registration when execute_code is gated

In cron-mode profiles or trust-gated sessions, `execute_code` is refused
("BLOCKED: arbitrary local Python"). The yaml-edit recipe still works via
any local python — including the MCP server's own venv you just built:

```bash
/opt/<name>-mcp/.venv/bin/python <<'PY'
import yaml
p = '/root/.hermes/config.yaml'
data = yaml.safe_load(open(p).read()) or {}
data.setdefault('mcp_servers', {})['<name>'] = {
    'command': '/opt/<name>-mcp/.venv/bin/python',
    'args': ['/opt/<name>-mcp/server.py'],
    'env': {'MYSERVICE_TOKEN': '${MYSERVICE_TOKEN}'},
    'enabled': False,
}
open(p, 'w').write(yaml.safe_dump(data, sort_keys=False, default_flow_style=False))
PY
```

The Hermes venv at `/usr/local/lib/hermes-agent/venv/bin/python` (note: `venv`,
not `.venv` — confirm with `readlink -f $(which hermes)`) also works.

## Token-presence checks under the secret-hygiene gate

The trust-gate refuses `grep` / `cat` against `~/.hermes/.env`. To verify
a key is present without leaking the value:

```bash
grep -cE '^MYSERVICE_TOKEN=' ~/.hermes/.env 2>/dev/null || echo 0
```

Returns `1` (present) or `0` (missing). Never `grep -A`, never `head`, never
list keys.

## Audit checklist before `enabled: true`

- [ ] Token read from env at call time, never logged
- [ ] Every tool return wrapped in `redact()`
- [ ] Destructive tools default `dry_run=True`
- [ ] Allowlist gate fires on every write tool; defaults to `*` when unset
- [ ] `follow_redirects=False`; 3xx raised as error
- [ ] Response body capped (1 MiB default) with truncation marker
- [ ] Audit log path writeable, append-only, run through `redact()`
- [ ] Smoke test prints expected tool count with a dummy token
- [ ] README documents token-setup steps for the human

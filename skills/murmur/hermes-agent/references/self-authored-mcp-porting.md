# Porting a self-authored MCP server to a new box

Worked example: two in-house stdio MCP servers pulled from a source Hermes install
and prepared for fresh-install on a new host. The *shape* generalises to any
server you wrote yourself and now need to reproduce elsewhere.

Read the server's own code for its setup contract — never reconstruct it from
memory or testimonials. The three greps that give you everything:

```bash
# 1. env var names (the setup contract)
grep -oE 'os\.(environ\.get|getenv)\(["'"'"'][A-Z_]+["'"'"']' server.py | grep -oE '[A-Z_]+' | sort -u
# 2. auth scheme + API base
grep -nE 'Authorization|Bearer|X-Api|base_url|https://' server.py
# 3. the __main__ guard — names required vs optional and exits(1) if missing
sed -n '/if __name__/,$p' server.py
```

Compare against the declared config `env:` block to see which vars are set by the
operator vs hardcoded defaults in the code itself.

## Server type determines the launch line

| Type | Detection | Config shape |
|---|---|---|
| FastMCP | `from mcp.server.fastmcp import FastMCP` | `command:` + `args:` pointing at the .py |
| Low-level MCP | `from mcp.server import Server` / `stdio_server` | same, `mcp.run()` or `stdio_server()` on `__main__` |
| HTTP | `url:` in config, no `command:` | `url:` + `headers:` |

The two in-process SDK generations are **mutually incompatible**, and this is the
#1 thing that breaks a fresh install. Detect the generation from the import line,
then pin the venv to match — `requirements.txt` lies (a bare `mcp[cli]>=1.0.0`
resolves to 2.x/3.x and kills v1 code):

| Import style | SDK generation | Pin |
|---|---|---|
| `from mcp.server.fastmcp import FastMCP` | v1 | `mcp[cli]<2` |
| `from mcp.server import Server` (+ `description=` kwarg) | v2 (early) | `mcp==2.0.0` — exact; 1.x rejects the kwarg, later 2.x dropped it |

So **one venv per server generation** — a v1 server and a v2 server cannot share
an interpreter. Symptoms to recognise: `ModuleNotFoundError: mcp.server.fastmcp`
(v1 code on 2.x — renamed to `MCPServer`) and `TypeError: Server.__init__() got an
unexpected keyword argument 'description'` (v2 code on the wrong 2.x). Fix the
`requirements.txt` upper bound too (`mcp[cli]>=1.0.0,<2`) so a future install
can't silently break. When in doubt, read the *source box's* installed version
(`<venv>/bin/pip show mcp`) and match it exactly — it is the ground truth for what
the code was written against.

An env-guard in `__main__` (`required_vars`, `sys.exit`) is the true minimum —
trust it over the required-ness implied by the config, because the config may set
optional vars and omit a required one that a wrapper supplies device-side.

## Windows host: three failures Linux never shows

Porting a working Linux MCP server to Windows introduces failure modes with no
Linux equivalent. All three are fixed in the server's `env:` block — none require
editing the server code.

1. **Inherited `PYTHONPATH` overrides the venv and silently yields a partial venv.**
   Hermes exports `PYTHONPATH` at its own install venv's site-packages. Two
   consequences: (a) `pip`'s "already satisfied" check consults `sys.path`, so it
   *skips* installing dependencies that already exist in the Hermes venv and leaves
   a venv that imports fine but dies on a missing transitive dependency; (b) at
   launch the venv's own `mcp` loses to the Hermes venv's, so a v1 server fails with
   `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` — the SDK-generation
   landmine above, triggered by the environment rather than the pin.
   - Build and verify in a clean env, or the install is silently incomplete:
     `env -u PYTHONPATH <venv>/Scripts/python.exe -m pip install -r requirements.txt`
   - Set `PYTHONPATH` explicitly to *that server's own* `Lib/site-packages` in the
     `env:` block, or the subprocess inherits the wrong tree at every launch.
   - Confirm the pin actually resolved: `<venv>/Scripts/python.exe -m pip list | grep -i mcp`.
     A venv whose `pip list` shows a version you did not ask for is usually reading
     the Hermes venv, not its own.

2. **Non-ASCII output crashes the server before the handshake.** A Windows child's
   stdout defaults to the ANSI codepage (cp1252), not UTF-8, so any startup banner
   containing an emoji or accented text raises `UnicodeEncodeError` in `__main__`
   *before* `mcp.run()` — and the client reports only `Connection closed`. Set
   `PYTHONUTF8: '1'` and `PYTHONIOENCODING: utf-8` in the `env:` block. Prefer this
   over deleting the offending print: it also covers future non-ASCII output.

3. **The venv layout differs.** Windows venvs use `.venv/Scripts/python.exe` and
   `.venv/Lib/site-packages`; the Linux `.venv/bin/python` path does not exist, so
   every `command:` in the registration must be rewritten on the way over.

**Read the child's stderr, not the client's error.** Hermes writes the stdio child's
stderr to `logs/mcp-stderr.log` inside the profile, and the connection-failure
warning names that file. `Connection closed` is a symptom; the real traceback
(and therefore the actual fix) is in that log.

**Probe with the venv interpreter, never the base one.** Handing the base Python to
`scripts/probe_stdio_mcp.py` reports `ModuleNotFoundError` for a package you know
installed into the venv — which reads as a broken venv rather than the wrong
interpreter, and sends you debugging the wrong thing.

## Two portable secrets patterns

- **`${VAR}` in the MCP `env:` block** — Hermes resolves it from the env store
  (e.g. `/etc/venary.env` or `~/.hermes/.env`, mode 600). Copy the *reference*,
  never the literal. This is the sanctioned store; repo policy typically forbids
  printing secret values into a transcript.
- **Some server code nulls out a value that literally starts with `${`**
  (defensive against unexpanded env refs). That means a config that carried
  `${KEY}` through but never populated `KEY` in the env store boots with the
  feature silently disabled rather than erroring — verify the env store actually
  has the key, don't just trust the config.

## Instance-per-target is normal

A single server binary can be registered several times against different panels
or tenants, each instance carrying its own `env` (URL, key, allowed IDs) and its
own `tools.include` allowlist. When porting, copy the registration **per
instance**. A production profile commonly exposes a read-only tool subset while a
privileged profile exposes the full set from the same code — the `tools.include`
list is part of the migration, not just the `command`/`args`.

## Case: Pterodactyl MCP

- Files: `pterodactyl_mcp_server.py`, `restart_jobs.py`, `requirements.txt`
  (`mcp[cli]`, `httpx`, `paramiko` for SFTP, `python-dotenv`, `tomli` for py<3.11).
- **Required**: `PTERODACTYL_PANEL_URL` only. **At least one key**: Client API key
  (`ptlc_…`, all user/server ops) and/or Application API key (`ptla_…`, only the
  `app_*` admin tools). Server exits if neither key is set.
- Safety scoping lives in env, not config: `PTERODACTYL_ALLOWED_SERVER_IDS`
  (comma list or `*`), `PTERODACTYL_LOCAL_UPLOAD_ROOTS` (**required for any upload
  tool — raises if unset**), `PTERODACTYL_TRANSFER_ROOT`, restart state dir.
- Auth header: `Authorization: Bearer <key>` against `api/client/...` or
  `api/application/...`.
- Writes default to `dry_run=true`.
- Ran in its **own** venv on the source box (a different Python than the Hermes
  agent's venv) — reproduce the venv, don't assume the agent venv works.

## Case: CurseForge MCP

- Files: `server.py` + a small package (`api.py`, `audit.py`, `redact.py`).
  Low-level MCP (`mcp.server.Server`), ran on the Hermes agent venv (no separate venv).
- **Only secret**: `CURSEFORGE_API_TOKEN`. Header `X-Api-Token`. Base overridable
  via `CURSEFORGE_SITE_BASE_URL` (default `https://minecraft.curseforge.com`).
- **Allowlists disabled by deliberate operator decision** via `*`:
  `CURSEFORGE_ALLOWED_PROJECT_IDS`, `CURSEFORGE_ALLOWED_UPLOAD_ROOTS`. Call this
  out on a fresh box rather than silently reproducing a wide-open allowlist.
- Upload tool needs `dry_run=false`; sequential, capped file count; audit log to
  `CURSEFORGE_AUDIT_PATH` (0600).

## Re-registration snippet shape

```yaml
mcp_servers:
  <name>:
    command: /opt/<name>-mcp/.venv/bin/python   # or the agent venv
    args: [/opt/<name>-mcp/server.py]
    enabled: true
    env:
      <PANEL_URL>: https://...
      <API_KEY>: ${<API_KEY>}                    # reference, never a literal
    tools:
      include: [tool_a, tool_b]                  # copy the per-instance allowlist
```

## Verify by booting it, not by reading it

A syntax check proves nothing — the SDK-generation mismatch above is a *runtime*
import failure that `ast.parse` passes cleanly. After building the venv, drive the
server over stdio and assert its `tools/list`: `initialize` →
`notifications/initialized` → `tools/list` on stdin, read the JSON-RPC reply.
Expect the exact tool count (e.g. 29 for the Pterodactyl server, 2 for CurseForge);
a short or missing list means an SDK/schema drift, not a config error. Do this
*before* registering the server, and check `stderr` from the child — the real
traceback lands there, not in the JSON stream. `scripts/probe_stdio_mcp.py` does
this probe.

The decisive check is the one inside Hermes itself: `hermes -p <profile> mcp test
<name>` to force a real connect, and `hermes -p <profile> mcp list` for status.
A server that passes a standalone stdio probe can still fail under Hermes, because
of the inherited environment described in the Windows section below — so always
finish with the in-Hermes test before declaring a port complete.

Also verify credentials against the **live API**, not just that the var is set:
one authenticated `curl` per server (`GET api/client` returns a server list;
`GET api/game/versions` returns versions) proves URL + key + scheme together.

## Porting to native Windows: failures that do not exist on Linux

Linux ports of these servers work, then fail on Windows for three reasons that are
invisible in the source code. Check all three before declaring a port done.

**1. The agent's `PYTHONPATH` poisons `pip` and the child.** The Windows Hermes
process exports `PYTHONPATH` pointing at its own install venv site-packages. It is
inherited by every child, and pip consults `sys.path` when judging whether a
dependency is satisfied — so pip reports `anyio`, `httpx`, `pydantic` "already
satisfied" (they exist in the *agent's* venv) and installs a **silently partial
venv**. Symptoms: a venv with the top-level package but none of its dependencies
(`ModuleNotFoundError: No module named 'anyio'`), and `import mcp` resolving to the
agent's copy instead of the pinned one. Remedies, both required:
- Build every venv with a clean environment: `env -u PYTHONPATH <base-python> -m venv .venv`
  and `env -u PYTHONPATH .venv/Scripts/python.exe -m pip install ...`. Verify with
  `env -u PYTHONPATH .venv/Scripts/python.exe -m pip list`.
- In the MCP `env:` block, set `PYTHONPATH` explicitly to that server's own
  `Lib/site-packages`, so the launched child cannot inherit the agent's tree. Without
  this the v1 server dies with `ModuleNotFoundError: mcp.server.fastmcp` — the agent's
  SDK is a *newer generation* than the pin the code needs.

**2. Child stdout defaults to cp1252, so any non-ASCII print kills the server.** A
banner like `print("\U0001f996 Starting ...")` raises
`UnicodeEncodeError: 'charmap' codec can't encode character` during `__main__`,
before `mcp.run()` — the client only sees `MCPError: Connection closed`. Set
`PYTHONUTF8: '1'` and `PYTHONIOENCODING: utf-8` in the MCP `env:` block. Do this for
every server, not just the one that crashed: the next banner emoji is a latent bug.

**3. Interpreter and script paths change shape.** `bin/python` becomes
`Scripts/python.exe`; keep `command:` and `args:` as absolute Windows paths. Rebuild
the venv rather than copying the source box's `.venv` across (Linux binaries).

Read the failure from the right place: Hermes logs the child's stderr tail and writes
the full stream to `profiles/<name>/logs/mcp-stderr.log`. `hermes -p <profile> mcp test
<server>` reports `Connection closed` without the cause — the real traceback is in
that file. A server that imports cleanly and answers a manual stdio probe can still
fail here, so probe *and* run `mcp test` under the real profile before claiming a port.

## Secrets: the honest boundary

When the user asks you to "copy the auth", the correct move is NOT to read secret
values out of the source `.env` into a transcript. Name exactly which credentials
the user must fetch themselves (panel UI, author account, etc.), where they go on
the new box, and offer — as an explicit, owner-authorized action — to move the
env-store entries + key files over a tunnel **without printing values**. Do not do
that move silently; get the go-ahead first.

**Do not copy the whole source `.env`.** It looks small by line count but is
mostly comments and unrelated credentials, and most of it is box-specific: the
platform bot token and channel/user allowlists bind to the *old* host's bot,
`TERMINAL_*`/`BROWSER_*`/debug flags are per-machine tuning, and other services'
keys widen blast radius for no benefit to the server you're porting. Grep the
source `.env` for the key **names** the server needs, copy only those, and say so.
A `grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' .env` gives the name list without values.

When you do move values: stream them to a scratch file, write the needed subset
out at mode 600 in the workspace, scrub the full copy immediately, and filter the
final grep for real prefixes so a placeholder like `ptlc_<EXAMPLE>` in docs doesn't read
as a leaked secret.

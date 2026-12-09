# "The bot says web_search isn't available here" — wiring vs. model refusal

Verified VeltSupport 2026-07-12. Operator report: the bot tells users
"web_search / web_extract aren't wired up in this Discord session, I only
have the vonix_* tools." Operator insists "there has to be something we
built wrong blocking it." **In the verified case, nothing was built wrong —
the web tools were fully functional and the MODEL was refusing to call a
tool it demonstrably had in its schema.** Do not start rebuilding the trust
gate. Prove each layer bottom-up first.

## The 4-layer ground-truth ladder (run in order, cheapest first)

Each rung either clears web tools or finds the real break. Do NOT skip a
rung — the visible symptom (model says "no web tool") is at the top, the
truth is usually two rungs down.

### Rung 1 — Is web_search in the ALLOWLIST and toolset?
- `trust_gate_public.allowed_tools` in config.yaml must list `web_search` +
  `web_extract`. The plugin's own default allowlist (grep `__init__.py` for
  `"allowed_tools"`) must too. If config sets `allowed_tools`, it REPLACES
  the plugin default — a partial list silently strips web tools.
- `agent.toolsets` (allowlist) must include `web`; `agent.disabled_toolsets`
  must NOT contain `web`.
- verify.sh "PASS allow web_search" lines only prove the GATE would allow a
  call — they do NOT prove the tool is in the model's schema or that it runs.

### Rung 2 — Is web_search in the ACTUAL tool schema sent to the model?
The request dumps under `$HERMES_HOME/sessions/request_dump_*.json` contain
the exact `tools` array. Parse the newest and check membership:

```python
import json
d = json.load(open(NEWEST_DUMP))
def find_tools(o):
    if isinstance(o, dict):
        if isinstance(o.get("tools"), list): return o["tools"]
        for v in o.values():
            r = find_tools(v)
            if r is not None: return r
    if isinstance(o, list):
        for v in o:
            r = find_tools(v)
            if r is not None: return r
    return None
names = [(t.get("function") or {}).get("name") or t.get("name")
         for t in (find_tools(d) or [])]
print("web_search present:", "web_search" in names, "| total:", len(names))
```

**Pitfall:** dumps may be sampled/disabled, so the "newest" dump can be
hours/days old. It proves web_search WAS in the schema at that time, not
necessarily this minute. Cross-check with Rung 3.

### Rung 3 — Is the web BACKEND actually available at runtime?
`web.backend: firecrawl` + `web.use_gateway: true` means firecrawl routes
through the **Nous managed Tool Gateway**, NOT a local key. So
`Firecrawl (not set)` in `hermes config show` is EXPECTED and fine.
`is_available()` → `check_firecrawl_api_key()` →
`_has_direct_firecrawl_config() or _is_tool_gateway_ready()`.

**THE LOAD-BEARING TRAP:** `_is_tool_gateway_ready()` resolves a **Nous
OAuth access token** via `tools.web_tools._peek_nous_access_token()`. That
token comes from `hermes auth` (auth.json / credential pool), **NOT** from a
`NOUS_API_KEY` env var. So:
- A probe run with **system python** (missing `httpx` etc.) → import errors
  or `is_tool_gateway_ready: False` → you WRONGLY conclude the backend is
  dead.
- The SAME probe run with the **Hermes venv python**
  (`/usr/local/lib/hermes-agent/venv/bin/python`) → `is_tool_gateway_ready:
  True`, `nous access token resolves: True`, `is_available: True`.

**Always run availability/execution probes with the venv python, sourcing
the service `.env`, as the service user.** Env vars `NOUS_API_KEY`,
`FIRECRAWL_API_KEY`, `FIRECRAWL_GATEWAY_URL`, `TOOL_GATEWAY_*` can ALL be
unset and web tools still work off the OAuth token. See
`scripts/web-tool-availability-probe.py`.

**Second false-negative trap (verified 2026-07-12): load plugins FIRST.**
A standalone `model_tools.get_tool_definitions(...)` or
`registry.get_definitions({"web_search",...})` call returns **0 tools / the
set WITHOUT web_search** if you did not load the plugin manager first — the
web provider and `vonix_*` tools register at plugin-discovery time, and an
exclusive `toolsets: [...]` allowlist can empty the set entirely in
isolation. This is a TEST artifact, not the deployment (the live gateway
loads plugins). Always run before resolving/probing:
```python
from hermes_cli.plugins import get_plugin_manager
get_plugin_manager().discover_and_load(force=True)
```
Only then are `check_web_api_key()` / `registry.get_definitions(...)`
authoritative. In this session the momentary "0 tools" result looked like
the smoking gun; it was purely the missing plugin-load step.

### Rung 4 — Does a LIVE search actually return results?
The only conclusive test. Call the provider directly and confirm real data
comes back — see `scripts/web-tool-live-search-probe.py`. If this returns
`success: True` with result rows, the web wiring is 100% functional and the
problem is NOT configuration.

## If all 4 rungs pass, it's the MODEL, not the wiring

Verified fingerprint: primary model returns HTTP 404 on every call
(e.g. an `nvidia` model id carrying a bogus `:free` suffix that the endpoint
doesn't publish — `curl <base_url>/v1/models` lists the real ids), Hermes
exhausts 3 retries, falls back to a reasoning-heavy model, and THAT model
narrates "I only have the vonix_* tools" despite `web_search` being in its
schema. Both the CLI (`hermes chat -q "use web_search ..."`) and Discord
paths reproduce it identically.

At this point the fixes are model-side (correct the primary model id / pick
a fallback that lands tool calls) or a `pre_llm_call` forcing nudge
("you HAVE web_search/web_extract; never tell users they aren't available").
**If the operator has told you not to touch the model, STOP here and report
the proven verdict — do not keep rebuilding the gate.** The deliverable when
the operator is skeptical is the live-search proof from Rung 4, not another
config edit.

## Operator-interaction lesson

When the operator says "quit changing my model" / "it works" / "there has to
be something we built wrong," they are (a) protecting an intentional
OAuth-authenticated model choice and (b) asking for PROOF, not more edits.
Answer with the bottom-up ladder and the live-execution result. Revert any
speculative model edits immediately and restore file ownership
(`chown <svcuser>:<svcuser>`, `chmod 600`, `sudo -u <svcuser> head -1` probe)
since `patch`/`write_file` run as root.

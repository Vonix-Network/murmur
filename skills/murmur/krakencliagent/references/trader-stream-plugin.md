# `trader-stream` plugin — live Discord narration of the brain's tool stream

Shipped v0.4.0 (2026-06-25). Tradurai-style "thinking out loud" — every tool use during a brain wake emits a one-line Discord post, sandwiched between a wake header and a `decision in Ns` footer. Operator preference is explicit and stated multiple times: **brain reasoning must be visible as a Discord post stream, not just a final embed**.

## What it is

A Hermes plugin at `~/.hermes/plugins/trader-stream/` (also baked into the trader distribution at `~/.hermes/profiles/trader/plugins/trader-stream/`). Two files:

- `plugin.yaml` — manifest (`hooks: [post_tool_call, on_session_start, on_session_end]`)
- `__init__.py` — hook implementations + Discord transport

Registered hooks:
- `on_session_start(session_id=...)` — initialize per-session state (started_at, last_post_at, tool_count, header_sent=False). Header is NOT sent here — would post empty headers for sessions that never use a tool (zero-pending-request cron early exit).
- `post_tool_call(function_name=..., function_args=..., result=..., session_id=..., duration_ms=..., ...)` — narrate. First call in a session lazily sends the header. Then one line per call.
- `on_session_end(session_id=...)` — close the embed with `└ 🎯 decision in Ns · N tool calls`. Skips if header was never sent.

## Scoping

```python
def _is_trader_session() -> bool:
    return (os.environ.get("HERMES_PROFILE") or "").strip().lower() == "trader"
```

Every hook short-circuits on profile mismatch. No interference with any other Hermes profile on the same box.

## Transport (auto-detect, priority order)

```python
def _have_transport() -> bool:
    return bool(
        os.environ.get("DISCORD_STREAM_WEBHOOK_URL")
        or (os.environ.get("DISCORD_BOT_TOKEN")
            and (os.environ.get("DISCORD_DM_USER_ID") or os.environ.get("DISCORD_STREAM_CHANNEL_ID")))
    )
```

1. **Webhook URL** — `DISCORD_STREAM_WEBHOOK_URL`. Simplest; no bot token needed.
2. **Bot DM** — `DISCORD_BOT_TOKEN + DISCORD_DM_USER_ID`. The live path on servercheap because it reuses the existing trader Discord env (`TraderNotifier` already uses this pair for the decision firehose). Opens DM channel via `POST /users/@me/channels` (idempotent on Discord side).
3. **Bot channel** — `DISCORD_BOT_TOKEN + DISCORD_STREAM_CHANNEL_ID`. Use when streaming to a shared ops channel instead of DM.

None set → plugin no-ops silently (logged once at session start as `_have_transport()=False`). Failure-open everywhere: any HTTP / parse / network exception is swallowed via `logger.debug("trader_stream_post_failed: %s", e)` so a Discord 429 or transient outage never breaks the brain's tick.

## Stream format

```
🧠 brain wake · session abc12345
├ 🧭 session_search — "Kraken trader v0.3.1" → 3 hits
├ 💾 memory `add` — "S/USD rejected at resistance 3x — fade bias" → ok
├ 🌐 web_search — "Kraken Pro spot fees 2026" → 5 results (2.8s)
└ 🎯 decision in 31.4s · 3 tool calls
```

Header truncates session_id to 8 chars (enough to correlate, short enough to skim). Each tool line uses tree-drawing chars `├` / `└` for the visual flow. Duration tail (`(2.8s)`) only renders for slow calls (>1500ms) to avoid noise.

## Narrated tools

```python
NARRATED_TOOLS = {
    "memory", "session_search", "web_search", "web_extract",
    "skill_view", "skills_list", "read_file", "search_files",
    "write_file", "patch", "terminal", "vision_analyze", "delegate_task",
}
TOOL_EMOJI = {
    "memory": "💾", "session_search": "🧭", "web_search": "🌐",
    "web_extract": "📰", "skill_view": "📜", "skills_list": "📚",
    "read_file": "📄", "search_files": "🔎", "write_file": "✏️",
    "terminal": "⚙️", "patch": "🩹", "vision_analyze": "👁️",
    "delegate_task": "🤝",
}
```

Everything not in the set is silent (decide, etc. — too noisy). Adding a new narrated tool = one line edit to both dicts. No LLM retraining, no skill rewrite.

## Per-tool formatter

Each tool has a custom `_summarize_args(tool, args)` and `_summarize_result(tool, result)`. The key shapes (truncate to ~70 chars each, single line, no newlines):

| Tool | Args summary | Result summary |
|---|---|---|
| `memory` | `` `add` — "content..." `` | `→ ok` / `→ error_msg` |
| `session_search` | `"query"` | `→ N hits` |
| `web_search` / `web_extract` | `"query"` | `→ N results` / `→ N extracted` |
| `skill_view` | `` `skill-name` `` | `→ loaded` |
| `read_file` / `write_file` / `patch` | `` `path/to/file` `` | (none) |
| `search_files` | `` pattern=`...` `` | (none) |
| `terminal` | `` `command...` `` | `→ exit=N` |
| `vision_analyze` | `"question"` | (none) |
| `delegate_task` | `"goal"` | (none) |

Generic fallback for any dict result with `"error"` key: `→ err message`.

## Throttling

```python
DEFAULT_MIN_POST_GAP_MS = 350
```

If a brain calls 5 tools in rapid succession, a `time.sleep()` enforces 350ms between Discord posts. This is well under Discord's documented 5 req/2s per-webhook ceiling but conservative enough to avoid edge-case rate-limit responses on busy days. The typical brain wake uses 3-6 tools across 30-60s, so throttling rarely kicks in.

## Distribution packaging

The plugin ships with the trader profile distribution:

- Plugin code at `~/.hermes/profiles/trader/plugins/trader-stream/__init__.py` + `plugin.yaml`
- `distribution.yaml` lists `plugins/trader-stream/` AND `config.yaml` in `distribution_owned:`
- `~/.hermes/profiles/trader/config.yaml` has `plugins.enabled: [trader-stream, trust-gate]`

So a fresh `hermes profile install github.com/WeedMeister/trader-distribution` (or local-dir variant) on another box pulls the plugin code AND the `enabled` flag. No manual `hermes plugins install` step needed.

## Enabling the plugin (existing profile)

`hermes config set plugins.enabled` strips YAML list structure into a literal string — broken for our shape. Edit `config.yaml` directly:

```python
python3 << 'PYEOF'
import yaml
p = '/root/.hermes/config.yaml'
c = yaml.safe_load(open(p))
plugins = c.setdefault('plugins', {})
enabled = plugins.setdefault('enabled', [])
if 'trader-stream' not in enabled:
    enabled.append('trader-stream')
yaml.safe_dump(c, open(p,'w'), sort_keys=False, default_flow_style=False)
print('enabled:', enabled)
PYEOF
```

Verify: `hermes plugins list | grep trader-stream` should show `enabled | 1.0.0 | user`. Plugins reload on next session/subprocess start — no daemon restart needed for `hermes -z` invocations.

## Verification recipe

1. Plugin loads: `hermes plugins list | grep trader-stream` shows `enabled`.
2. Hook registers: `_PLUGIN_HOOKS` lookup via the hermes-plugin-authoring scripted verifier (or inline import + `register()` call).
3. Direct simulation: instantiate the module, set `HERMES_PROFILE=trader` + `DISCORD_STREAM_WEBHOOK_URL=https://httpbin.org/post` in env, call `on_session_start` → `post_tool_call` ×3 → `on_session_end`. httpbin returns 200; webhook is the smoke test that the transport works.
4. E2E: dispatch a real `hermes -z` invocation through `run_tick.sh` (or a shell that sources both env files) with a prompt that forces a narrated tool use (e.g. `'Use session_search with query="trader" to find past sessions. Report only the count.'`). Operator should see header + line in DM. Visual verification only — the plugin doesn't log "post sent" to disk on the success path.

## Common failure modes

- **Plugin enabled, no posts.** Almost always env-routing: the `hermes -z` subprocess didn't inherit `DISCORD_BOT_TOKEN` / `DISCORD_DM_USER_ID`. Test by running the probe through `run_tick.sh` (which sources both `.env` files explicitly) — if posts arrive then, the issue is whoever's invoking the subprocess isn't sourcing env first.
- **Header but no tool lines.** Either the narrated tool isn't in `NARRATED_TOOLS` (check the set), OR the brain's wake never actually called a narrated tool (read the `hermes -z` stdout to confirm tool use happened).
- **Posts arrive but tree chars `├ └` look ugly.** Discord renders box-drawing chars correctly in DM and most channels; if it doesn't, check the receiving client (mobile Discord has occasionally rendered them as squares). Not a plugin bug.
- **Posts arrive double / out of order.** Lock contention in `_state_lock`. Shouldn't happen since each `hermes -z` is its own subprocess, but if Hermes ever spawns concurrent hooks in the same process, the `_session_state` dict is keyed on `session_id` so cross-talk should be impossible. If you see double-posts, check whether the host has multiple Hermes profiles inadvertently routing to the same `DISCORD_DM_USER_ID`.

## Why an observer plugin, not a brain tool

Considered: register a `narrate` tool the brain explicitly calls. Rejected because:
1. Adds a prompt-tax (brain must remember to call it; missed calls = missing narration).
2. Adds a failure mode (brain calls `narrate` with malformed args; tool errors; brain rationalizes the error in its next thinking step; rabbit hole).
3. Operator preference is "thinking out loud" — implies side-channel observation, NOT explicit narration the brain has to do.

Observer side-channel pattern (this plugin) wins on all three: zero prompt tax, zero failure modes inside decision logic, and matches the operator's mental model. The pattern generalizes — see `hermes-plugin-authoring` for the broader observer-vs-gate distinction.

## Rollback

Three escalation levels:

1. **Quiet it temporarily**: unset the Discord env vars in `.env`. Plugin no-ops on next subprocess.
2. **Disable the plugin**: remove `trader-stream` from `plugins.enabled` in `~/.hermes/config.yaml`. Plugin code stays on disk for re-enable.
3. **Full revert**: delete `~/.hermes/plugins/trader-stream/` and `~/.hermes/profiles/trader/plugins/trader-stream/`, remove `config.yaml` entry. Distribution `git reset --hard <v0.3.1-sha>`. Plugin gone.

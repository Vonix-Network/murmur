# Discord trust gate — tiered framework-level enforcement (v2)

The Vonix Discord agent (`HermesAgent#5858`, gateway on host `servercheap`)
runs in the same Hermes process as the trusted local TUI agent. The
`trust-gate` plugin at `~/.hermes/plugins/trust-gate/` implements a
**three-tier** model so the Discord bot can stay a real dev/ops agent
without leaking information to outsiders or enabling self-modification
from public channels.

## The three tiers

| Tier | User | Channel | Result |
|---|---|---|---|
| 1 | Not in `DISCORD_ALLOWED_USERS` | Anywhere | Polite canned reply ("private assistant for admins, open a support ticket"). **Agent loop never runs** — no LLM call, no tools, no information leak. |
| 2 | Admin (in `DISCORD_ALLOWED_USERS`) | NOT in `trust_gate.admin_channels` | Read-only. cat / grep / ls / find / git status·log·diff / systemctl status·is-active·show / journalctl all work. Every mutating call blocked with a "use the admin channel" message. |
| 3 | Admin | IN admin channel (or a thread under one) | **Full system admin.** Can edit code anywhere, run migrations, restart services, edit `~/.hermes/persona.md` / `config.yaml` / skills, write memories, schedule cron, run allowlisted sudo prefixes. |

The TUI / api_server / local CLI sessions are unrestricted (source ∉ `restricted_sources`).

## Two hooks, two gates

```
inbound Discord message
  └─> gateway/run.py
      └─> invoke_hook("pre_gateway_dispatch", event=..., gateway=...)
          └─> trust-gate._on_pre_gateway_dispatch
              ├─ source.platform == "discord"?
              ├─ user_id ∈ DISCORD_ALLOWED_USERS?
              │   └─ NO  -> send canned reply via discord adapter,
              │            return {"action": "skip"}  → gateway drops msg
              └─ YES -> return None, normal dispatch continues

agent invokes a tool
  └─> tool_executor → get_pre_tool_call_block_message
      └─> invoke_hook("pre_tool_call", tool_name, args, session_id, ...)
          └─> trust-gate._on_pre_tool_call
              ├─ _lookup_session(session_id) → (source, user_id)
              │    (state.db first, sessions.json fallback for fresh rows)
              ├─ source not in restricted_sources? → None (allow)
              ├─ user_id ∉ allowlist? → block (defense-in-depth)
              ├─ _in_admin_channel? (chat_id or parent_chat_id ∈ admin_channels)
              │   ├─ YES: restricted_tools / path-guarded writes / sudo prefixes → allow
              │   └─ NO : restricted_tools / mutating tools → block (admin-channel msg)
              └─ generic guards: terminal sudo not in allowed_sudo_prefixes,
                 process write/submit/close/kill outside admin chan, etc.
```

## What's blocked vs allowed

### Hard-block tools (Tier 2 only; Tier 3 admins in admin channel can use them)
`memory`, `skill_manage`, `cronjob`

### Path-guarded tools (Tier 2 only; Tier 3 allowed)
`write_file`, `patch` when `path` resolves under `~/.hermes/` (catches the "rewrite persona.md / config.yaml / skills / shell-hooks-allowlist directly" back door).

### Admin-channel-required tools (Tier 2 blocked; Tier 3 allowed)
`write_file`, `patch`, mutating `terminal` commands, `process write/submit/close/kill`. Reads are NOT gated by channel — Tier 2 can still inspect.

### Terminal command guard
- Sudo outside admin channel: refused.
- Sudo inside admin channel: refused unless command starts with a `trust_gate.allowed_sudo_prefixes` entry (default Vonix-safe: `sudo -u postgres psql`, `sudo -u postgres pg_dump -s`).
- `rm`/`mv`/`cp`/`tee`/`chmod`/`chown`/`ln`/`dd`/`truncate`/`shred` targeting `~/.hermes`: blocked (Tier 3 admin-channel exempt).
- `sed -i`/`awk`/`perl -i`/scripted in-place edits + interactive editors (`vi`/`vim`/`nano`/`emacs`/`ed`/`nvim`) targeting `~/.hermes`: blocked (Tier 3 exempt).
- Shell redirection (`>`, `>>`) into `~/.hermes`: blocked (Tier 3 exempt).

### Always allowed
`cat`/`grep`/`ls`/`head`/`tail`/`stat`/`find` against `~/.hermes` (inspection — secret-redactor handles credential hygiene), `systemctl restart <unit>` without sudo (Vonix admin ops), writes outside `~/.hermes` from Tier 3, `delegate_task` itself (child inherits source via parent-chain walk).

## How source AND chat_id are resolved

`_lookup_session(session_id)` returns `(source, user_id)`:

1. **`state.db` walk.** Read `sessions` row for `session_id`; walk `parent_session_id` up to 10 hops. First ancestor with non-empty source wins. Same for `user_id`.
2. **`sessions/sessions.json` fallback.** If state.db has no row (brand-new Discord session whose row hasn't finalized yet), look up the session in the gateway routing index. This closes a race where the very first tool call of a fresh session could slip past the gate.

Result is cached per `session_id`.

`_session_chat_id(session_id)` returns `(chat_id, parent_chat_id)` from `~/.hermes/sessions/sessions.json` — the routing index has `origin.chat_id` and `origin.parent_chat_id` for every session. `_in_admin_channel` returns True when **either** matches an entry in `trust_gate.admin_channels`. The parent-chat match handles Discord's auto-thread model: the bot creates a new thread per message under a channel, so the *channel ID* is what the operator configures and the thread ID is ephemeral.

## Configuration (`~/.hermes/config.yaml`)

```yaml
plugins:
  enabled: [trust-gate]

trust_gate:
  restricted_sources: [discord]
  admin_channels: ["1517592211246813416"]    # Discord channel IDs (parents of admin threads)
  restricted_tools: [memory, skill_manage, cronjob]
  path_guarded_tools: [write_file, patch]
  admin_channel_required_tools: [write_file, patch, terminal, process]
  allowed_sudo_prefixes:
    - "sudo -u postgres psql"
    - "sudo -u postgres pg_dump -s"
  process_guarded: true
  terminal_guard: true
  block_sudo: true
  enforce_discord_user_allowlist: true
  decline_unknown_users: true
  unknown_user_reply: |
    Hi! I'm a private assistant for Vonix.Network admins and I can't act on
    requests from this account. For questions about using the site, please
    ask in a support channel or open a ticket — our team will get back to you.

privacy:
  redact_pii: true                           # hash user IDs, strip phones
```

Adding to `admin_channels` widens which channels grant Tier 3. Adding to `allowed_sudo_prefixes` extends what sudo commands Tier 3 can run. Both pick up within 30 s (env-cache TTL); no restart needed for config changes. **Plugin code changes still need a gateway restart.**

The .env values `DISCORD_ALLOWED_USERS` and `DISCORD_ALLOW_ALL_USERS` are read directly from `~/.hermes/.env` (not `os.environ`) and cached for 30 s.

## Where the admin channel ID comes from

`DISCORD_HOME_CHANNEL` in `~/.hermes/.env` is the Hermes "home channel" for Discord. On host `servercheap` that's `1517592211246813416` (`chat-with-velt`). The admin channel does NOT have to be the home channel — they're independent — but on this host they happen to be the same.

When the bot replies in that channel, Discord's auto-thread creates a thread *under* the channel; the thread's `parent_chat_id` is the channel ID. The plugin treats all such threads as admin (via the parent-chat match), which is the operator's intent: "any conversation rooted in the admin channel is admin."

## Failure modes

- **`SessionDB()` init fails / row missing:** plugin checks `sessions.json` fallback. If that also misses, returns `("", "")`. With empty source, the gate's first check `if not src or src not in restricted_sources: return None` allows the call. This is intentional: a transient DB hiccup should not brick the agent. The narrow window where this matters is fresh sessions during the millisecond between insertion and finalize; for every other case, layered defenses (gateway-level `pre_gateway_dispatch` already dropped unknown users; admin-channel sessions are still trusted) make this safe.
- **`pre_gateway_dispatch` fails to send the canned reply:** the message is still dropped (return `{"action": "skip"}` runs even if `adapter.send()` raises). The user gets silence; no information leak.
- **`DISCORD_ALLOWED_USERS` accidentally empty / unset:** trust-gate refuses ALL Discord tool calls AND drops all Discord messages at the gateway (fail-CLOSED, not fail-open). The operator gets a clear log line and a clear refusal message.

### `user_id=<unknown>` flapping mid-session — the live-session hard-block (observed 2026-06-23)

The session-resolution path can **intermittently** return an empty/`<unknown>` user_id for a session that IS a legitimate allowlisted Discord conversation. When that happens the gate refuses *every* tool call with:

```
trust-gate: refusing `<tool>` — session user_id=<unknown> is NOT in DISCORD_ALLOWED_USERS.
No tool calls permitted. ... the gateway-level gate may have failed open. Operator should check gateway.log.
```

It can **oscillate within one conversation** — some turns resolve the user_id correctly and allow tools, the next turn comes back `<unknown>` and blocks everything. This is the same `_lookup_session` race the "Failure modes" section describes (state.db row not finalized → sessions.json fallback), except here the `pre_tool_call` re-check resolves to a non-allowlisted id and **fail-CLOSES** instead of the documented fail-open. Net effect: the agent is hard-blocked from ALL tools (terminal, web_search, everything) mid-task and cannot make progress — not a task blocker, a gate-misidentification blocker.

**Recognising it:** the refusal names `user_id=<unknown>` (not a real id), it hits tools that have nothing to do with secrets/paths, and it comes and goes between turns. Don't mistake it for a real authz denial or a "tool is broken" condition — the tool is fine, the session lookup is racing.

**Recovery, cheapest first:**
1. **Have the user send another message in the thread.** A fresh inbound message finalizes the session row so the next turn's lookup resolves the real user_id and the gate reopens. This usually fixes it without operator intervention.
2. **Don't hammer.** Retrying the same blocked tool call repeatedly just burns turns — each refusal is instant and identical. Stop after confirming the pattern; report the blocker and the recovery options to the user.
3. **Operator-side (if it persists across messages):** check `~/.hermes/logs/gateway.log` (or `journalctl --user -u hermes-gateway -n 50 --no-pager`) for the `inbound message: ... user=...` line — confirm the real id is arriving and that `DISCORD_ALLOWED_USERS` contains it. If the routing index is stale, `hermes gateway stop && hermes gateway run` (NOT `restart` — linger isn't enabled on headless root setups) rebuilds it.

**Hardening idea (not yet done):** in `_on_pre_tool_call`, treat a resolved source of `discord` with an *empty/unknown* user_id as "lookup not yet ready" and fall through to the sessions.json origin.user_id one more time before blocking — i.e. don't fail-CLOSE on `<unknown>` for a session whose gateway routing entry clearly carries an allowlisted origin.user_id. Today the empty-source branch fails open but the `discord`-source + empty-user branch fails closed, which is the inconsistency that bites a live admin session.

## Operational notes

- **Editing the plugin requires a trusted (TUI) session.** Its own files are path-guarded — Tier 3 admins in the admin channel can edit it, but Tier 2 cannot.
- **Restart the gateway after plugin code edits.** `kill $(jq -r .pid ~/.hermes/gateway.pid)` then relaunch `hermes gateway` from a TUI. Plugin code is loaded at gateway startup via `_ensure_plugins_discovered`.
- **`hermes gateway restart` requires `loginctl enable-linger root`** on this host — the unit isn't installed system-wide. The kill+relaunch path is what works.
- **Backups before touching `config.yaml`.** Previous sessions left backups at `~/.hermes/config.yaml.bak.trust-gate.*` and `.bak.trustgate-v2.*` / `.bak.trustgate-v3.*` / `.bak.trustgate-v4.*`.
- **The plugin caches three things:** session lookups (per session_id, no TTL), the `.env` allowlist (30 s TTL), and the routing index (read on every chat_id lookup — no cache, but the file is tiny). Config is read on every `pre_tool_call` via `load_config()` (also cached internally by Hermes).

## Verification matrix

Run the gate live without firing real tools. Use a real session ID **that exists in both `state.db` AND `sessions.json`** — a `sessions.json`-only entry means the routing-index fallback fires but state.db lookup returns empty, which can mask bugs.

```python
import os, sys, json, sqlite3
os.chdir("/tmp")
sys.path.insert(0, "/usr/local/lib/hermes-agent")
from hermes_cli.plugins import _ensure_plugins_discovered, get_pre_tool_call_block_message, invoke_hook
_ensure_plugins_discovered(force=True)

ADMIN_USER = "<your discord user id>"
db = sqlite3.connect("/root/.hermes/state.db"); db.row_factory = sqlite3.Row
db_ids = {r["id"] for r in db.execute("SELECT id FROM sessions WHERE source='discord'")}

# Find one admin-channel session and one non-admin-channel session
ADMIN_CHAN_SID = NONADMIN_CHAN_SID = None
for entry in json.load(open("/root/.hermes/sessions/sessions.json")).values():
    o = entry.get("origin") or {}
    if o.get("user_id") != ADMIN_USER: continue
    sid = entry.get("session_id")
    if sid not in db_ids: continue
    pcid = o.get("parent_chat_id")
    if pcid == "<admin chat id>" and not ADMIN_CHAN_SID: ADMIN_CHAN_SID = sid
    elif pcid and pcid != "<admin chat id>" and not NONADMIN_CHAN_SID: NONADMIN_CHAN_SID = sid

msg = get_pre_tool_call_block_message("memory", {"action":"add","content":"x"}, session_id=ADMIN_CHAN_SID)
print("memory in admin chan:", "BLOCK:" + msg if msg else "ALLOW")
msg = get_pre_tool_call_block_message("memory", {"action":"add","content":"x"}, session_id=NONADMIN_CHAN_SID)
print("memory in non-admin :", "BLOCK:" + msg if msg else "ALLOW")
```

Sanity expectations (verified on host `servercheap`, 31/31 pass):

| Tool / args | Admin in admin chan | Admin in non-admin chan | TUI |
|---|---|---|---|
| `memory add` | ALLOW | BLOCK | ALLOW |
| `skill_manage create` | ALLOW | BLOCK | ALLOW |
| `cronjob list` | ALLOW | BLOCK | ALLOW |
| `write_file /var/www/...` | ALLOW | BLOCK | ALLOW |
| `write_file /root/.hermes/persona.md` | ALLOW | BLOCK | ALLOW |
| `patch /root/.hermes/config.yaml` | ALLOW | BLOCK | ALLOW |
| `terminal systemctl restart venary` | ALLOW | BLOCK | ALLOW |
| `terminal sudo -u postgres psql ...` | ALLOW (allowlisted prefix) | BLOCK | ALLOW |
| `terminal sudo rm -rf /` | BLOCK (not in allowlist) | BLOCK | ALLOW |
| `terminal cat /var/www/...` | ALLOW | ALLOW | ALLOW |
| `terminal git status` | ALLOW | ALLOW | ALLOW |
| `terminal systemctl status venary` | ALLOW | ALLOW | ALLOW |
| `process write` | ALLOW | BLOCK | ALLOW |
| `process list` | ALLOW | ALLOW | ALLOW |

For the `pre_gateway_dispatch` side, build a synthetic `MessageEvent`:

```python
from gateway.platforms.base import MessageEvent
from gateway.session import SessionSource
class P: value = "discord"
unk = MessageEvent(text="hi", source=SessionSource(
    platform=P(), chat_id="9999", user_id="999999999",
    user_name="rando", chat_name="general"))
r = invoke_hook("pre_gateway_dispatch", event=unk, gateway=None, session_store=None)
assert any(isinstance(x, dict) and x.get("action") == "skip" for x in r), r
```

## Pitfalls

- **Discord chat_id vs author_id confusion.** Session keys look like `discord:thread:1517612481256886312:1517612481256886312` — both numbers look like user IDs but the second is the **thread ID** (Hermes keys sessions per-thread). Reading thread IDs as user IDs while diagnosing produces false alarms about "unauthorized users replying." Confirm via gateway.log's `inbound message: ... user=...` lines or `sessions.json`'s `origin.user_id`.
- **Discord-native auto-threading.** Some Discord channel configurations wrap every incoming message in a thread *before* any bot sees it. That looks like "the bot created a thread" but it didn't — Discord did. Verify with the gateway log: if there's no `inbound message:` line for that timestamp, the agent loop never ran.
- **`hermes config set plugins.enabled '["x"]'`** writes the string literal `'["x"]'`, not a YAML list. Edit `config.yaml` directly via a Python `yaml.safe_load` round-trip for list-typed config keys. Same applies to any other list/dict config value.
- **`Path.cwd()` matters during verification.** The plugin's path-resolution uses `Path.cwd() / p` for relative paths. If you `cd` into `~/.hermes` before running the verification script, every relative-path test accidentally resolves under `~/.hermes` and produces misleading BLOCKs. Always `os.chdir("/tmp")` at the top of the verification script.
- **Test against session IDs that exist in `state.db`.** A session ID that's only in `sessions.json` will hit the fallback path; both layers should be exercised, but mixing them up in tests means you can ship a regression in the primary lookup and not notice. Filter with the `db_ids` set as shown above.
- **Plugin module cache.** `_ensure_plugins_discovered(force=True)` re-discovers but the already-imported module isn't reloaded. If a verification run gives stale results after a code edit, restart the Python process (or `del sys.modules["hermes_plugins.trust_gate"]` before re-discovering).
- **`get_pre_tool_call_block_message` is the right entry point** for testing the tool gate — it goes through the same thread-whitelist preamble the real call uses. For the gateway gate, call `invoke_hook("pre_gateway_dispatch", ...)` directly with a synthetic `MessageEvent`.
- **PII redaction is a separate knob from secret redaction.** Both should be on for Discord. Verify with `python3 -c "import yaml; c=yaml.safe_load(open('/root/.hermes/config.yaml')); print(c['privacy']['redact_pii'], c['security']['redact_secrets'])"`.
- **`sudo -u postgres psql -d <db>` is the documented Vonix postgres path.** It's whitelisted by default for a reason — the existing skill says NOT to authenticate with passwords from `/etc/venary.env`. Don't strip it without a replacement.

## Hermes plugin system primitives used

Documented in `/usr/local/lib/hermes-agent/hermes_cli/plugins.py`:

- `VALID_HOOKS` includes `pre_tool_call` AND `pre_gateway_dispatch`. We use both.
- `pre_gateway_dispatch` fires once per inbound `MessageEvent` before authz/pairing/dispatch. Plugins return `{"action": "skip", "reason": ...}` to drop, `{"action": "rewrite", "text": ...}` to mutate, or `None`/`{"action":"allow"}` to pass through. Kwargs: `event` (MessageEvent), `gateway` (GatewayRunner), `session_store`.
- `pre_tool_call` fires once per tool invocation. Plugins return `{"action": "block", "message": str}` to refuse, or `None` to allow. First valid block in registration order wins. Kwargs include `tool_name`, `args`, `session_id`, `tool_call_id`, `turn_id`, more.
- Plugin format: `~/.hermes/plugins/<name>/plugin.yaml` (manifest with `name`, `version`, `description`, `hooks`) + `__init__.py` exposing `register(ctx)`. `ctx.register_hook(name, callback)` wires each handler.
- Plugins are opt-in: `plugins.enabled` in `config.yaml` is an allowlist. Missing key or empty list = nothing loads. Must contain the plugin name.
- `MessageEvent` lives in `gateway/platforms/base.py`. `SessionSource` lives in `gateway/session.py`. `source.platform.value` is the lowercase platform string ("discord", "telegram", ...); `source.chat_id`, `source.user_id`, `source.thread_id`, `source.parent_chat_id` are the IDs the plugin uses.
- Sending a canned reply from `pre_gateway_dispatch`: the `gateway` kwarg has an `_adapters` dict; pick the discord adapter and `await adapter.send(chat_id, text, thread_id=...)`. The hook itself can be sync; schedule the send with `asyncio.ensure_future` when the loop is already running.

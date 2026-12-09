---
name: hermes-discord-member-events
description: Add join/leave/boost announcements to a Hermes Discord bot.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: discord
---

<!-- provenance: hermes-oro:discord/hermes-discord-member-events sha256:608605281ead4299; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hermes Discord member events (join / leave / boost)

Use when a Hermes-hosted Discord bot must announce joins, leaves, or boosts.

## Why it does not work out of the box

Two independent gates, and **both** must be open:

1. **Bot-side intent, Developer Portal.** Server Members is a privileged intent. If it is
   off, Discord *accepts the connection* and simply never delivers
   `GUILD_MEMBER_ADD`/`GUILD_MEMBER_REMOVE`. There is no error — the feature just does
   nothing. Check the app's own flags rather than assuming:
   `GET /oauth2/applications/@me` → `flags & (1 << 15)` is Server Members.
2. **Adapter-side request.** Hermes' bundled adapter only *requests* the intent when the
   allowlist forces it:
   `intents.members = _needs_server_members_intent(self._allowed_user_ids, self._allowed_role_ids)`
   An **ID-only** allowlist (e.g. `DISCORD_ALLOWED_USERS=1078426236147204219`) resolves
   False, so members intent is never requested even when the portal has it enabled.
   Fix: set `DISCORD_MEMBER_EVENTS=1` in `~/.hermes/.env`. The adapter honors it
   (`_needs_server_members_intent` force-on branch). Enabling members intent for a bot
   whose portal intent is OFF makes the connection fail outright, which is why the force
   flag is env-gated rather than unconditional.

Also true: the bundled adapter has **zero** member-event handling. `on_member_join`,
`on_member_remove`, and any welcome/goodbye logic do not exist in it. Do not go looking
for a config key that turns them on.

## Attach handlers without patching the core adapter

Write a `kind: backend` plugin that adds handlers to the live client. Registering a tool
in `register()` is safe to import; the handlers attach separately.

**Finding the live client** (mirror `gateway.pairing._iter_live_gateway_adapters`):

```python
from gateway.run import _gateway_runner_ref   # module-level weakref, set in GatewayRunner.__init__
runner = _gateway_runner_ref()
mappings = [runner.adapters, *(runner._profile_adapters or {}).values()]
for m in mappings:
    for adapter in (m or {}).values():
        client = adapter._client
```

Do **not** guess `gateway.manager` or `gateway.platforms.get_platform_adapters` — neither
has ever existed. Guessing silently returns `None` and the handlers never attach.

**Attach on a background thread, not on the first tool call.** The client does not exist at
plugin-registration time and might not exist when a tool runs (see the process note
below). Poll `_find_client()` every ~5s for a few minutes from a daemon thread started in
`register()`; exit as soon as `client.user` is set. Idempotent per client.

## Tool calls may not run in the gateway process

`execute_code` runs in a **child kernel process** whose parent is the gateway. A probe
there reports `_gateway_runner_ref() is None` and looks exactly like a plugin bug. Have
handlers return `os.getpid()`/`os.getppid()` when diagnosing. A registered tool IS
dispatched in-process via `tools.registry.dispatch`, so the handler sees the real runner.

## REST pitfalls

- **`User-Agent` is mandatory.** Cloudflare fronts discord.com and answers **403** to
  urllib requests without one. A 403 on a known-good bot token is almost always this, not
a permission problem.
- **Forum channels reject message POSTs** with `Cannot send messages in a non-text
  channel`. Post a *thread*: `POST /channels/{id}/threads` with `name` + nested `message`.
- **Forum tags need the channel name and type in the same PATCH**, or you get
  `errors: {name: {BASE_TYPE_REQUIRED}}` — a confusing top-level error that looks
  unrelated to tags.
- **Guild onboarding is owner-only.** `PUT /guilds/{id}/onboarding` returns
  `Missing Permissions` even for a bot with ADMINISTRATOR. Hand it to the owner. Prompts
  also require client-generated unique snowflake `id`s; Discord rejects a prompt without
  one.
- **Welcome screen has no `enabled` field** in its response; confirm via a `GET`
  read-back of `welcome_channels`.

## Agent-style automated reply to another bot's post (no LLM, no new infra)

To have the Hermes bot reply to another bot's announcement (e.g. a welcome embed from
the website bot) with something (a GIF), **observe messages without replacing the
handler**:

```python
# WRONG — this kills the agent's own message handling:
@client.event
async def on_message(m): ...      # Client.event does setattr(self, coro.__name__, coro)

# RIGHT — appends to client._listeners; dispatch() fires BOTH the bound attribute
# and every registered listener, so the real handler survives:
msg = await client.wait_for("message", check=..., timeout=None)
```

Verify this before relying on it: `discord.Client.event` is
`setattr(self, coro.__name__, coro)`; `wait_for` does `self._listeners[ev].append(...)`.

### The event-loop trap (this silently does nothing)

Plugin `register()` / attach code runs on a **plain thread with no event loop**. Calling
`asyncio.ensure_future(coro)` there raises
`RuntimeError: There is no current event loop in thread '<name>'` and the coroutine is
**never awaited** — the watcher never starts and no reply is ever sent, with the only
clue a single ERROR line at startup. Hop onto the client's loop instead:

```python
loop = getattr(client, "loop", None)
if loop is not None and not loop.is_closed():
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is loop:
        loop.create_task(coro)
    else:
        asyncio.run_coroutine_threadsafe(coro, loop)
```

Re-arm a `wait_for` watcher in a `while True` loop; one `wait_for` fires once.

### GIF sizing: content, not embed

Post a **bare image URL as message `content`** — Discord unfurls it to the full-width
inline image. Wrapping it in `embeds: [{image: {url}}]` renders it capped in the embed
box, noticeably smaller. Same applies to the reply: `content` + `message_reference`.

Guard the reply loop: only react to the other bot's id, only when the message has
embeds, and skip anything that already has `reference.message_id` — otherwise two bots
can reply to each other forever.

## Use env-gated intent only if you actually need member events

If the plugin only *watches channel messages* (not `on_member_join`), it does **not**
need the privileged Server Members intent at all. Prefer the message-watch design when
the announcement is already posted by another bot — it removes the intent requirement and
the whole class of "no events delivered" failure.

## Adjusting the table of what's been verified

1. `GET /oauth2/applications/@me` → assert `flags & (1 << 15)`.
2. Restart the gateway so the env var and plugin load, then confirm the handler attaches
   (`client_found: true`, `handlers_attached: true`, plus a `runtime` block proving the
   call ran in the gateway pid).
3. Post a real test message through the handler to each target channel, read it back,
   then **delete the test messages** so the channels ship clean.

## Restarting the gateway

The gateway **cannot** restart itself: a guard blocks `systemctl restart hermes-gateway`
from inside the gateway process because SIGTERM would kill the command mid-flight. Launch
it detached as a transient unit so it lives outside the gateway cgroup:

```bash
systemd-run --user --collect --unit=hermes-cycle-$(date +%s) /path/to/cycle.sh
```

Expect the gateway to kill the calling session when it cycles; that interruption is the
restart working, not a failure.

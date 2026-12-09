# Discord event env files and token sourcing

Two conventions that differ between bot codebases on these Discord apps. Both cost a
wasted write/recovery loop when assumed rather than read.

## The env var is usually `DISCORD_BOT_TOKEN`

When a Discord bot is wired into an event architecture (join/leave/boost events, an
events worker, a gateway subscriber process), inherit its env loader instead of
reading its config:

```python
from dotenv import load_dotenv
import os
load_dotenv('/path/to/app/.env')
tok = os.environ['DISCORD_BOT_TOKEN']
if isinstance(tok, bytes):          # double-encoded: env stores b'...' or "..." as text
    tok = tok.decode().strip("'\"")
```

The `bytes` case appears when the variable was written by a `dotenv.set_key(...)`
call that passed an encoded value — the quoting round-trips and the header becomes
`Bot b'MTU...'`, which Discord rejects. Decode and strip both quote characters.

## Do NOT assume the orchestrator's `~/.hermes/.env` is a superset of a bot's

They are two separate credential stores. The Hermes profile env carrying
`DISCORD_BOT_TOKEN`, `DISCORD_ALLOWED_USERS`, and `DISCORD_HOME_CHANNEL` says nothing
about which variables the app's own `.env` defines — and the app's tree is often not
readable from the orchestrator's shell at all (different owner, absent checkout).

- **Field names only.** Scan for the key's *name* to learn whether it exists; never
  dump values into a result, and grep config for `token`-shaped field names rather
  than printing matching lines.
- **Backticks are command substitution.** Never paste a value you just read into a
  shell command, and never interpolate a token or key-shaped string into a bash
  string — a backtick inside it executes. Use a language-level quote
  (`shlex.quote`, or `subprocess` with a list) or keep the value in memory only.
- When the app's env is genuinely unreadable, ask the owner by **variable name**
  ("which variable in that app's `.env` holds the bot token?") rather than asking him
  to paste a secret. Name the key, never the value.

## Cross-bot identity

Confirm which bot identity a token belongs to before using it for an effect:

```python
GET https://discord.com/api/v10/users/@me     -> {"id": ..., "username": ..., "bot": true}
```

The bot that posts Vonix announcements is not necessarily the bot whose token lives in
the profile env. When two bots can post to the same channel, resolve the identity first
and report which one performed the effect.

# Posting to a messaging platform from a session

Use when a task requires actually **sending** a message to a Discord channel,
Telegram chat, or similar — an announcement, a status ping, a completion notice.

## The gap this covers

The interactive Discord/Telegram tools are usually **read-oriented**: they expose
search, fetch history, list members, create threads. They frequently have no
"send" action at all. Absence of a send tool is not proof the platform is
unreachable — the gateway holds a live bot token you can post with directly.

Do not tell the user "I cannot post" while a token sits in the environment. Check,
then post.

## Locate the credential

The gateway's bot token lives in the Hermes env file, under `$HERMES_HOME`:

```bash
grep -oE '^[A-Z_]*DISCORD[A-Z_]*=' "$HERMES_HOME/.env"   # names only
```

Expect `DISCORD_BOT_TOKEN`, plus `DISCORD_HOME_CHANNEL` / `DISCORD_ALLOWED_USERS`.
Related bot token for Telegram: `TELEGRAM_BOT_TOKEN`.

**Never echo the value.** Read the name, not the secret. Load it into the process
environment rather than into a command line:

```bash
set -a; . "$HERMES_HOME/.env"; set +a
```

## Resolve the destination channel

`$HERMES_HOME/channel_directory.json` maps platform → channel IDs to human names
and guild. Look the target ID up there and **confirm the channel name before
posting** — operators refer to channels by name or ID interchangeably ("post to
#announcements", "send to <#id>"), and an unverified ID can be the wrong room.

## Post via the REST API

Discord REST v10, `Authorization: Bot <token>`:

```python
POST https://discord.com/api/v10/channels/{channel_id}/messages
{"content": "..."}
```

Header `User-Agent` is optional but some WAFs require one. Limits and quirks:

- **2000 characters** per message. Validate locally before sending and fail loudly
  on overflow rather than letting the API truncate or reject.
- Build the payload with `json.dumps` so newlines and emoji in the content are
  escaped correctly; hand-concatenated JSON breaks on both.
- Announcement copy is multi-line and emoji-heavy — keep it in a **separate
  message file** passed as an argument, so the script stays reusable and the
  wording can be edited without touching code.

## Verify by reading it back

A `200` response is not the deliverable. Follow with a channel message fetch and
confirm the message ID, author, timestamp, and rendered content. Report the
message ID and the channel name as the evidence.

## Announcement policy

Announcements are **separately authorized effects**, never an automatic tail on a
long operation:

- Ask before posting to a public channel. Confirm *what* goes out and *when*.
- For a maintenance window, split it: a downtime notice when work begins, and a
  separate "back online" post **only once the service is verified up** — never
  pre-schedule the all-clear before the boot is confirmed.
- Never announce a service as restored from a `running` state alone; require boot
  evidence first.

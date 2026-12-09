# Discord API operations for a bot service

General procedure for identifying and configuring a Discord bot from a script.
API base `https://discord.com/api/v10`; every call sends `Authorization: Bot <token>`.

**Prefer `python3` + `urllib` over `curl`** so the token never lands on argv where
`ps` can read it. Never print or log the token.

## Identify the bot before trusting the token

```python
st, me = api_get("/users/@me", token)
```

Check `username`, `id`, and that `bot` is `True`. A valid token that resolves to a
**user** account is not a bot token and will fail gateway login later.

## Guild membership: the misleading empty list

`GET /users/@me/guilds` can return `[]` for a bot that IS in the guild. Do not
report the bot as absent from that alone. Confirm with
`GET /guilds/{id}/members/{bot_id}` or by reading a channel message's author.

## Compute effective permissions before changing anything

Discord's algorithm, in order:

1. `base = OR` of `@everyone` permissions and every role the member holds.
2. If `base & ADMINISTRATOR` → all permissions, and every overwrite is bypassed.
3. Otherwise apply, in sequence: `@everyone` channel overwrite, then the union of
   the member's ROLE overwrites, then the member-specific overwrite.
   Each step is `perms &= ~deny; perms |= allow`.
4. Category overwrites apply before channel overwrites.

Apply this to the CATEGORY first, then the channel, to get the real result.

## Administrator on a bot is a finding, not a convenience

It bypasses every channel overwrite and grants `MANAGE_GUILD`, `MANAGE_ROLES`,
`BAN_MEMBERS`, `MANAGE_WEBHOOKS`, and server-wide `MODERATE_MEMBERS`. A
prompt-injected bot with Administrator can restructure a guild.

**Two independent sources can set the bit — check BOTH:**

- a shared guild role the bot holds (e.g. `Admin/Helper`); removing the role from
  the member helps but is NOT sufficient if the bot's own role also sets the bit;
- the bot's own dedicated role. Measured case: a role with
  `permissions=67592` (`0x10808`) includes `0x8`.

**A bot cannot fix this itself.** Editing a role whose position is >= the actor's
highest role returns `403 {"code": 50013}`. The bot's highest role IS its own
role, so the OWNER must make the change. Report it as an owner action.

Before asking, run the pre-flight: compute effective permissions in the target
channel WITH and WITHOUT Administrator. If the channel or category has zero
overwrites and `@everyone` already grants `VIEW_CHANNEL | SEND_MESSAGES |
READ_MESSAGE_HISTORY | EMBED_LINKS | ATTACH_FILES`, stripping the bit is safe and
the bot keeps posting. If an overwrite relies on the admin bypass, the bot goes
silent the moment the bit is removed.

## Announcement channels reject the wrong poster

Channel type `5` is a GUILD_ANNOUNCEMENT channel.

- Posting needs `VIEW_CHANNEL` + `SEND_MESSAGES`; if the channel denies
  `SEND_MESSAGES` to `@everyone`, a bot with only default perms gets `403`.
  Probe with `POST /channels/{id}/typing` — `204` proves it can post, `403` means
  it cannot, and no message is left behind.
- Check which bot already owns the channel before posting. Shipping an
  announcement as a different bot than the channel's usual poster looks wrong to
  members. Match the incumbent.

## Mentions: never mass-mention without an explicit ask

An upgrade/maintenance/announcement post does NOT imply a ping. Default to none:

```json
{"content": "...", "allowed_mentions": {"parse": []}}
```

- Pass `allowed_mentions` EXPLICITLY; never rely on the default parse.
- A post intended as "no ping" is best written with no `@everyone` token at all.
- **Editing a message does not fire or clear a mention.** `mention_everyone` comes
  back `true` whenever the token is present in the body, spoiler-wrapped or not.
  To remove a ping you must PATCH the content AND re-read to prove it cleared —
  and if you want an actual notification, an edit cannot provide one; that needs a
  fresh post.
- A role with `mentionable: false` records `mention_roles` and renders the name
  but produces NO notification. The bot cannot override that; report the
  difference rather than claiming the ping landed.

Resolve role/channel IDs from live state (`GET /guilds/{id}/roles`,
`/channels`) rather than guessing — a wrong snowflake pings the wrong audience.

## The gateway filter must not hardcode one guild

A single hardcoded `GUILD_ID` comparison is a silent-failure trap: invite the bot
to a second server and it answers nothing there. Widen with an EXPLICIT optional
list (`NYX_EXTRA_GUILDS`) rather than by removing the filter — the guild+channel
allowlist is the whole safety property, and DMs are ignored only because
`guild_id` is absent from those events.

## Verify from the API, not from the request

- A `200`/`204` on POST is transport, not delivery. Read the message back by ID
  and confirm `author.id`, `channel_id`, and content length.
- After any permission change, re-read effective permissions and prove the
  outcome: `POST /typing` for posting, `GET /channels/{id}/messages` for history,
  `GET /guilds/{id}/bans` for a privileged endpoint that must now be `403`.
- A retired channel id is a `404 Unknown Channel`. Note that a guild the bot is
  not a member of also returns `404`, so "deleted" and "not a member" are
  indistinguishable with the bot token — say which two things it could be instead
  of asserting one. Cross-check with another bot's token to disambiguate.

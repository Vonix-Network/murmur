---
name: vonix-discord-bot-ownership
description: Use before adding Discord features to a Vonix guild.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-discord-bot-ownership sha256:f99540d673d31d2a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix Discord bot ownership — who owns what

Use **before** building or configuring any Discord feature for a Vonix guild. Getting this
wrong means shipping a duplicate that the owner has to catch.

## The two bots are different, and each owns different surfaces

| Bot | App ID | Role | Owns |
|---|---|---|---|
| **Vonix.Network** ("website bot") | `1397443792361099396` | role pos 20 | rules, get-roles, open-ticket, applications, level-up, welcome/leave/boost, tickets, tempvoice, automod, logging, role menus, starboard, leveling |
| **VenixAgent** (Hermes agent) | `1517591548894646302` | role pos 4 | the Hermes agent surface (`#orchestrator-ai`) **and `#announcements` posts** |
| **NyxChan** (Nyx support agent) | `1517994451694260428` | — | `#ask-nyx` only |

### Posting an announcement: pick the bot that can actually post there

`#announcements` is an **announcement-type channel** (type 5) and it does **not**
grant `SEND_MESSAGES` to `@everyone` — NyxChan gets **403** from
`POST /channels/{id}/typing` there. VenixAgent is the bot that already posts
announcements in that channel and holds the permission. Probe capability before
composing, and never assume a bot can post because it can read:

```bash
# typing is the cheapest SEND_MESSAGES probe; it leaves no message behind
curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  -H "Authorization: Bot $TOKEN" \
  https://discord.com/api/v10/channels/<CH>/typing      # 204 = can post, 403 = cannot
```

Match the sending bot to the channel's existing convention: players recognise the
bot that normally posts there, and a post from a different bot reads as a
phishing attempt.

The website bot is the **Venary2 application itself**, not a standalone process:

- Source: `/var/www/VenaryService/server/services/discord-bot.js` (wrapper) +
  `/var/www/VenaryService/server/modules/discord/*.js` (16 feature modules)
- Runs **inside the `venary.service`** process on prod; there is no separate bot service.
  `systemctl restart venary.service` is the only way to cycle it.
- Logs: `journalctl -u venary.service`. On boot look for `discord_startup_policy`,
  `Discord bot online`, `Discord modules registered`, `Discord commands deployed`.
- Token: `data/config.json` → `discord.botToken` (NOT an env var; `/etc/venary.env` has
  `DATABASE_URL` commented out). `discord.guildId` should be `1556813047048314940`.
- Existing but disabled surfaces are common: check `discord_startup_policy` mode before
  assuming a feature is missing.

## Configure member events via the DB, not code

Welcome / leave / boost / autorole are **data-driven** — rows in `discord_event_messages`
of `venary_beta`, read fresh on every event:

```sql
event_type | enabled | channel_id | content | is_embed | embed_title | embed_color |
embed_image | embed_thumbnail | dm_user | updated_at | embed_footer | embed_fields |
reply_gif_url | reply_text
```

- `event_type` is the PK: `welcome`, `leave`, `boost`, `autorole`.
- `embed_fields` is a JSON array of `{name,value,inline}`; all strings go through
  `lib.renderTemplate` with ctx `{guild, user, member, channel}`.
- Template vars (`server/modules/discord/_lib.js`): `{user}` mention, `{user.name}`,
  `{user.id}`, `{user.avatar}`, `{user.thumb}` (256px avatar, for thumbnails),
  `{user.created}` (YYYY-MM-DD), `{server}`, `{server.members}` / `{member.count}`,
  `{channel}`, `{random:a|b}`. Escape literals with `\{ \}`.
- `reply_gif_url` + `reply_text`: post a threaded reply directly under the
  announcement (used to give a welcome a friendly GIF). `deliverEvent()` sends the
  announcement then `sent.reply(...)`; it needs the returned message object, so it
  goes through `deliverEvent`, **not** a bare `sendToChannel`. Replies set
  `allowedMentions: {parse: []}` so an auto-reply can never ping.
- **`NULL` means "use the built-in door default"; `''` (empty string) means "render
  nothing".** `buildPayload` uses `v == null ? fallback : v`, so a literal empty string
  suppresses the hardcoded 🚪 title/footer. With a `||` fallback an empty string would
  resurrect the door default instead.
- **A row can be `enabled=1` with a `channel_id` belonging to a dead/old guild.**
  `GET /channels/{id}` returning "Unknown Channel" is the tell. This exact bug left
  welcome/leave posting nowhere while looking perfectly configured in the DB.
- The bot reads the row per-event, so a channel_id change needs **no restart**; a change to
  `events.js` / `_lib.js` **does** need `systemctl restart venary.service`.

## Hosting public assets for Discord

The main host `vonix.network` serves `public/assets/*` as **404** (host-scoped asset guard
in `server/app.js` ~line 163-188). Use a subdomain host instead:

- Put the file in `/var/www/VenaryService/public/assets/<dir>/<name>`
  (`chown venary:venary`, `chmod 644`).
- Reachable at **`https://social.vonix.network/assets/<dir>/<name>`** (verified 200).
  `api.vonix.network` and `vonix.network` 404 the same path.
- Discord needs a stable public URL — never a local path or an attachment reference.

Current brand assets: `public/assets/brand/welcome-lizard.gif` (teal lizard on a log,
165x155, 31 frames) → used as the welcome `reply_gif_url`.

## Editing and deploying the website bot safely

The prod checkout `/var/www/VenaryService` **is** a git checkout (`canonical-live-<date>`),
but has uncommitted local modifications — `git status` is not a reliable "is prod clean"
signal. Verify before editing by comparing hashes:

```bash
md5sum server/modules/discord/events.js                                    # local
ssh root@<prod> md5sum /var/www/VenaryService/server/modules/discord/events.js
```

Deploy order: `scp` the file(s) → `systemctl restart venary.service` → confirm
`discord_startup_policy` + `Discord bot online` in the journal.

## Testing without a real Discord event

Do not guess whether a template renders. Exercise the real code path on the server:

- Load config with `Config.load()` then `Config.getDatabaseConfig()` (NOT
  `Config.databaseConfig()` — that method does not exist);
- `createAdapter(Config.getDatabaseConfig())` + `await adapter.init('')` — the empty
  schema string connects **without replaying migrations**;
- run under the service environment so the DB resolves:
  `systemd-run --pipe --wait --collect --uid=venary --property=EnvironmentFile=/etc/venary.env --property=WorkingDirectory=/var/www/VenaryService /bin/bash -c '...'`.

To verify real delivery, build a discord.js client with the bot token, `client.login()`,
`await ch.send(payload)`, read the message back, then delete it. Tag test posts with an
obvious footer (`PORT TEST — safe to delete`) so cleanup is a filter, not a guess.

## Do not leave a duplicate running

Building a welcome handler on the Hermes bot when the website bot already owns it means two
bots race every join. Removing a plugin from `plugins.enabled` is not enough on its own:
confirm the tool is gone from the registry (`tool_search` for its name, or
`_get_enabled_plugins()`), and remember the gateway keeps a pre-restart module cache — a
config change without a restart leaves the old handler live. Verify by checking the channel
for messages from the *wrong* bot id after the restart.

## Before building anything: check for an existing implementation

Do not assume a feature is missing because the guild looks bare. Check, in order:

1. `discord_event_messages` / `discord_settings` / `discord_role_menus` rows in `venary_beta`.
2. `server/modules/discord/` for a module that already implements it.
3. `journalctl -u venary.service` boot lines for whether the surface is enabled.

Building a second implementation on the Hermes bot means two bots racing the same event and
the owner noticing the wrong name on the message. If a Hermes-side duplicate already
exists, disable it (`plugins.enabled` in `~/.hermes/config.yaml`) and leave the website bot
as the single owner.

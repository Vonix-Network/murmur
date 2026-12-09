# Chat bridge config contract (direction, identity, author)

Design rules a chat-bridge plugin's config must satisfy — Discord/Fluxer, Minecraft/Hytale, any pair.
Violating any of them yields plausible-looking config that relays the wrong direction or silently drops
the author, and both defects are reported by the owner as "the mod is broken" rather than as config.

## 1. Put the direction in the key name

One key whose comment describes an inbound rule while the code gates outbound is unusable, and the next
reader will "fix" it in the wrong direction. Split it:

```toml
# inbound loop guard - drop messages carrying OUR prefix (on)
ignore_own_prefix = true
# outbound gate - only relay chat starting with the prefix (off)
require_prefix = false
```

Keep reading the old key as a fallback for the renamed one so existing files do not silently change
meaning, and leave the old key visible in the generated file rather than deleting a user's line.

## 2. Default the loop guard on

In a multi-server channel each server posts under its own tag (`[HY]`, `[MC]`, …), so a message whose
author carries *your* prefix is your own post coming back. Dropping it is the default; relaying *other*
servers' tagged messages is the feature (`show_other_server_events`, default on). Getting this backwards
means every line a player types appears twice.

## 3. Read every channel you relay from

Not just the chat channel: another server's announcements and embeds land in the **events** channel, so
both channels are relay sources. Accepting only the chat channel looks like "the other server's
messages never arrive" and gets blamed on the other side.

## 4. Identity is a product requirement: provision the webhook, do not ask for one

The owner judges a bridge by comparing it to the sibling server already in the channel: if Minecraft posts
as `[MC] Steve` (webhook identity) and the new lane posts as `Bot: Steve: hi`, it is reported as "the mod
didn't apply the username", not as missing config. A bot message carries no author, so the identity has to
come from a webhook — and the plugin should create it rather than instructing the operator to.

Keep two body templates either way:

- webhook body — the name comes from the webhook identity (`{prefix} {username}`), so the body is `{message}`;
- bot-fallback body — must name the player, e.g. `**{username}**: {message}`.

Choose between them by whether the send is webhook or bot, not by config guesswork. Section 8 is the
provisioning recipe; the fallback template is what a server without Manage Webhooks gets, not the plan.

## 5. Never relay your own bot's messages, independent of `ignore_bots`

Server-to-server needs `ignore_bots = false` so the other server's webhook/bot posts arrive — which also
lets your own posts loop back into game chat. Compare the message author id against the bot's own user id
**before every other filter**; that check is independent of the bot/webhook filter and cannot be inherited
from it.

## 6. Log the active identity, and warn on webhook failure

At connect, log which identity chat will use:

```
chat identity: webhook (**{prefix} {username}**)
chat identity: bot - set discord.webhook_url for per-player names
```

Raise a **WARNING** (not debug) when a configured webhook post fails and the message falls back to the
bot. A silent fallback is indistinguishable from "the plugin ignored the username", and that is exactly
the report you will receive.

## 7. Read the live config before diagnosing a relay report

Redact values and check only whether `bot_token` / `webhook_url` are empty. "It sent the player message
as the bot" is normally an unset `webhook_url`, not a broken template or a bug in the username logic.
State which of the two it is before touching code — then fix it by provisioning (section 8).

## 8. Provision the webhook on connect, and persist it

Do this immediately after login, before the first chat can be relayed:

1. If an explicit `webhook_url` is configured, use it and stop — an operator-supplied webhook is always
   authoritative.
2. Otherwise, when `auto_webhook` is on (default) and the chat channel is known, list the guild's
   webhooks and reuse the one whose **channel id matches and name equals** the configured
   `auto_webhook_name`, else create it. Javacord 3.8 (verified signatures via
   `javap -classpath <javacord-api.jar>`):
   ```java
   Server server = textChannel.getServer();
   for (Webhook wh : server.getWebhooks().join()) { … wh.asIncomingWebhook().get().getUrl() … }
   IncomingWebhook created = textChannel.createWebhookBuilder().setName(name).create().join();
   String url = created.getUrl().toString();   // https://discord.com/api/webhooks/<id>/<token>
   ```
   Note the shape differences that cost compile cycles: `getWebhooks()` is on **Server** (not the
   channel), `ServerTextChannel#getServer()` returns a `Server` directly (no `Optional`), and
   `create()` returns `IncomingWebhook` (which has `getUrl()`), not `Webhook`.
3. **Write the URL back into the config file** so it survives restarts and the operator can rotate it.
   With night-config: open a `CommentedFileConfig`, `set("discord.webhook_url", url)`, `save()` —
   comments are preserved. Do not keep it only in memory: a restart then re-creates a second webhook.
4. Log it plainly: `created webhook 'Viscord' for chat identity (saved to viscord.toml)` then
   `chat identity: webhook ({prefix} {username})`.
5. Requires **Manage Webhooks** in that channel. When creation fails, log a WARNING naming the channel and
   the missing permission and fall back to the bot template — that is the only case where the operator has
   to act, and they must be told exactly which permission.

Verification: the saved URL must be well formed (`https://discord.com/api/webhooks/<id>/<token>`) and the
log must show the create/reuse line; a successful `join()` on the create future is the API confirmation,
so do not re-read the channel to "prove" it — prove it by the identity line in the log plus the URL in the
config.

## 9. The avatar is part of the identity, and it must be a public URL

A webhook send accepts a per-message `avatar_url` **fetched by Discord**, so a plugin can never attach
image bytes: it has to name a public URL, and it can only do that per player if the URL is a template
rendered with that player's name/uuid. A single static `avatar_url` is one shared server icon, which the
owner reads as "no avatars".

For Hytale the working source is `api.hytl.skin` (verified):

```
GET https://api.hytl.skin/headshot/{username|uuid}?size=2048&rotation=45   -> 200 image/png, transparent
GET https://api.hytl.skin/fullbody/{username|uuid}?size=1024&rotation=45
```

- `size` is an **enum** (`64, 96, 128, 256, 512, 1024, 2048`), not a max: `4096` → HTTP 400.
- `rotation` must be a **multiple of 15** in `-180..180`: `25` → HTTP 400, `30` → 200. 45 is the
  three-quarter look owners ask for by name ("head at a sideways angle").
- Unknown/unclaimed profiles → HTTP 404, so that one line falls back to the default icon. Offer
  `avatar_type = "none"` to skip the third-party call entirely.
- Validate locally before sending (snap to the enum / the 15° step, clamp the range) so a typo cannot
  produce a 400-per-message storm.

Config shape that keeps this inspectable — a render selector plus an escape hatch:

```toml
avatar_type   = "headshot"   # headshot | fullbody | none
avatar_size   = 2048         # default: the largest the renderer offers
avatar_rotation = 45         # three-quarter; multiple of 15
avatar_url    = ""           # full custom template ({username}/{uuid}); overrides the three above
```

Build the URL from the selector when `avatar_url` is blank, and treat a player-name 404 as cosmetic, not
as a relay failure. Note the 2048 headshot is ~136 KB — fine for Discord, wasteful if you ever proxy it.

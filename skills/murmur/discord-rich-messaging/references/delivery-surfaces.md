# Embed Delivery Surfaces — Session Notes

## Verified 2026-07-23

### Live Oro reply

The gateway plugin `discord-inline-embeds` successfully attached a native card when the final reply contained:

```text
Human prose

EMBED:/tmp/vonix-status-card-embed.json
```

The live Discord class is `hermes_plugins.discord_platform.adapter.DiscordAdapter`. A plugin patch against only `plugins.platforms.discord.adapter.DiscordAdapter` is a silent no-op because it targets a different class identity.

### Standalone Hermes send

`hermes send --to discord:<channel> --file <message-with-EMBED-tag>` returned a successful message delivery with an id but rendered the directive literally, twice in the observed client view. Root cause: standalone sender does not use the live gateway adapter/plugin.

Lesson: a message ID or `success: true` is delivery evidence only, never embed-render evidence.

### Direct Discord REST

Native REST delivery worked with HTTP 200 and a returned `embeds` array of one item after normalizing formatter output:

```python
if isinstance(embed.get('color'), str) and embed['color'].startswith('#'):
    embed['color'] = int(embed['color'][1:], 16)
if isinstance(embed.get('footer'), str):
    embed['footer'] = {'text': embed['footer']}
if isinstance(embed.get('image'), str):
    embed['image'] = {'url': embed['image']}
if isinstance(embed.get('thumbnail'), str):
    embed['thumbnail'] = {'url': embed['thumbnail']}
```

Discord REST rejection signature before normalization:

```json
{
  "message": "Invalid Form Body",
  "code": 50035,
  "errors": {
    "embeds": {
      "0": {
        "footer": {
          "_errors": [{
            "code": "MODEL_TYPE_CONVERT",
            "message": "Expected an object/dictionary."
          }]
        }
      }
    }
  }
}
```

## Communication correction

The owner’s intent is broad: embeds are a readability tool for Discord chat, not a status-only novelty. Apply cards when structured content would reduce clutter; retain brief plain-language context.

## Admin updates channel (2026-07-25)

| Field | Value |
|---|---|
| Channel id | `1530627333483003945` |
| Audience | Vonix admins / operators |
| Default format | Plain `hermes send --to discord:1530627333483003945 --file … --json` |
| Verified | message `1530627823730036896` (dashboard click-behavior fix) |

### Copy contract

1. Title — what shipped (one beat).
2. What changed — 2–4 user-visible bullets.
3. What you should do — usually hard-refresh; state no downtime/login/data impact when true.
4. **No** commit SHAs, archive paths, nginx roots, gate tables, worktrees unless owner asks engineering detail.
5. Calm, scannable; no @everyone for routine UX.
6. Plain text default; embed only if multi-field scanability truly helps.

Engineering dump channel `1522019435018190999` is **not** the default for admin-facing product notes.

## Guide channel posts (Vonix Network)

The `*-guide` channels are populated with owner-authored playbooks rendered as Hermes-bot embeds. Conventions that make a guide set read as a set:

- Resolve the channel snowflake through `channel_directory.json` **and** the live channel object (`GET /channels/<id>`) before posting; a guide channel is often empty, so the message history proves nothing about the destination.
- Reuse the sibling guides' `color` value rather than inventing one.
- Map H1 → `title`, blockquote → `description`, each numbered section → one field.
- Bots edit only their own messages. When a request says “update <#channel> to include X,” check authorship in the recent-message list first: the bot's guide embed and the requester's own text post frequently sit adjacent, and the two possible targets lead to different actions (PATCH vs. “you edit that one yourself”). Name the options and ask rather than picking one.
- A handoff that has already been summarized in a bot message is **summarized evidence, not verification** — re-read the live channel to confirm what you believe is there before running a gate against it.
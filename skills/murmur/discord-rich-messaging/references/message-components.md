# Discord message components — what a bot can send beyond text

Rendering text well is the floor. Discord also has a **layout system** and
interactive components, and for a support bot those are worth more than any
markdown improvement. Researched from Discord's Component Reference and *Using
Message Components* (2025).

## Two eras, and the difference is a message flag

### Legacy — `content` + `embeds` + up to 5 Action Rows

| Component | Type | Limit |
|---|---|---|
| Action Row | 1 | 5 buttons **or** 1 select — never both |
| Button | 2 | 5 per row; label 80 chars; `custom_id` 1–100 |
| String Select | 3 | 25 options; label/value/description 100 chars each |
| User/Role/Mentionable/Channel Select | 5/6/7/8 | auto-populated |
| Embed | — | 10 per message, 6,000 chars total, description 4,096 |

### Components V2 — set message flag `1 << 15` (32768)

A layout system rather than a text field with attachments:

| Type | Name | Purpose |
|---|---|---|
| 9 | **Section** | text + accessory (button or thumbnail) |
| 10 | **Text Display** | markdown text — replaces `content` |
| 11 | **Thumbnail** | small image accessory |
| 12 | **Media Gallery** | image grid |
| 13 | **File** | expose an attachment inline |
| 14 | **Separator** | real vertical spacing |
| 17 | **Container** | visually groups components, with an accent colour |

## The five rules that break a V2 migration

1. **The flag is IRREVERSIBLE per message.** Once sent with it, it can never be
   removed from that message. Rollback is a code/config gate, never a message edit.
2. **Under V2, `content` and `embeds` silently stop working.** All text must be a
   Text Display component. A half-migration that sets the flag and still sends
   `content` posts a message that looks empty. This is the most likely way to break
   a working bot.
3. **40 components per message** (legacy cap was 5 rows). One Section per server is
   fine for four servers; at twenty it needs pagination or a select menu.
4. **Attachments are hidden by default** — expose them as a File component.
5. **`poll` and `stickers` are disabled** under V2.

Component count, the 2,000-char visible text cap, and the 1,900-char split all
still apply. Components do not lift text limits.

## What this buys a support bot

| Answer shape | Text only | With components |
|---|---|---|
| "who is online" | list | Container + one Section per server, count as accessory |
| item/skill detail | bullets | Container + Section with item icon as Thumbnail, Separator between groups |
| "which pack/server?" | a refusal | **String Select** with the servers as options — one tap, no rephrase |
| long reference | paste link | Media Gallery / File for screenshots |
| follow-ups | none | Action Row buttons: "more detail", "show recipe" |

The **select menu is the highest-value component for support**: it converts a
class of refusal ("which pack do you mean?") into a single interaction.

## SDK choice — usually: do not adopt one

| Language | Library | Components V2 |
|---|---|---|
| Rust | **Twilight** | Yes |
| Rust | **Serenity** | **Dev version only** |
| Rust | discord-rs | No (API v6, dead) |
| JS | discord.js | Yes |
| Python | discord.py / disnake / hikari / pycord | Yes |

**Serenity being dev-only disqualifies it for a production bot** that must be
reproducible from a pinned ref.

A hand-rolled Gateway + REST client (the Hermes Nyx pattern: own heartbeat, own
session store, raw `serde_json` bodies) needs **no SDK to send components**:
components are one extra field in a body it already builds, and the flag only
affects message *sending*, which is REST. Adopting an SDK to add a JSON field is a
large trade — a full transport rewrite of the only public-facing surface — for a
small win. Revisit only when slash commands, sharding or voice are needed.

## Phase it: display first, interaction later

| Step | Change | Risk |
|---|---|---|
| 1 | `post_components()` + Container/Section/Text Display/Separator | **low** — display-only, no new gateway events |
| 2 | Config gate `components_v2: on/off` | low — rollback without editing a message |
| 3 | Select menu ("which pack/server") | medium — needs `INTERACTION_CREATE` |
| 4 | Follow-up buttons | medium — needs a `custom_id` state store |

Steps 1–2 are a richer *send*, not a new event loop. Steps 3–4 are a feature:
they need `INTERACTION_CREATE` handling, a `custom_id` store, and an
authorization decision about who may press what. Do not bundle them with
formatting work — the risk profiles are different.

## Verify a component payload

- A wrong shape returns `400` — read the body, it names the offending component.
- **Read the message back and assert the `components` array is present and the
  flags contain `32768`.** A 200 does not prove the components rendered.
- For a display-only V2 message, assert `content` is absent/ignored rather than
  assuming both rendered.
- Keep `allowed_mentions: {"parse": []}` on component messages: Text Displays can
  carry mention tokens.

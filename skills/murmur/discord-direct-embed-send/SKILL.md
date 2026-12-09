---
name: discord-direct-embed-send
description: Use when posting a Discord embed or plain-text announcement.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/discord-direct-embed-send sha256:7d564c71c5ebe44d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Direct Discord embed sending

## Use this skill when

- the owner explicitly asks to send or publish a native Discord embed into a named guild channel;
- the owner asks to **edit, shorten, or re-word** an announcement already posted (see the edit
  section — patch it, do not repost);
- the post must carry a **role ping** (see the mention section — the token cannot live in the embed);
- the owner asks for a **simple announcement** — one plain-text message, optionally with a
  role ping (see *Plain-text announcements with a role ping*);
- the target channel is different from the current Hermes reply surface;
- the post must be verified by Discord REST read-back.

## Do not use it when

- the request is only to draft or improve copy;
- the request is an official Venary announcement that must use the Venary admin route;
- the request is to edit an existing message until its ID and bot authorship have been verified; use the edit procedure in `discord-hybrid-embed-delivery`.

## Authority and safety

- An explicit owner send request is the effect authority for that one message only.
- When the same announcement targets multiple channels but a role ping is authorized for only one target, generate separate payloads per channel: the no-ping payload must contain no role token and use `allowed_mentions: {"parse": []}`, while the ping payload must put the exact `<@&ROLE_ID>` token in message `content` and authorize only that role. Resolve and read back every channel/message independently; never reuse a successful ping payload on another channel.
- Never request, print, paste, or persist a Discord token. Read only `DISCORD_BOT_TOKEN` from the active profile-scoped env inside the sender process; never assume `/root/.hermes/.env` or another profile is authoritative.
- Resolve the active skill path with `skill_view` before invoking a sender. If the bundled Linux sender is rigidly tied to `~/.hermes/.env` but the token lives in the active profile env, use the portable `discord_rest_effector.py` with `HERMES_ENV_FILE=<profile>/.env`; preserve live guild/channel identity checks, no-mention defaults, duplicate detection, and exact read-back.
- Never print or transmit any other `.env` variable. Do not use `source`, `set -x`, `env`, shell interpolation, or environment proxies.
- The sender uses only fixed Discord REST base `https://discord.com/api/v10` and the fixed channel routes implemented by its script. It does not accept arbitrary URLs or methods.
- Verify the channel's live `guild_id` equals the owner-authorized guild before POST. A local channel directory is not enough.
- Send `allowed_mentions: {"parse": []}` unless the owner explicitly authorizes a mention.
- A successful POST is not completion. Require non-empty `embeds[]`, then GET the exact message and compare the candidate fields, channel ID, message ID, and bot author ID.
- If an exact bot-authored candidate already exists in the recent message window, report `ALREADY_PRESENT` rather than creating a duplicate.
- For multi-channel role-ping announcements, resolve the live target set before composing: enumerate the exact channel IDs and guild roles in one read-only pass, match each role by exact name/ID, and record the channel→role mapping. Never infer a role from a channel name, reuse a neighboring channel's role, or assume one role applies to every target.
- Treat staged or next-restart changes as staged in public copy; say they are active only after the relevant service has restarted and passed its live readiness gate.

## Inputs and preconditions

- `GUILD_ID`: exact owner-authorized guild snowflake.
- `CHANNEL_ID`: exact target channel snowflake.
- `CANDIDATE`: a bare Discord embed object in JSON, not a `{channel_id, embed}` envelope.
- The owner has explicitly authorized the send.
- The active profile env file exists, is restrictive, and contains `DISCORD_BOT_TOKEN`; the exact path is resolved before sending and is never printed with its value.

Discord bounds that MUST pass before the network call: title ≤256, description ≤4096, field count ≤25, field name ≤256, field value ≤1024, footer text ≤2048, and total embed text ≤6000 characters.

## Workflow

0. Resolve all live targets before writing copy. GET the authorized guild's channels and roles, require each requested channel ID to map to the expected guild, match each requested role by exact name/ID, and freeze a separate channel→role mapping. For each role-ping target, put only its exact `<@&ROLE_ID>` token in that target's body; do not share one body across channels unless the role mapping is identical.
1. Write the candidate JSON with `write_file(path="<candidate>", content="<bare embed JSON>")`.
   Done when: the file contains only the intended embed object and no credential or wrapper fields.
2. Run the verified sender:
   ```text
   terminal(command="python3 <active-skill-dir>/scripts/send_embed_verified.py --guild-id <GUILD_ID> --channel-id <CHANNEL_ID> --candidate <CANDIDATE>", timeout=90)
   ```
   Resolve `<active-skill-dir>` with `skill_view(name='discord-direct-embed-send')`; do not copy a path from another profile. The sender reads the token internally, disables environment proxies, validates bounds, GETs the channel, GETs `/users/@me`, checks recent bot-authored messages, and POSTs only after the guild check passes. If its secret-store path is not the active profile env, use the portable Discord management effector with `HERMES_ENV_FILE` rather than weakening the rigid sender or concluding that the token is unavailable.
   Done when: output is JSON with `status` equal to `SENT_AND_VERIFIED` or `ALREADY_PRESENT`, and includes the exact `message_id`, candidate SHA-256, and message URL.
3. Reconcile the output against the requested target and candidate.
   Done when: guild ID, channel ID, message ID, candidate digest, and read-back result are present and match.
4. Report the effect concisely. State the target, message ID/URL, candidate path and digest, verification checks, and `EFFECTS=EXACTLY_RECORDED`.

## Mentions: the ping token must live in `content`, never in an embed

An embed body **cannot mention anyone**. A `<@&role_id>` placed in an embed `description`
renders as literal text and produces an empty `mention_roles` — the post looks right and
notifies nobody. The mention must be the message `content`.

When the owner authorizes a ping, set BOTH: put `<@&ROLE_ID>` in `content`, and keep the
prose in the embed with the token removed from the description.

```json
{
  "content": "<@&ROLE_ID>",
  "embeds": [ ... ],
  "allowed_mentions": {"parse": [], "roles": ["ROLE_ID"], "users": []}
}
```

- **`parse` and explicit id lists are mutually exclusive.** `{"parse":["roles"],"roles":["…"]}`
is rejected `400 / 50035 MESSAGE_ALLOWED_MENTIONS_PARSE_EXCLUSIVE`. Use `parse: []` plus the
explicit `roles` array — an empty `parse` suppresses @everyone/@here while the id list
re-enables exactly one role.
- **Resolve the role id live; never guess or go from memory.** `GET /guilds/<gid>/roles` and
  match on name. Report the id and the role's `mentionable` flag so the owner can see what was
  targeted.
- **`mentionable: false` does not stop a bot mention.** That flag governs whether *humans* may
  @ the role. A bot with MENTION_EVERYONE or ADMINISTRATOR can still ping it; check the bot's
  own permissions rather than assuming the role flag decides it.
- **Read back `mention_roles`, not just the embed.** A `200` means the message posted, not that
  the ping registered. `mention_roles` in the GET is the only proof, and `content` must equal
  the token you intended.
- Reading `permissions` from the roles API returns a **string**; coerce with `int(...)` before
  bit-testing, or the flag check raises a `TypeError` instead of answering.

## Mention target types: channel versus role

Parse Discord mention syntax before selecting a sender or validation route:

- `<#CHANNEL_ID>` is a **channel mention**. Validate it as a live channel in the authorized guild and keep it in message content; do not send it through `--role-id` or a roles lookup.
- `<@&ROLE_ID>` is a **role mention**. Validate it through the guild roles endpoint, pass the role ID through the role-ping sender, and require the ID in read-back `mention_roles`.

Never infer the target type from the owner's word "ping" or from the snowflake alone. A channel snowflake passed as a role ID produces a posted message with no role notification; delete or edit that unpinged correction rather than leaving a misleading announcement.

## Plain-text announcements with a role ping

When the owner asks for a **simple announcement**, that means one plain-text message, not a
card. Plain text also renders better on mobile and is the only shape that can carry the ping
inline with the prose.

Use `scripts/send_text_role_ping.py` — the two sibling senders cannot do this job:

- `scripts/send_embed_verified.py` always posts `content: ""` plus one embed, and an embed
  body cannot mention anyone;
- `discord-management/scripts/discord_rest_effector.py send-text` supports only
  `--mention-everyone`, with no role path.

```text
python3 <active-skill-dir>/scripts/send_text_role_ping.py \
  --guild-id <gid> --channel-id <cid> \
  --content-file <abs path> --role-id <role_id>
```

It resolves the token by name from the active profile env, verifies live channel→guild
identity and bot principal, runs the duplicate check, refuses any `--role-id` whose `<@&ID>`
token is absent from the body, then requires read-back of `content`, channel, author, and
`mention_roles` before printing `SENT_AND_VERIFIED`. Keep the body under 2000 chars and check
the length before sending — one message, no split.

## Checking whether the bot may post there

- Do not conclude the bot cannot post from a hand-rolled permission bitmask. If the computed
  set has `ADMINISTRATOR`, channel overwrites are bypassed entirely, so a `SEND_MESSAGES:
  false` line in your own computation is meaningless — a real send is the check.
- Prove posting rights by attempting the read-only GETs (channel, `/users/@me`, recent
  messages) and then the send; report HTTP status rather than an inferred bitmap.

## Announcing a modpack release

Before the copy goes out, ground the version claim on two independent sources: the pack's own
release page/changelog (file ID, upload date, release notes text) and a live channel that
renders the deployed version (for Vonix, `GET https://vonix.network/api/servers` returns
`version`, `live`, and `outdated` per server — `outdated: false` plus the matching version is
the "it is actually live" evidence). Never announce a release the changelog page does not
show as uploaded, and never reuse the previous version's notes.

Copy shape that works for Minecraft pack updates:

- **First line: the version and the exact player action** — "update the pack in your launcher
  to X, then reconnect — nothing else to download." Players ask this every time.
- Then **New** and **Fixed** as bullet lists, translating the changelog into player language.
  Collapse developer phrasing, keep every player-visible item, and merge duplicate-looking
  entries of the same mechanic into one bullet.
- Lead each bullet with the effect the player feels ("necklace dupe with … suits when dying
  mid-swap") rather than the internal fix name.
- Drop changelog lines that only matter to the pack author or are unobservable.

## Editing a sent announcement is cheaper than reposting

When a posted announcement needs a fix (missing ping, wrong copy, too technical), `PATCH
/channels/<cid>/messages/<mid>` — never delete-and-repost and never leave a second message.
Deleting an unwanted duplicate is `DELETE` on that exact message (204, then confirm 404).
Both are legitimate corrections; say which id you patched and which you removed.

A message the owner wants rewritten is often **longer or shorter than one field allows**.
Re-send the whole `content` on the PATCH; `content` is capped at 2000 chars, so a long
announcement must be split into separate messages rather than one oversized field.

**Correcting a version string or other repeated fact touches every field, not the title.**
When a post and its embed both quote the fact, PATCH each: rewrite the plain message's
`content`, and on the embed rewrite `title`, `description`, AND every `fields[].name` /
`fields[].value`. Re-send `allowed_mentions` with the explicit `roles` list on the PATCH or
the ping can be dropped, then re-read `mention_roles` to confirm it survived. Finish with a
regex sweep for the stale value (`6\.6\.6(?!cf)`) over the read-back text, not a visual check.

When sweeping a version-style fact across a knowledge base, scope the pattern to the
subject's own phrasing (`pack version`, `moved to version`, `server pack`). A bare
`6.6.6` matches unrelated mod versions (`8.6.6`, `1.3.6`) and will corrupt pages if
rewritten blindly — measure how many hits the narrow pattern finds before touching any.

## Writing for the channel's audience, not the operator report

An announcement is read by players or members, not by the person who asked for it. The
same facts that reassure the owner (audit results, counts, verification output) read as
noise or as a leak to everyone else.

- **Lead with impact in their terms.** "The server should stop getting laggier the longer
  it stays up" beats "adds a dedupe fix for scheduled random block ticks". Name the
  change in the player's language first; the mechanic is optional detail.
- **Answer the three questions they actually have**: what changed, is my stuff safe, do I
  need to do anything. Say "nothing to download, reconnect as normal" explicitly — it is
  the single most-asked follow-up.
- **State what did NOT change** when players have something to lose (progress, gear,
  bases, configs). That reassurance is content, not filler.
- **Keep it to one message.** Aim for roughly 600–1700 characters: enough for the three
  questions plus a short list, short enough to read in the channel without scrolling.
  Going under ~500 chars drops the reassurance the owner wants; going over ~2000 forces a
  split or a rejected POST.
- **Never put verification evidence in the post.** No counts of pages/rows/files, no
  check-suite output, no "verified:" line, no internal paths, table or service names,
  hashes, or snapshot directories. That material belongs in the report back to the owner.
  If it feels reassuring to write, it is the wrong audience.
- **Publish the fix as a short list of concrete improvements**, then one recovery path
  (where to report a problem, and what to include). End with an invitation, not a caveat.

When the owner says a post is "too much", they mean the internal detail — not the length
by itself. When they then ask for the detail back, add *substance a player can use* (what
improved, what to expect), not the engineering evidence. Those are two different axes;
treat an edit request as a question about which axis, and default to substance.

## The admin-plane route takes three flat fields, not an embed object

When sending through the hosted MCP admin plane (`discord.announcements.send` over `/admin/mcp`
with the proxy secret) instead of the REST senders here, the argument shape is **not** a bare
embed. It accepts exactly `content`, `embed_title`, `embed_body`, and refuses everything else:

```text
INVALID_ARGUMENTS — provide content, embed_title, or embed_body.
```

- **The embed is assembled server-side on purpose** so a caller cannot smuggle colour, images,
  footers, or thumbnail URLs through a route meant for plain announcements. Do not try to pass
  `embeds: [...]`; it is rejected, and that rejection is correct — do not weaken it.
- **Bounds are enforced per field**: `content` ≤1900, `embed_title` ≤256, `embed_body` ≤4096.
  Check them before the call so a long body fails on your side with a readable error rather
  than as an opaque `INVALID_ARGUMENTS`.
- **A rich-card announcement must be compressed into title + body.** Fields, footers and
  colour are not available; fold the structure into bolded lead-ins inside `embed_body`.
- **Pass `guild_id` explicitly.** The admin plane has no default guild — omitting it returns
  `NO_GUILD: No guild is configured for the admin plane; pass guild_id` with `isError: true`
  on a `200`-shaped response.
- **The tool list on the admin plane carries no `inputSchema`.** `tools/list` returns only
  `name` and `description`, so you cannot discover the argument names by introspecting the
  server — read the handler source (`announcement_body`) or the rejection message.
- **Success/failure lives in `result.isError` and `result.structuredContent.code`, not in the
  HTTP status.** A failed call comes back as a normal JSON-RPC response. Read `isError` and
  require a non-empty `message_id`; a success returns
  `structuredContent: {ok, channel_id, message_id}`.
- **Read back through Discord's own API** for the final proof: `GET
  /channels/<cid>/messages/<mid>` with the bot token and compare author, title, and description
  length to what you intended. `isError: false` proves the call was accepted; the GET proves
  the message exists with the right content.
- A `discord.channels.list` payload may omit `last_message_id`, so do not use it as the
  read-back; fetch the message by its id.

## Stop conditions and pitfalls

- STOP before POST if live channel `guild_id` mismatches, the token is unavailable, the secret-store mode is too broad, bounds fail, the candidate is malformed, or the request is not owner-authorized.
- STOP and report `POST_UNVERIFIED` if Discord returns a message without non-empty `embeds[]`.
- STOP and report `READBACK_MISMATCH` if any expected field, channel, ID, or bot author differs.
- Do not use `EMBED:/path.json` or `hermes send --to` for a different target channel; those routes do not provide this native REST delivery contract.
- Do not use a generic curl command that can print headers, environment values, response bodies, or secrets.
- Do not repost when the target is an existing bot-owned message; use the separate PATCH/edit procedure.
- A `"simple announcement"` request is plain text, not an embed. Sending a card when the owner
  asked for simple reads as ignoring the instruction, and an embed cannot ping.
- Never put a release announcement in the channel without the live-version evidence above; a
  changelog page that only lists an older file means the build is not published yet.

## Verification checklist

- [ ] owner explicitly authorized this send;
- [ ] candidate is a bare embed and passes all Discord bounds;
- [ ] live channel ID and guild ID match the requested target;
- [ ] authenticated principal is a bot;
- [ ] exact duplicate check completed;
- [ ] POST returned a message ID and non-empty `embeds[]`;
- [ ] if a ping was requested: `content` held the token and `mention_roles` contained the role;
- [ ] if the request said "simple": the post is plain text, and a release version was grounded on
      the changelog page **and** a live version endpoint;
- [ ] exact message GET read-back passed title, description, optional fields, channel, message ID, and author ID;
- [ ] no credential value appeared in output, candidate, report, or chat.

## On-demand references

| Need | Load |
|---|---|
| edit an existing bot-owned embed | `skill_view(name='discord-hybrid-embed-delivery', file_path='references/hermes-bot-channel-post.md')` |
| official Venary announcement route | `skill_view(name='venary-admin-api')` |
| copy and embed composition | `skill_view(name='discord-rich-messaging')` |
| plain-text send with a role ping | `scripts/send_text_role_ping.py` (in this skill) |

## Return format

```text
STATUS=SENT_AND_VERIFIED|ALREADY_PRESENT|BLOCKED|FAILED
TARGET=guild <guild_id> / channel <channel_id>
MESSAGE=<message_id and URL or NONE>
CANDIDATE=<path and sha256 or NONE>
EVIDENCE=<channel identity, bot identity, POST, exact GET read-back>
BLOCKERS=<none or exact blocker>
OWNER_ACTIONS=<none or exact action>
EFFECTS=EXACTLY_RECORDED|NOT_PERFORMED|UNKNOWN
```

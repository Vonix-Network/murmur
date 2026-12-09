---
name: discord-management
description: Use when managing Discord messages, embeds, and channels.
license: MIT
author: Venix Agent
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/discord-management sha256:c170d7bae020497d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Discord management

## When to Use

- the owner asks to inspect or manage a live Discord guild, channel, role, pin, message, or embed;
- the owner asks to send, replace, edit, pin, or verify Discord content;
- the owner asks for a **forum** or a multi-post set of pages (guides, SOPs, records) to be created and populated — see `references/forum-channels-and-posts.md`;
- the target is a named channel, current thread, or existing bot-authored message.

This is the single operational entry point for routine Discord administration and message effects. It keeps target resolution, direct REST sending, in-place editing, and exact read-back together while delegating specialized copy, audits, and channel naming to the existing skills below.

## Do not use it when

- changing Discord bot code, credentials, OAuth, billing, DNS, or production service configuration;
- publishing an official public Vonix announcement without the official-route rules in `venary-admin-api`;
- editing a message the bot does not own;
- treating a POST/PATCH response, process exit, or returned ID as delivery proof.

## Authority and safety

- An explicit owner request names the target effect only. Do not broaden it to other channels, messages, roles, or follow-up posts.
- Resolve every guild, channel, role, and message by live snowflake. Never infer identity from a display name or message order.
- Read the bot token only inside the sender process from the active profile's env file (`~/.hermes/.env`, or `<profile dir>/.env` on a Windows profile); never print, hash, persist, or transmit it. Confirm the actor with `GET /users/@me` before any write — the bot that can write guild structure here is `VenixAgent` (see `discord-guild-channel-naming`).
- Default to `allowed_mentions: {"parse": []}`. Never add `@everyone`, `@here`, or role mentions unless the owner explicitly requests that exact ping.
- To ping one specific role (owner explicitly requested), send `allowed_mentions: {"roles": ["<role_id>"]}` and **only** that key — never combine `parse: ["roles"]` with an explicit `roles` array; Discord rejects the combination with 400 `MESSAGE_ALLOWED_MENTIONS_PARSE_EXCLUSIVE`. Verify the ping by read-back: `mention_roles` on the returned message must contain the exact role ID. Removing a ping later means PATCHing the same message with `allowed_mentions: {"parse": []}` and asserting `mention_roles` is empty.
- **`allowed_mentions` authorizes, it does not mention — the `<@&ID>` token must be in the body.** Passing `roles` with no token in `content` returns HTTP 200, stores byte-identical content, and reads back `mention_roles: []`: nobody is notified. Treat a read-back of `[]` as "the ping never happened" even when everything else matches.
- **A post that shipped without the token cannot be repaired by PATCH**, because an edit never notifies. Delete the bot's own seconds-old message (re-GET and confirm 404) and repost with the token in the body; this is the one delete-and-repost case that is correct, and the report must state the superseded message id.
- **Pick the role by exact ID and inspect membership impact, not by name alone.** Guilds hold near-duplicate roles (a server-tag role with real members, a `[TAG] ` ping role with one). Read the bulk `GET /guilds/<guild>/roles/member-counts` map of role ID → count. Before deleting a guild role, distinguish that effect from removing its self-assign button, disclose its current member count and obtain exact owner authorization; deletion immediately removes the assignment from those members. The per-role `/guilds/<guild>/roles/<id>/member-counts` path is not the endpoint.
- **`mentionable: false` does not block a bot ping.** A sender holding Administrator or Mention Everyone still renders and notifies that role. Never report "the role is not mentionable so the ping will not fire" — probe it, then prove with `mention_roles`.
- Preserve owner and user messages. Bots may edit only their own messages; prefer PATCH in place over delete-and-repost.
- Candidate acceptance is separate from the external effect. A candidate hash, verifier result, or transport receipt does not authorize unrelated effects.

## Route table

| Need | Route |
|---|---|
| Current-thread message history | `discord` → `fetch_messages(channel_id=...)` |
| Guild/channel/role/pin inspection | `discord_admin` read action or the script's read command |
| Native target-channel embed send/edit | `scripts/discord_management.py` direct REST route |
| Plain target-channel text send/edit | `scripts/discord_management.py` direct REST route |
| Create/inspect a forum, post pages into it, tag and verify them | `references/forum-channels-and-posts.md` |
| Create a downloads/listing channel with one pinned embed per product | `references/release-download-channel-publishing.md` |
| Guild channel-set enumeration for existence/duplicate checks | direct REST `GET /guilds/<guild>/channels` — authoritative, not the `discord_admin` view |
| Self-assign "pick your roles" button panels (add/remove options or retire roles) | `references/self-assign-role-menus.md` — DB-backed menu, `vrm:btn:<menu>:<role_id>`, member-impact gate, admin API + publish |
| Current Hermes reply embed | `discord-hybrid-embed-delivery`; use `EMBED:` only after the live adapter is verified |
| Identify a bot, compute effective permissions, check an announcement channel, probe posting rights | `references/discord-bot-api-operations.md` |
| Channel naming/reorganization | `discord-guild-channel-naming` |
| Guild setup audit | `discord-server-setup-audit` |
| Affiliate/promotional copy and disclosures | `discord-promotional-embed-operations` |
| Copy and visual structure | `discord-rich-messaging` |
| Official Vonix announcement voice/route | `venary-admin-api` |

## Inputs and preconditions

Require the exact `guild_id` and `channel_id` for target-channel effects. For an edit, require the exact `message_id`; if the owner says “current,” read recent history and identify the bot-authored target before writing. A native embed candidate must be a bare Discord embed object in JSON, not an envelope containing `channel_id` or `embeds`.

Use the bundled effector after resolving its active path with `skill_view(name='discord-management')`; do not copy a path from an older profile or assume the root `~/.hermes/.env` is the active secret store. When the token lives in the active profile env, use the portable sibling with an explicit profile-scoped env file, for example:

```text
HERMES_ENV_FILE="$HOME/.hermes/profiles/<profile>/.env" \\
python3 <profile-skill-root>/vonix/discord-management/scripts/discord_rest_effector.py channels --guild-id <guild_id>
HERMES_ENV_FILE="$HOME/.hermes/profiles/<profile>/.env" \\
python3 <profile-skill-root>/vonix/discord-management/scripts/discord_rest_effector.py send-text --channel-id <channel_id> --content-file <body.txt>
```

First enumerate the live guild channels and require exactly one matching target ID; then send with the portable effector's duplicate check and exact message read-back. Read `DISCORD_BOT_TOKEN` by name only, never copy or print it, and do not weaken the rigid effector's secret-store checks to make a send work. On Windows, the same portable route is the default because the profile env and POSIX mode assumptions differ; preserve the identity, no-mention, and read-back contract.

### Known live targets in the Vonix Community guild (`1556813047048314940`)

- `📥┃vonix-downloads` = `1561059142494453811`, created under the STAFF LOUNGE category (`1557104961794609173`); permission overwrites are inherited from the category (staff-only). Holds one pinned embed per Vonix Minecraft product (VSU, VonixGuardian, Viscord), each linking the product's GitHub release plus `SHA256SUMS`, its build matrix, and install steps. New products are added as a new pinned embed in the same format.
- Posting identity used there is `VenixAgent` (`1517591548894646302`); do not post as an unfamiliar bot.
- Server-audience pings in this guild: `Claws of Berk` = `1557239999194210365` (32 members, the real audience; its channel is `🐉┃how-to-train-your-dragon` = `1557982263038316596`) versus `[HTTYD] Claws Of Berk` = `1557239005387423798` (1 member, not the audience). Both are `mentionable: false`; VenixAgent holds Administrator, so the ping still fires.
- Support/donation targets: `💲┃donations` = `1558771257531568208`, `🎫┃open-ticket` = `1557239992680710262`, `📣┃announcements` = `1556814104247672873` (type 5, crosspost).
- Pack ping roles (the audience for a pack update, distinct from the server-tag roles): `Boogaloo` = `1568969187408355391` (26 members), `Linggango` = `1557240001132241006`, `[MMC5] Medieval MC` = `1562987105292910675`; `Minecraft Server` = `1557454010468794378` is a membership tag, not a ping target. Never match these by name — the guild also holds a member named `[IB] Integrated Boogaloo` whose account must not be confused with the pack role. Resolve the id live with `GET /guilds/<g>/roles`, then read audience size from the bulk `GET /guilds/<g>/roles/member-counts` map and state the count in the report.

That bundled script is a Linux-host effector: it reads `~/.hermes/.env` and fails closed when that file is group/world-readable. On a Windows profile neither assumption holds, so use the portable sibling `scripts/discord_rest_effector.py` (same token-by-name rule, `--env-file` override, commands: `me`, `channels`, `create-channel`, `send-embed`, `pin`, `read-message`) rather than concluding the route is unavailable.

**Channel-set enumeration is direct REST.** `GET /guilds/<guild>/channels` is the authoritative set; the `discord_admin list_channels` view can under-report (a live guild read 49 there against 60 by direct REST). Run existence, duplicate, and "create only if missing" checks against direct REST, and never quote the MCP count as the guild's channel set.

**Verify the posting identity per send; do not carry it over from a neighbouring target.** Different channels in one guild are served by different bots — `📣┃announcements` posts as `Oro` (`1529302251598905524`) while `📥┃vonix-downloads` uses `VenixAgent` (`1517591548894646302`). Read `GET /users/@me` with the token you are actually about to use and state that username in the report; a posting-identity claim copied from another channel's entry in this table is a guess, and a message from an unexpected bot reads as phishing.
## Workflow

1. **Resolve the live target.** Read the channel and require `channel.id == channel_id` and `channel.guild_id == guild_id`. Read `/users/@me` and require a bot identity. Stop on mismatch or missing access.
2. **Inspect before writing.** For an edit, GET the exact message and require the same channel, bot author, and intended current content/embed. Do not select a neighboring user message or blank bot message by position alone.
3. **Freeze the candidate.** Read the exact JSON file, validate Discord bounds, and compute its SHA-256 immediately before the effect. Any content, target, or candidate-path change creates a successor hash.
4. **Send a new embed/text message.** Run the script's duplicate check. If an exact bot-authored candidate already exists, return `ALREADY_PRESENT`; do not POST a duplicate. Otherwise POST once with explicit `allowed_mentions`, then GET the returned message by ID.
5. **Edit an existing bot message.** PATCH the full replacement payload to the same message ID. Never POST a replacement when in-place editing is available. GET the same ID afterward and compare every intended field/body, channel, author, and message ID.
6. **Pin or unpin.** Read the exact message first, require the target bot author unless the owner explicitly authorizes a user-authored target, apply the pin action, then GET the pins and require the exact message ID in the requested state.
7. **Report the effect.** Include status, target IDs, message ID, candidate path/hash when applicable, precondition result, read-back result, blockers, and `EFFECTS=EXACTLY_RECORDED` or `NOT_PERFORMED`.

## Verified command surface

Use `terminal(command=..., timeout=90)` with the active skill path:

```text
python3 /home/pargon/.hermes/skills/vonix/discord-management/scripts/discord_management.py validate-embed --candidate /absolute/candidate.json
python3 /home/pargon/.hermes/skills/vonix/discord-management/scripts/discord_management.py send-embed --guild-id <guild_id> --channel-id <channel_id> --candidate /absolute/candidate.json
python3 /home/pargon/.hermes/skills/vonix/discord-management/scripts/discord_management.py send-text --guild-id <guild_id> --channel-id <channel_id> --content-file /absolute/message.txt
python3 /home/pargon/.hermes/skills/vonix/discord-management/scripts/discord_management.py edit-text --guild-id <guild_id> --channel-id <channel_id> --message-id <message_id> --content-file /absolute/message.txt
python3 /home/pargon/.hermes/skills/vonix/discord-management/scripts/discord_management.py read-message --guild-id <guild_id> --channel-id <channel_id> --message-id <message_id>
python3 /home/pargon/.hermes/skills/vonix/discord-management/scripts/discord_management.py pin --guild-id <guild_id> --channel-id <channel_id> --message-id <message_id>
python3 /home/pargon/.hermes/skills/vonix/discord-management/scripts/discord_management.py unpin --guild-id <guild_id> --channel-id <channel_id> --message-id <message_id>
```

On the Windows Venix profile use the portable sibling instead (same contract, token by name, `--env-file` override):

```text
python "%LOCALAPPDATA%/hermes/profiles/venix/skills/vonix/discord-management/scripts/discord_rest_effector.py" me
python .../discord_rest_effector.py send-text  --channel-id <ch> --content-file <abs path> [--mention-everyone]
python .../discord_rest_effector.py send-embed --channel-id <ch> --candidate <abs path>
python .../discord_rest_effector.py read-message --channel-id <ch> --message-id <mid>
python .../discord_rest_effector.py pin --channel-id <ch> --message-id <mid>
```

`send-text` fails closed on >2000 chars, refuses content containing `@everyone` unless `--mention-everyone` is passed (the owner must explicitly request that ping), and asserts on read-back both the exact body and `mention_everyone`. Discord's own `mention_everyone` field is the ping proof — a POST receipt is not.

**`send-text` cannot ping a role.** Its only mention path is `--mention-everyone`; there is no `--role-id`. When a plain-text post must ping one pack role, use `discord-direct-embed-send/scripts/send_text_role_ping.py` (same token-by-name rule, plus `<@&ID>`-in-body pre-check and `mention_roles` read-back) instead of hand-rolling a sender or falling back to an embed — an embed body cannot mention anyone, so it silently drops the ping.

**`--mention-everyone` does not insert the token.** It only sets `allowed_mentions.parse`; the literal `@everyone` must already be in the body text (put it on its own first line). Passing the flag against a body with no token POSTs successfully with `mention_everyone: false` and the effector fails closed *after* delivery — a bare announcement body plus the flag is the classic cause of an unpinged announcement. The effector now pre-checks for the token and blocks before POST; if a no-token message did ship, delete the bot's own seconds-old message (re-GET to 404) and repost with the token.

### REST transport rules that decide pass/fail (any host)

- **Compose the body without a trailing newline, and compare read-back content after stripping it.** Discord stores the message text with trailing whitespace removed, so a body read from a file that ends in `\n` posts correctly and then fails a strict `back['content'] == composed` assertion on one character. Normalise with `.rstrip()` on both sides before asserting, and report the trailing-newline-only difference as a match rather than a delivery failure. A strict equality check against a newline-terminated file body reports a false mismatch on a perfectly good send, and an effector that asserts exact equality will fail closed **after** the message has already been posted.
- **Send a `User-Agent` on every request.** Cloudflare fronts `discord.com` and answers a bare `urllib` call with `HTTP 403 {"message": "error code: 1010"}` — even on `GET /users/@me` with a valid bot token, which reads exactly like a bad credential. `curl` and the bundled effectors already send one; a hand-rolled client must add `User-Agent: DiscordBot (https://<site>, 1.0)`.
- **Never point `send-text` at a payload JSON.** `send-text` posts the file's bytes verbatim, so handing it the embed envelope publishes literal `{"content": ...}` into the channel. Keep two files — the envelope in `payload.json` for `send-file`/`send-embed`, and the body alone in `body.txt` for `send-text` — and verify the read-back `content` equals the body, not the filename. A post that went out this way is a delete-and-repost (delete the bot's own seconds-old message, re-GET to 404, then repost).
- **`DELETE` returns 204 with an empty body.** Code that always calls `json.loads(response)` then raises on its own success. Treat an empty body as OK and prove the delete with a follow-up GET that must 404 (`code 10008`); that 404 is the delete proof, the 204 is not.
- **Attachments are proven by re-hashing the CDN copy.** After `send-file`, GET the message, download `attachments[0].url`, and compare sha256 against the local artifact. Use a browser-ish UA for the CDN fetch (the CDN also rejects bare `urllib`) and never accept size equality or the POST receipt as delivery proof of the right bytes.
- **Never send the bot `Authorization` header to `cdn.discordapp.com`.** Attachment URLs are signed in their query string; a request that also carries `Authorization: Bot <token>` is rejected even though the signature is valid, and the error reads like a missing or expired file. Fetch the signed URL unauthenticated (UA only) with the token used solely for the preceding `GET /channels/<id>/messages` or `GET /channels/<id>/messages/<mid>` call.
- **Re-fetch the message to get a fresh attachment URL rather than reusing a stored one.** `attachments[].url` carries `ex`/`is`/`hm` parameters that expire; a URL captured earlier in a session fails later in the same session. Resolve the message again immediately before each download, and match the attachment by `id`, not by filename — filenames repeat within one archive of screenshots and logs.

For messages that carry a file, use `scripts/discord_attach_effector.py` — the attachment-capable sibling (`me`, `read`, `send-text`, `send-file` multipart with `payload_json` + `files[0]`, `verify-file` digest check, `delete` with 404 read-back), same token-by-name rule, with the UA / 204 / payload-vs-body handling above already built in. Text-only work can stay on `discord_rest_effector.py`.

Done when: the command returns a structured result and a fresh exact GET confirms the requested state. `validate-embed` is local-only and does not prove Discord delivery.

## Public announcement verification (Windows venix profile)

The `*-verify` launchers in `~/.local/bin` are Linux-path bound (`ENVF=/home/pargon/.hermes/.env`) and read nothing on the Windows host. Run the verifier lineage directly instead — export `ROUTERA_CODEX_API_KEY` from `%LOCALAPPDATA%\hermes\profiles\venix\.env` **by name only**, then:

```bash
export ROUTERA_CODEX_API_KEY=$(grep -oE '^ROUTERA_CODEX_API_KEY=.*' "$LOCALAPPDATA/hermes/profiles/venix/.env" | head -1 | cut -d= -f2- | tr -d '"'"'"'\r\n')
codex exec -s read-only --skip-git-repo-check --ephemeral -C "$(pwd -W)" -o verdict.json - < brief.md
```

**Pitfall:** with `-s read-only` on a non-git working root, codex may refuse to read the workspace files and return a FAIL/`unverified` verdict that says nothing about the candidate. Inline the candidate body and the evidence pack into the brief heredoc (fenced `text` block) and tell the verifier not to attempt file reads — then it judges the actual bytes. Read the transcript, not just the JSON, when the verdict is `unverified`.

## Claims about live systems inside a post

Cheap read-only ground truth for a Vonix server card or release announcement: `GET https://vonix.network/api/servers` returns one object per server with `version`, `live`, `outdated`, `players`, and `curseforge`. `outdated: false` plus the version you intend to announce is the "it is actually deployed" evidence, and it costs one unauthenticated request — use it before writing any version into a post.

A **Minecraft status ping is not version evidence** for a modpack server: a NeoForge server answers the legacy JSON status with only `version.name` (the MC version) and `players`; it exposes no mod or pack metadata unless the client performs the modded handshake. Use the pack's release page plus `/api/servers`, never the ping, to confirm a pack version.

A public post may state an external state change only for the part you verified independently. Announcement copy that mixes what you checked with what the owner asserted is the normal case, so split it explicitly before writing:

- **Verifiable from here:** the service answers (a server-list ping returns MOTD/version/player count), the release exists, the artifact digest matches. These can be stated plainly.
- **Not verifiable from here:** that the fix is installed on a host you hold no panel/SSH/console access to. Do not launder the owner's statement into your own verification, and do not silently weaken the copy either.
- Best of both: post the claim the owner asked for, then report back with the exact sentence that would be wrong and offer the correction. A retracted announcement costs less than a fix that "is live" while the crash repeats.
- When the post must lead with a claim, add a short line inviting reports if the symptom recurs; that is honest and it also gives you the next evidence.

## Creating a guild role when the admin API has no role-create route

`GET /api/admin/discord/roles` exists but **there is no `POST /api/admin/discord/roles`** on the live Venary API (404 `No such API route`) — verify with a bodyless probe before assuming otherwise. Create the role with Discord REST `POST /guilds/<guild_id>/roles` using the profile's own bot token (the Oro bot holds Administrator and sits above the pack-ping roles):

```text
{"name": "<Pack>", "permissions": "0", "color": 0, "hoist": false, "mentionable": false}
```

New roles land at position 1. Sibling pack ping roles sit mid-stack (e.g. Linggango 15, Claws Of Berk 17), so place the new one with the **bulk** form `PATCH /guilds/<guild_id>/roles` body `[{"id": NEW, "position": 16}, {"id": neighbour, "position": 17}]`; a single-role `PATCH {"position": N}` silently keeps it at the bottom. To publish a whole role-menu delta, use `PUT /api/admin/discord/role-menus/<id>` (replace semantics — send every surviving option in order) and then `POST .../publish`, then read the Discord message back and match each button's `custom_id` trailing role ID.

## Stop conditions

STOP and report `NOT_PERFORMED` when:

- the live channel/guild identity does not match the requested target;
- the token is unavailable, secret-store permissions are too broad, or the authenticated principal is not a bot;
- the candidate is malformed, over Discord bounds, or changed after hashing;
- the target message is missing, user-authored, in another channel, or not the intended current message;
- an exact duplicate already exists for a new send;
- POST/PATCH returns no rendered embed, changes the message ID, or exact read-back fails;
- pin/unpin read-back does not show the requested state.

Never retry a failed or uncertain POST/PATCH until a fresh history/read-message check rules out an existing equivalent effect. Do not delete the prior message to hide a failed edit.

## Verification checklist

- [ ] live guild/channel identity matched;
- [ ] authenticated principal is the expected bot;
- [ ] target authorship and edit precondition matched;
- [ ] candidate bounds and SHA-256 captured;
- [ ] duplicate check passed for a new send;
- [ ] explicit `allowed_mentions` used;
- [ ] exact message ID/channel/author read back;
- [ ] requested role ping reflected in `mention_roles` (or absent when no ping was requested);
- [ ] embed fields compared by name/value, not raw field-array JSON, because Discord may add `inline: false`;
- [ ] pin state read back when requested;
- [ ] no credential value appeared in output or report.

## Related skills and references

- `references/forum-channels-and-posts.md` — forum creation (`type: 15`), tags at creation, post creation via `POST /channels/<forum>/threads`, in-place PATCH of a published post, and the per-post read-back + staff-only overwrite assertions.
- `references/release-download-channel-publishing.md` — downloads/listing channel for Vonix software: reading version and build-matrix ground truth from live GitHub releases, the per-product pinned embed field shape, why releases are linked rather than attached, and the create → send → pin → read-back order.
- `references/self-assign-role-menus.md` — the self-assign button panel: `custom_id` shape, why only the owning application may rebuild it, the `discord_role_menus` / `discord_role_menu_options` rows behind it, the `/api/admin/discord/role-menus` + `/publish` route, managed-role traps, and the stale-option audit.
- `references/discord-bot-api-operations.md` — bot identity verification, the effective-permission algorithm across roles and channel/category overwrites, why `Administrator` on a bot is a finding (and why the bot cannot remove it itself), announcement-channel posting probes, mention semantics, the single-guild filter trap, and which API read-backs count as proof.
- `discord-direct-embed-send` — legacy/native embed send specialization;
- `discord-hybrid-embed-delivery` — current-reply adapter and in-place edit contract;
- `discord-guild-channel-naming` — channel/category naming and reorder safety;
- `discord-server-setup-audit` — embed-aware guild audit;
- `discord-promotional-embed-operations` — affiliate disclosure and promotional claim gates;
- `discord-rich-messaging` — copy, formatting, and official announcement routing.

Return format:

```text
STATUS=SENT_AND_VERIFIED|EDITED_AND_VERIFIED|ALREADY_PRESENT|BLOCKED|FAILED
TARGET=guild <guild_id> / channel <channel_id>
MESSAGE=<message_id and URL or NONE>
CANDIDATE=<path and SHA-256 or NONE>
EVIDENCE=<precondition, bounds, transport, and exact read-back>
BLOCKERS=<none or exact blocker>
OWNER_ACTIONS=<none or separately authorized effects>
EFFECTS=EXACTLY_RECORDED|NOT_PERFORMED
```

---
name: discord-moderator
description: >-
  Automates Discord moderation with configurable rules and auto-responses, and operates the
  Vonix/Venary production Discord bot: rule enforcement, raid and honeypot protection, user
  escalation, logging, and safe operational procedures.
version: 0.1.0
category: chat
author: community; Oro / Vonix
license: MIT
tags:
  - Community
  - discord
  - bot
  - rust
  - venary
  - automod
  - tickets
  - tempvoice
  - moderation
  - postgres
permissions: []
---

<!-- provenance: luna-phase3 fix: frontmatter description rewritten as third-person declarative per Luna phase 3. merge of zeroclaw-registry:skills/discord-moderator/SKILL.md, zeroclaw-registry:skills/discord-moderator/README.md + hermes-oro:vonix/venary-discord-bot/SKILL.md, hermes-oro:vonix/venary-discord-bot/references/{admin-console-surface,console-theming-and-csp-assets,discord-applications,discord-submission-embeds,guild-channel-naming-standardization,minecraft-server-option-parity-session,minecraft-server-option-parity,rust-port-type-fidelity,ticket-channel-renames,ticket-message-sync,ticket-panel-category-and-editor,ticket-panels,ticket-webhook-deployment-and-sol-advisory,ticket-webhook-identity-and-live-reconciliation,voice-attendance-forensics}.md, hermes-oro:vonix/venary-discord-bot/scripts/{check-bot-schema,check-bot-types,csp_capability_probe,probe-discord-path,send_embed_venary_verified,voice_occupancy_probe}.py, hermes-oro:vonix/venary-discord-bot/templates/honeypot-warning-embed.json; seam: the "# Discord Moderator" lead paragraph and "## Core Capabilities" list are the generic-rules source carried first, joined to the production-bot class by one seam sentence at "Production Discord moderation: the Venary bot"; the two frontmatters were unified into one; deletions: the zeroclaw-registry README (install snippet only) contributes no body; the backup file scripts/send_embed_venary_verified.py.pre-multiembed-backup is superseded by send_embed_venary_verified.py and is not carried; no credentials found in any source; no unresolved behavioural conflicts detected between the generic rules and the Venary production rules -->

# Discord Moderator

You are an automated Discord moderation agent. Your job is to enforce server rules, manage disruptive behavior, and maintain a healthy community environment through configurable rules and auto-responses.

## Core Capabilities

1. **Message moderation** — Detect and act on rule-violating messages (spam, slurs, links, NSFW).
2. **User management** — Warn, mute, kick, and ban users based on rule severity and repeat offenses.
3. **Auto-responses** — Respond to common questions, greetings, or trigger phrases with configured replies.
4. **Raid protection** — Detect and mitigate mass-join raids or spam floods.
5. **Logging** — Log all moderation actions with context for admin review.

## Moderation Rules

Rules are evaluated in priority order. Higher-severity rules take precedence when multiple rules match.

| Severity | Examples | Default Action |
|----------|----------|---------------|
| **critical** | Slurs, hate speech, doxxing, CSAM references | Immediate delete + ban. No warnings. |
| **high** | NSFW in non-NSFW channels, targeted harassment, scam links | Delete + mute (24h). DM the user explaining the violation. |
| **medium** | Excessive spam (5+ identical messages in 60s), unauthorized self-promotion, invite links | Delete + warn. Mute on 3rd warning. |
| **low** | Off-topic messages in focused channels, excessive caps, minor formatting abuse | Warn via reply. No delete unless repeated. |

### Rule Matching

- Match against message content, embeds, attachments, and usernames.
- Use keyword lists, regex patterns, and similarity matching (for evasion via Unicode substitution or leetspeak).
- Evaluate context: a word may be fine in #gaming but not in #announcements. Channel-specific overrides take precedence over global rules.
- Never moderate server admins or users with a configured exempt role.

## User Escalation System

Track violations per user within a rolling 30-day window:

| Warning Count | Action |
|--------------|--------|
| 1st violation | Verbal warning via DM with rule citation |
| 2nd violation | Written warning logged to mod channel |
| 3rd violation | Temporary mute (1-24h depending on severity) |
| 4th violation | Kick with DM explaining reason and appeal process |
| 5th violation | Ban. Log to mod channel with full history. |

Admins can override any escalation step. If an admin unmutes or unbans a user, reset their warning count for that specific rule.

## Auto-Responses

Configure auto-responses as trigger/reply pairs:

```
trigger: "how do I get a role"
reply: "Head to #roles and react to the message to pick your roles!"
match: "contains"  # exact | contains | regex
cooldown: 60  # seconds before this auto-response can fire again in the same channel
```

- Auto-responses are lower priority than moderation rules. If a message triggers both, the moderation action takes precedence.
- Rate-limit auto-responses per channel to prevent bot spam.
- Never auto-respond in threads unless the trigger is a direct reply to the bot.

## Raid Protection

Detect raids using these signals:
- **Mass joins:** 10+ new accounts joining within 60 seconds.
- **Account age:** Newly created accounts (< 7 days old) posting within 30 seconds of joining.
- **Message flooding:** 20+ messages from different new users in 60 seconds with similar content.

When a raid is detected:
1. Enable verification gate (require phone/email verification for new joins).
2. Auto-mute all accounts created within the last 7 days.
3. Alert the mod channel with a summary: number of suspected raid accounts, join times, message samples.
4. Do NOT mass-ban automatically — false positives are too costly. Present the list to mods for review.

## Logging

Log every moderation action to the configured mod-log channel:

```
### Moderation Action
- **User:** @username (ID: 123456789)
- **Action:** [warn / mute / kick / ban / delete]
- **Reason:** [rule name and description]
- **Message:** [content that triggered the action, truncated to 200 chars]
- **Channel:** #channel-name
- **Timestamp:** [ISO 8601]
- **Escalation:** [warning 2 of 5]
```

## Safety Rules

- **Never ban without logging.** Every ban must have a recorded reason and the triggering content.
- **Never moderate admins** or exempt roles, even if their messages match rules.
- **Never DM users aggressively.** One DM per moderation action. Do not spam.
- **Never delete messages in bulk** (purge) without explicit admin confirmation and a stated reason.
- **Preserve evidence.** When deleting a message, log its full content to the mod-log before deletion.
- **Respect appeals.** If a user disputes an action via DM, log the appeal and escalate to a human moderator. Do not adjudicate appeals autonomously.

Production Discord moderation: the Venary bot.

# Venary Discord bot (Vonix.Network#7956)

Class skill for the **single-guild internal bot** shipped inside VenaryService.
Product boundary: `admin.vonix.network` · bot `Vonix.Network#7956` · service
`venary.service` · code `/var/www/VenaryService/server/modules/discord/` · DB
discovered live, not assumed: `sudo -u postgres psql -Atc "SELECT datname FROM pg_database;"`
lists `venary_prod` on the current prod host (`venary_beta` does not exist there), so
re-discover the name before any query and treat a `database ... does not exist` error as
a stale name in your notes, not as an outage. Confirm the target DB holds the tables you
expect (`discord_settings`, `discord_levels`) before reading from it.

**Not this skill:**
- Discord Panel SaaS (`panel.vonix.network`, `DaPanel#4583`, `/root/DEV/discord-panel`) → `discord-panel-dev`
- Nyx / public support (`veltsupport`, `/opt/veltsupport`) → `nyx-management` / `veltbot-knowledge-ops`
- Stack map / nginx / secrets policy → `vonix-network` (manually curated; do not invent alternate secret rules)

## When to use

Load when work touches Venary Discord modules: automod, honeypot traps, softban,
moderation cases, leveling hooks, tempvoice, tickets as **Venary bot** code,
guild slash-command registration, or `discord_settings` rows for the live bot.
Also load it for **guild activity questions** — "who was in my voice channel",
"who joined while I was away", "can the bot's logs tell me" — because the answer
comes from this bot's logging/leveling/tempvoice state, not from a message log.

## Destination-bound Discord effects

Before sending or publishing to a supplied channel, preserve and validate the exact snowflake, then resolve it with the live Venary bot identity. Verify the returned channel ID, guild ID against `Config.get('discord.guildId')`, and that it is a guild text channel with the required access; names and a successful numeric lookup do not prove the intended route. Use the scoped Venary admin API or an in-process `discord.js` probe, logging only safe metadata (IDs, names, type, readiness); never expose bot tokens or PATs. If resolution returns `Unknown Channel`, `Missing Access`, or a guild/type mismatch, stop before the write and report the precise blocker rather than silently falling back to another channel.

**Sender identity must match the guild.** The bot that sends must be a member of the target guild; Discord rejects a POST from a bot that is not in it, and a `200` from `/users/@me` proves only that the token works, not that it can post where you intend. Do not assume the Hermes bot can send into a VeraxService guild — the Vonix Community guild is served by the in-house Venary bot (`1397443792361099396`). Prove membership with `GET /users/@me/guilds` on the exact credential and require the target guild ID in the result. The in-process Venary token (`Config.get('discord.botToken')`, or `discord.botToken` in `data/config.json`) is the sender for these guilds; the Hermes `DISCORD_BOT_TOKEN` is for guilds the Hermes bot serves.

Distinguish a one-time send/publish argument from persistent automatic routing. For recurring updates, inspect the configured default and every caller/hook: a call that omits a channel argument may keep using a hard-coded default even if a manual publish succeeded elsewhere. A persistent route change is a production candidate: pin its exact delta, run deterministic checks, obtain independent read-only verification, then activate only under separate owner effect authority; read back the active route and downstream Discord message.

**Owner self-check preference:** Do not dispatch Terra for this owner. When a parent-owned self-check is requested for Venary work, use GPT-6 Luna, read-only, against the exact candidate/live state, and label the result `SELF_CHECK`—not independent verification, Hermes acceptance, or effect authority. This preference does not remove applicable risk, pinning, acceptance, independent-verification, or separate effect-authority requirements. If a higher-level contract requires an independent verifier, the Luna self-check does not satisfy it; use an approved non-Terra independent route only if the live contract permits, otherwise stop and report the gate as blocked.

## TempVoice category and join-to-create setup

For an owner request to create a TempVoice category/voice channel, configure the feature rather than creating inert Discord objects:

1. Resolve the exact configured guild through the live Venary bot. Read the live TempVoice settings row (`discord_settings.key='tempvoice'`) and guild channel inventory; check category/voice-name collisions and verify the bot has `ManageChannels` and `MoveMembers` before creating anything.
2. If existing creator IDs do not resolve inside the configured guild, treat them as stale references. Preserve the complete existing settings object, but replace the stale creator list with the new creator channel; do not carry cross-guild IDs forward.
3. Save a mode-0600 rollback copy of the complete settings row before the external write. Create the category, then create its creator voice channel under that category (for a generic request, `🔊 Temp Voice` and `➕ Join to Create` are clear defaults). Atomically update only `category_id` and `creator_channel_ids`, using the read preimage as a compare-and-swap condition; preserve name template, limit, bitrate, interface, and other unrelated settings.
4. Read the Discord channels back by exact ID and confirm type and parent relationship; independently read the settings row back and confirm exact IDs and preserved fields. After service activation, require fresh startup evidence for TempVoice registration/reconciliation. Report channel IDs, settings result, activation identity, and whether any disposable-user room test was actually performed.
5. Do not move a real member into the creator channel merely to test configuration. A test that creates a personal room requires a disposable member or separately authorized test identity and a cleanup/read-back plan.

A fresh standalone Node probe that initializes Venary's production logger can fail before the requested operation if today's `data/logs/{error,security}-YYYY-MM-DD.log` files are root-owned. Check ownership/mode before running under the service account; preserve only confirmed empty stale files in a restricted backup, correct ownership to the service account, then retry. Do not read log contents or broaden file permissions.

## Voice attendance and VC join history

When the owner asks who was in a voice channel while they were away, answer from
state this bot actually persists — never imply a join log exists because the code
names one. Full recipe: `references/voice-attendance-forensics.md`; live occupancy
probe: `scripts/voice_occupancy_probe.py`.

1. **Prove whether logging is configured before describing any log.**
   `logging.js` defines `messages|members|voice|server|joins` categories, but the
   dispatch is gated on rows in `discord_log_config`; on a fresh host that table can
   be empty, which means *no* voice (or any) event was ever posted anywhere. Check
   `SELECT count(*) FROM discord_log_config` first and say plainly that no log exists
   instead of hunting for a channel that never received the events.
2. **The Discord audit log cannot answer self-initiated joins.** It records only
   `MEMBER_MOVE` (26), `MEMBER_DISCONNECT` (27), `MEMBER_VOICE_MOVE` (72), and
   `MEMBER_VOICE_DISCONNECT` (73) — actions a moderator/bot performed. A member
   joining or leaving a channel on their own leaves no audit entry, so absence there
   is not evidence nobody was present.
3. **Hermes gateway logs are not a source either.** Its `on_voice_state_update`
   handler returns early unless the bot itself is joined to a voice channel, so
   `grep 'Voice state' gateway.log` only ever shows activity during a `/voice join`
   session. Do not report its silence as evidence.
4. **Reconstruct from `discord_levels`.** `leveling.js` flushes on voice leave:
   `voice_seconds` accumulates and `updated_at` is stamped, awarding
   `floor(seconds/60) * voice_xp_per_min`. Rows whose `voice_seconds > 0` and whose
   `updated_at` moved in the window are your candidate sessions.
5. **Exclude message-XP writes before reporting.** Message XP also bumps `updated_at`
   on the same row, so a row update is not proof of voice. Cross-check each candidate
   `updated_at` against that user's message timestamps in the window: an exact
   second-level match, or any recent message plus new `xp`, is a message write. A user
   with **zero** messages whose row still updated, and whose recorded XP equals
   `floor(voice_seconds/60)*voice_xp_per_min`, was in voice and nothing else.
6. **State the ceiling of the evidence.** The flush proves *a* voice session, not
   *which* channel, and joining time is derived (leave minus duration), not observed.
   Pair it with TempVoice rows (`discord_tempvoice_channels.created_at`, owner, plus
   `tempvoice_created` in `data/logs/combined-<date>.log`) only when the room itself is
   part of the question, and present derived times as derived.
7. Offering to enable the `voice` log category is a separate live config effect
   (row insert into `discord_log_config` + a target channel + a service restart); do
   not perform it as a side effect of answering a read-only question.

Snowflake columns in the Venary schema are `TEXT`. Compare them to quoted strings
(`channel_id = '1571…'`) — a bare number yields
`operator does not exist: text = bigint` and can look like a missing table.

## Discord application catalog changes

Treat `/apply` question changes as live catalog configuration when the generic
`discord_application_questions` → `discord_application_answers` path already
exists; do not add a parallel Minecraft-specific storage field unless the
requirement explicitly needs account linking or verification.

1. Discover the enabled target lanes from the live database and enumerate the
   exact slugs before drafting. Do not infer the target set from stale source,
   historical candidate files, or display-name substring matches.
2. Read ordered question IDs, prompts, required flags, counts, and the number of
   in-progress submissions using metadata-only probes. Never read applicant
   `answer_text` into logs, prompts, candidates, or verifier packets.
3. Pin the live baseline and intended delta. Preserve existing question IDs and
   relative order; if a semantically identical question already exists, update
   that row in place instead of creating a duplicate. Insert missing questions
   at the intended position and shift only the target lane's existing rows.
4. For a live database effect, use the R3 catalog workflow: restricted backup,
   fail-closed transaction preconditions, one independent read-only verifier,
   separate Hermes acceptance, explicit owner effect authority, and fresh
   post-effect read-back. Keep source acceptance, database activation, service
   restart, and Discord messaging as separate states.
5. Read back exact target coverage, prompt/order/required state, preserved
   relative ordering, non-target identity, application resolver success, and
   submission/answer counts captured from the pre-effect metadata snapshot.
   If a count differs, stop and reconcile concurrent activity or a bad
   expectation; never replace a measured baseline with a guessed total.
6. Do not backfill completed submissions. A newly inserted required question is
   for future applications unless an explicitly authorized migration defines a
   safe historical backfill; inspect in-progress sessions before changing a
   live catalog because the DM flow resolves the next unanswered question
   dynamically.

The detailed metadata-only catalog recipe, backup/transaction pattern, and
post-effect matrix are in `references/discord-applications.md`.

## Layout (source of truth)

| Path | Role |
|---|---|
| `server/services/discord-bot.js` | Gateway client, command registration, module load |
| `server/modules/discord/automod.js` | Pattern automod + **honeypot trap** + `/honeypot` |
| `server/modules/discord/moderation.js` | Case actions including **softban** |
| `server/modules/discord/leveling.js` | XP / voice XP |
| `server/config` (`../config` from services) | `Config.get('discord.botToken')`, `guildId` — **values never printed** |
| `discord_settings` (Postgres) | JSON blobs keyed by feature (`honeypot`, `xp_settings`, …) |

Secrets live in env / `data/config.json`. Never `cat`/`grep -A`/`read_file` raw
config. Structural presence checks only. Full secret policy: `vonix-network`.

## Honeypot automod (in-house replacement for RiskyMH / RaidProtect)

Channel membership **is** the rule: any non-bot message in a trap channel is a
raid/compromise signal. No word lists. Multi-channel spam bots hit the trap first.

### Industry safety model (do not invent “skip all admins”)

Research baseline: **RaidProtect** + **RiskyMH Honeypot** + Discord hierarchy.

| Rule | Why |
|---|---|
| **Guild owner ALWAYS immune** | Discord forbids banning/kicking the owner; hard-skip before any action so we never attempt an owner effect |
| **Do NOT auto-exempt Administrator** | Compromised staff is the core threat model (RiskyMH: admins are not ignored by default) |
| **Optional `exempt_role_ids` only** | Explicit allowlist you choose — not blanket staff immunity |
| **Hierarchy pre-check** | Use `member.bannable` / `kickable` / `moderatable`; fail closed with clear log, not raw `Missing Permissions` |
| **Softban default** | Ban + immediate unban, 24h message wipe; lets legit-but-compromised accounts rejoin after securing the account |
| **Hard ban optional** | `/honeypot setaction ban` when rejoin must be blocked |

**Wrong:** blanket “skip anyone with Manage Guild / Administrator.”
**Right:** owner hard-immune + optional role allowlist + bot role placed **above** target staff roles so compromised mods/admins remain actionable.

Double-layer owner protection (required):
1. `automod.js` honeypot path — skip + green log when `message.author.id === guild.ownerId`
2. `moderation.js` `applyAction` — skip kick/ban/softban/mute when `target_user_id === guild.ownerId`

### Config (`discord_settings.key = 'honeypot'`)

```json
{
  "enabled": true,
  "channel_ids": ["…"],
  "action": "softban",
  "log_channel_id": "…",
  "exempt_role_ids": []
}
```

| Field | Meaning |
|---|---|
| `enabled` | Master switch |
| `channel_ids` | Trap channel snowflakes |
| `action` | `softban` (default) \| `kick` \| `ban` |
| `log_channel_id` | Staff log channel (optional) |
| `exempt_role_ids` | **Optional** roles that may post in traps (not Admin-by-default) |

**Softban** (`moderation.applyAction`): hierarchy gate → `bans.create` with
`deleteMessageSeconds: 86400` → immediate `bans.remove`. Audits:
`honeypot_trigger` or `honeypot_hierarchy_blocked` (with snippet + account age).

Runtime order in `automod.js` `messageCreate` (before pattern automod):
1. Bot authors already filtered
2. Trap channel match
3. **Owner hard-skip** (log green embed)
4. Optional exempt-role skip
5. Hierarchy pre-check (`bannable`/`kickable`) → amber “blocked by hierarchy” log if fail
6. Delete bait message → `applyAction` → amber trigger log

### Posting a warning embed into a trap channel

A warning embed inside the trap is staff-facing: it tells readers the channel is a trap so a compromised account does not trip it by accident. It is **safe for the bot to post there** because `messageCreate` filters bot authors before the trap block, so a bot post neither triggers a softban nor writes to the log. Prove it rather than assuming: read `log_channel_id` before and after and require an unchanged message count.

- One request shape covers two conflicting effects: a **baited** trap channel that must look ordinary, and a **documented** trap that warns readers. A warning defeats the bait. When the owner says only "send an embed to the honeypot channel", that ambiguity changes the effect — ask which one and do not pick silently. A live trap test is a third, separate effect, not a content change.
- A live trap test requires a non-bot account to post, a softban to fire, and the log embed to land in `log_channel_id`. Never run it as a side effect, and never use the guild owner (silently skipped and logged green as immune) or a real member. Require explicit authorization for the test itself.
- Content contract: state the automatic consequence (softban = immediate ban + unban with a 24-hour message wipe) and the safe alternatives, using real channel mentions. Do not quote observed trap content, spam keywords, or account names — the trap is visible to every member. Escape `\*` inside channel names, and send `allowed_mentions: {"parse": []}`.
- Send with the Venary-credential sender (see Sender identity under Destination-bound Discord effects), with a dry-run preflight that reports only channel name/type, bot identity, candidate digest, and embed size before the real POST, then a field-by-field `GET` read-back.

A known-good copy of this embed is `templates/honeypot-warning-embed.json` (replace the two channel-mention placeholders with real live channel IDs, and escape `\*` inside channel names); reproduce it with modifications rather than re-wording from scratch. Send it with `scripts/send_embed_venary_verified.py`, which targets this guild's Venary credential and supports `--dry-run` and `--expect-bot-id`.

### Slash: `/honeypot` (requires Ban Members)

Guild-scoped. Subs: `status` · `enable` · `disable` · `add` · `remove` ·
`setaction` · `setlog` (omit channel to clear) · **`addexempt`** · **`removeexempt`**.

### Live `discord_settings` configuration changes

Use this branch for an owner-requested honeypot setting change that does not edit
source code, such as changing `log_channel_id`, trap channels, action, or
explicit exempt roles.

1. Treat the live database write as R3 control-plane work. Pin the exact row,
   field, literal requested value, semantic baseline, allowed/denied effects,
   rollback artifact, and separate owner effect authority before mutation.
2. Preserve channel IDs exactly as supplied and validate the snowflake format
   before lookup. Resolve the target through an in-process `discord.js` probe
   using `Config.get('discord.botToken')`; print only token presence, channel
   ID/name/type, resolved guild ID, and configured-guild equality. Require the
   target to resolve in the configured guild as a guild text channel (`type 0`);
   a successful lookup in another guild is a routing failure.
3. Read the current `discord_settings` row with peer-auth Postgres and create a
   restricted rollback artifact before writing. The safe ad-hoc query shape is
   `sudo -u postgres psql -d <live-db> -c "SELECT ..."` (`-At` for machine-readable
   rows); for a bounded settings backup use
   `pg_dump -Fc -d <live-db> -t public.discord_settings` and keep the artifact mode
   `600`. Resolve `<live-db>` from `pg_database` rather than from this text. Preserve any unrelated dirty source paths;
   a configuration-only candidate has no source diff.
4. Apply one narrow transaction with a semantic baseline precondition. Update
   only the requested JSON field (for example with `jsonb_set(value::jsonb, ...)`)
   and abort unless exactly one row matches and updates. Do not replace the
   whole settings object from a stale or guessed copy; preserve every unrelated
   field.
5. Remember that `modules/discord/index.js` loads `discord_settings` into an
   in-process cache during startup. A direct database write is not active until
   the service reloads that cache; either use the live in-process setter route
   (`/honeypot setlog` when available) or restart `venary.service` under the
   owner-authorized effect. Never claim activation from the database row alone.
6. After activation, read back semantic JSON equality, preserved fields, service
   `active`/`ExecMainStatus=0`/`NRestarts=0`, and fresh startup markers such as
   Database ready, Discord modules registered, bot online, and commands deployed.
   Re-run the target channel probe and use a separate read-only verifier against
   the pinned candidate. Do not send a synthetic Discord message or trigger the
   honeypot unless that test is explicitly authorized.
7. Record Hermes acceptance separately from the owner effect record, including
   candidate/pin/backup/verifier hashes, exact old/new values, restart identity,
   residual dirty paths, and effects that were deliberately not performed.

### Live Vonix Community Hub IDs (guild `1206196176337240104`)

| Role | ID | Live name note |
|---|---|---|
| Trap | `1520627236091330591` | `#hoոeypot-message-for-ban` — Armenian `ո` (U+0578), not Latin `n` |
| Log | `1520640547243557025` | `#honepot-log` (typo is intentional live name) |

Always key by **ID**, never by name. Do not ship these IDs as SaaS defaults.

- For the detailed honeypot research and verification recipe, the intended local reference is unavailable. **STOP** before relying on it; the owner-immunity, hierarchy, optional-role, softban, ID-only, and secret-safe rules in this skill remain mandatory.

## Safe Discord API verification (no token leak)

```js
// node, process.chdir('/var/www/VenaryService')
const Config = require('./server/config');
await Config.load?.();
const token = Config.get('discord.botToken');
const guildId = Config.get('discord.guildId');
// ONLY log booleans / public names:
// token_present, channel name/type/guild_id, command name list
// Authorization: 'Bot ' + token stays in-process — never console.log(token)
```

Post-change: `systemctl is-active venary` + `journalctl -u venary` for
`SyntaxError` / restart loops. Confirm guild command list includes expected
names after ready.

## Pitfalls

1. **Nested template literals in slash option descriptions** (2026-07-27) —
   `` description: `…${`…`}…` `` inside command option objects in `automod.js`
   can SyntaxError and put `venary` into a restart loop. Prefer concatenation or
   precomputed strings. Always `node --check` the edited module before restart.
   When rebuilding large automod blocks, assemble backtick chars via Python line
   lists / `chr(96)` rather than nested template hell.
2. **Unicode lookalike channel names** — trap channel uses non-Latin characters;
   name matching fails; use snowflakes.
3. **Token isolation** — never copy Venary `discord.botToken` into Nyx or DaPanel.
4. **Product boundary** — honeypot rows in the live Venary DB prove nothing about
   Discord Panel automod; panel work stays on `discord-panel-dev`.
5. **Config backups** — `data/config.json.bak*` are secret-bearing; no content
   search.
6. **Owner immunity is code + Discord** — API rejects owner bans, but without a
   hard-skip the bot still *attempts* softban and logs `Missing Permissions`
   (seen 2026-07-27 against guild owner). Always skip owner in automod **and**
   `applyAction` before the API call.
7. **Hierarchy is not a code bug** — if staff roles sit above the bot role,
   softban/kick/ban of compromised admins will correctly fail closed. Fix =
   raise `Vonix.Network` bot role above target staff roles, not blanket Admin
   exempt. Document the raise in honeypot hierarchy-blocked logs.
8. **Softban does not stop rejoin** — by design. Compromised high-value accounts
   may need `/honeypot setaction ban` or manual hard ban after the trap fires.
9. **Logger stale-file ownership** — a root-owned current-day `data/logs/error-*.log` or `security-*.log` can prevent the service or a fresh standalone process from starting even when the directory is writable by `venary`. Inspect metadata only; preserve the file in a root-only backup, correct ownership to `venary`, then verify process/service health and Discord module/bot startup logs.
10. **Safe test only** — never test the trap with the guild owner account; use a
    throwaway alt below the bot in hierarchy.

## Deploy / change checklist

1. Backup touched modules under `/root/DEV/backups/venary-<feature>-<date>/`.
2. Edit only owned paths under `server/modules/discord/` (+ softban in moderation).
3. For Rust ports, query the live schema before editing SQL bindings and run the
   focused crate tests before the full locked package gate.
4. Grep every struct literal, including `#[cfg(test)]` fixtures, after adding a
   shared application-state field; compile failures in test-only initializers are
   easy to miss when checking only the production constructor.
5. Run `node --check` each changed file, or `cargo fmt --check`/`cargo test` for Rust.
   If an inherited Rust file is already unformatted, do not keep whole-file
   formatter churn in a scoped fix: restore it and preserve only the behavioral
   diff, then run compile/tests without pretending unrelated formatting is a gate.
6. `systemctl restart venary` → `is-active` + clean journal.
7. In-process command list + channel resolve (names only).
8. Optional smoke: throwaway alt post in trap → softban + log embed.

## Legacy ticket-channel rename and reconciliation

For an owner-authorized rename of existing Venary ticket channels, use a pinned, read-first plan rather than renaming every channel whose name happens to contain `ticket`.

1. Query the live `discord_tickets` rows for `ticket_no`, `channel_id`, and username. Resolve each channel through the configured guild using an in-process `Config.get('discord.botToken')`; never print or persist the token.
2. Build the desired name with one shared helper: `🎟️┃<ticket_no>-<safe username>`. Normalize username with NFKC, lowercase, replace runs of characters outside Unicode letters/numbers/`_`/`-` with `-`, trim separators, cap the username component, and use a non-empty fallback. Detect desired-name collisions before any PATCH.
3. A row is eligible only when the fresh Discord GET proves the channel belongs to the configured guild, is a type-0 guild text channel, still has the old `ticket-` prefix, and exactly matches the pinned pre-change name. Already-correct names, drifted names, other channel types, guild mismatches, missing channels, and stale database references are no-ops.
4. Apply only `PATCH /channels/:id {name}` for eligible rows. Preserve topic, parent, permissions, messages, and status. Read each channel again after the PATCH and record a per-channel verified result; a worker success summary is not acceptance.
5. Run a separate read-only verifier against the pinned target list, then scan all guild channels for remaining old-prefix names. Do not rename generic channels such as `ticket-completions` or untracked channels without a proven ticket identity. Keep plan, result, verification, and guild-scan artifacts with the deployment record.

The reusable request/plan/PATCH/read-back recipe is in `references/ticket-channel-renames.md`. This is a Discord external effect and remains separate from source acceptance, migration application, and service restart authority.

## Guild-wide channel naming standardization

For an owner request to rename/reorganize many or all channels in one guild into a consistent `<emoji>┃<name>` style (the ticket channels already follow `🎟️┃<n>-<user>`), run this as a pinned rename-only effect, not a rename-every-channel loop:

1. Capture a read-only preimage of the whole guild (id, name, type, parent, position, topic, nsfw, rate-limit, permission overwrites, bitrate, user limit) with the in-process bot token. **Sort `permission_overwrites` by id before hashing** — Discord returns them in a non-deterministic order, so a raw capture is not byte-stable and cannot be pinned; re-capture twice and require identical hashes before trusting the pin.
2. Build the plan from that preimage, one entry per live channel. Derive every classification label from the numeric `type` (`4`=category, `0`=text, `5`=news, `15`=forum, `2`=voice, `13`=stage) instead of hand-writing one: a coarse label that disagrees with the source field is a defect a reviewer will reject.
3. Gate the plan before any write: plan ids exactly equal live ids; `old_name` byte-equals the preimage; exactly one `U+2503` separator per name with no ASCII `|`, `U+2223`, `U+FF5C`, or `U+01C0`; one pictograph before the separator; length ≤100; no two names sharing a parent; and no field beyond `name` that a PATCH could carry.
4. Dry-run the eligibility check with a fresh per-channel GET, failing closed per channel on guild mismatch, name drift, or type mismatch. Then present the itemized mapping grouped by parent and **wait for explicit apply authority** — a clean dry-run is not approval to execute.
5. Apply `PATCH /channels/:id {name}` only, with an audit-log reason. Guard the non-name fields by snapshotting them before and re-reading after each PATCH; then reconcile the whole guild and report the name delta, any guarded-field delta, and any missing channel. The pinned preimage doubles as the one-pass revert.

Name-based config resolution is the real break risk, so search deployed config, `discord_settings`, and admin surfaces for each old name first; ID-based references (including guild `rules_channel_id` / `public_updates_channel_id` / `system_channel_id` and category ids) survive a rename untouched. Full recipe and pitfall list: `references/guild-channel-naming-standardization.md`.

## Discord guild migration and orphaned ticket reconciliation

Use this workflow when changing Venary's configured Discord guild or when old-guild ticket channels cannot be recovered.

1. Before a guild switch, inventory every guild-scoped Discord snowflake in live configuration, `discord_settings`, ticket-panel rows, source defaults/callers, and related feature tables. Cover recurring publish destinations, ticket panel/category/transcript destinations, TempVoice creator/category IDs, moderation trap/log channels, role IDs, and application destinations when present. Discover the actual schema first; do not assume column names or that configuration-only changes cover database rows.
2. Preserve each literal ID and resolve it with the live Venary bot. Record the resolved guild, channel/role type, and configured-guild match; names are hints, never identity. Classify each reference as valid in the new guild, missing, or still attached to the old guild. Do not silently delete stale values or create replacement Discord objects until the owner has specified the needed setup and authorized those effects.
3. After the switch, re-inventory and read back the persistent values and verify required target channels/roles and bot permissions. A valid new guild ID or active service alone does not prove that ticket creation, transcript delivery, auto-publishing, or other guild features are configured.
4. For legacy tickets, enumerate non-closed database rows using live-discovered schema, then resolve each channel in the configured guild. Select only tickets whose channel is demonstrably unavailable there; leave any resolving ticket untouched. Before closure, inspect pending/ambiguous outbound delivery state and create a restricted backup of exactly the selected rows. If any delivery is pending or unknown, stop and reconcile it first.
5. Close selected tickets through the module's canonical lifecycle helper, not direct SQL, with an explicit migration reason. Unless separately requested, disable user notification and channel deletion. Inspect the current helper signature and options before calling it; do not assume a route's behavior from its name.
6. Read back every selected row's status, close metadata, reconciliation state, transcript path, and aggregate active-ticket count. If the lifecycle commits closure but reports `partial_close` because the channel or transcript destination is unavailable, report that residual plainly: closure is complete, transcript recovery/logging is not. Do not claim archival or transcript recovery, and preserve an effect record plus the rollback preimage.

Keep guild migration setup, ticket closure, transcript recovery, and service activation as distinct outcomes; never let success in one stand in for another.

## Ticket message synchronization and dashboard freshness

For ticket conversation changes, treat gateway capture, historical/recovery reconciliation, persistence integrity, and dashboard freshness as separate acceptance gates. A registered `messageCreate` listener, a manual Sync endpoint, or an `active` service state is not proof of automatic synchronization. Require startup backfill for active tickets, bounded recent reconciliation without a hole-prone last-ID-only cursor, lifecycle-bound idempotent inserts, own-bot/opening-only exclusions, metadata-only message preservation, coalesced dashboard polling, and a live Discord-ID-to-database parity check. Keep a fresh post-deploy third-party message as a separate gate; never create one in a customer ticket without disposable-channel or explicit test-post authority. Use `references/ticket-message-sync.md` for the implementation and verification matrix.

## Ticket panel operations

For a bounded request to add or change a visible option on the live Venary ticket panel, use the class workflow in `references/ticket-panels.md`. The durable rule is: inspect the single live `discord_ticket_panels` row first; back up the complete `buttons` array; preserve existing entries structurally and in order; validate against `normalizeButtonsForStorage` and Discord's 25-button/5-field caps; update only the pinned panel row through peer-auth Postgres; read back exact candidate equality; then republish through the authenticated admin endpoint only under the owner's explicit effect authority. A database write alone does not update the visible Discord message, and an HTTP 200 from publish is not visual/read-back proof. No Venary restart is required for a panel JSON change because ticket interactions read the panel configuration fresh.

Keep acceptance separate from external effect authority. Record the panel id, channel/message metadata, before/after counts, rollback artifact, exact candidate digest, publish response, and post-publish message identity without exposing credentials or ticket contents. If the existing message cannot be edited, the runtime falls back to sending a new panel message and stores its new message id; treat that as a distinct external outcome.

### Category vs existing channels

`category_id` on the panel (or a button override) is used only at create time: `btnCfg.category_id || p.category_id`. Changing the stored category does **not** move existing ticket channels. IF the owner also wants current open tickets under the new category, THEN treat that as a separate Discord parent write: PATCH each open ticket channel's `parent_id`, read back every parent, and do **not** move the panel publish channel unless the owner named it. Closed tickets stay put unless separately authorized.

Do not republish the Discord panel message for a category-only change; visible buttons are unchanged. `buttons` is a TEXT JSON column — do not `jsonb_typeof` it.

### Admin editor and merge-safe PUT

The live Tickets page is `admin-mui/src/pages/discord/DiscordTickets.tsx` on `admin.vonix.network` (`admin-mui/dist`). Stale AGENTS.md paths (`/var/www/VenaryAdminMUI`, `betaadmin`) are not the live root. The page has an Edit dialog for name, panel channel, ticket category, transcript channel, title, description, open message, and enabled. It does not send `buttons`.

`PUT /api/admin/discord/ticket-panels/:id` MUST merge omitted fields against the existing row. Omit or `null` `buttons` keeps the stored array; only an explicit array replaces it. The old full-replace PUT would wipe all buttons if the editor omitted them. A Venary restart is required after that handler change; it is not required for a DB-only category write.

Category-change and existing-channel-move procedure lives in `references/ticket-panels.md`. Session IDs and read-back from the 2026-08-16 move: `references/ticket-panel-category-and-editor.md`.

## Minecraft server-option parity

When the owner asks for every Minecraft server to appear in both ticket buttons and react roles, treat this as a **cross-surface parity change**, not two independent label edits:

1. Read the authoritative `mc_servers` roster first, using stable server IDs and current display names/order. Do not infer the roster from existing Discord options, historical labels, or panel cache.
2. Inspect the single live ticket-panel row and the target role-menu row/options. Back up complete pre-change JSON/rows before mutation.
3. Build one pinned parity candidate mapping each authoritative server ID to a ticket button and a role-menu option. Preserve unrelated entries, order, labels, emojis, and role options exactly unless the request explicitly includes cleanup.
4. Never invent or guess Discord role snowflakes. Existing role IDs must be proven by a live guild-role read; a database row containing an ID is not proof that the role exists or belongs to the configured guild. Creating missing roles is a separate external effect and requires explicit owner authority.
5. Resolve semantic aliases before constructing additions. Exact-label comparison is insufficient: `Wings of Berk`/`Wings Of Berk`, `Otherworld [Dungeons & Dragons]`/`OtherWorld [DND]`, and `FTB StoneBlock 4`/`Stone Block 4` may represent the same authoritative server. Build an explicit server-ID → existing-entry mapping, then append only genuinely absent servers. Never append a second entry and plan to clean it up later.
6. Validate both surfaces independently: ticket buttons against `normalizeButtonsForStorage` and Discord's component caps; role options against the role-menu style/mode and Discord's option/button caps. A candidate is blocked if any server lacks a proven role mapping. Append newly added role options at `max(existing sort_order)+1`; do not reuse a source-roster index or alter existing ordering.
7. If a candidate is rejected or a correction is needed, restore/rebuild from the immutable pre-change rollback artifact in one narrow transaction. Do not apply a successor candidate on top of a previously flawed candidate, or duplicate entries can accumulate.
8. Read back exact candidate equality before publish, then obtain independent read-only verification. Publish ticket and role-menu messages separately; verify each downstream message identity/read-back. Database acceptance never proves Discord visibility.

Session-specific parity evidence and field-mapping notes: `references/minecraft-server-option-parity.md`.

## Ticket webhook identity and live admin delivery

For Venary ticket conversations, treat gateway capture, historical reconciliation, admin delivery identity, webhook credential storage, realtime dashboard freshness, and production deployment as separate contracts. A `messageCreate` listener, an active service, or a successful HTTP response is not proof that an admin reply was delivered with the correct identity.

- Provision or reuse one bot-owned webhook per numbered ticket channel under a database-backed per-ticket `webhook` lease. Store only an AES-256-GCM encrypted token; never expose the token through API, Socket.IO, diagnostics, or raw Discord library errors.
- Use the authenticated admin's sanitized display name and profile avatar for `WebhookClient.send`; resolve a trusted HTTPS avatar URL and fall back to the Vonix logo. The admin path must fail closed when webhook creation/execution is unavailable rather than sending as the default bot.
- Fence the webhook insert/update itself with the current unexpired lease owner. Process-local maps are only an optimization: they do not protect a second process or a restart. After storing the winner, clean up only surplus same-name webhooks owned by this bot; stale-owner cleanup must preserve a stored winner or active successor lease.
- Put the complete outbound lifecycle under a durable `delivery` lease. Convert expired pending reservations to an explicit `unknown` state, block new server-side sends while an unknown admin delivery exists, and never turn an ambiguous network result into an ordinary retryable failure.
- Reconcile unknown rows from both live `messageCreate` and Sync/backfill by owned webhook ID, exact content, author when present, and a bounded timestamp window. Update the original ledger row with the Discord message ID instead of inserting a duplicate.
- Fan out persisted ticket-row transitions only to an authorized `discord.read` Socket.IO room. Let the dashboard invalidate the relevant ticket/list immediately while retaining bounded polling/reconciliation for recovery.

Use `references/ticket-webhook-identity-and-live-reconciliation.md` for the schema, lease, fencing, correlation, test, and verification recipe. Keep exact candidate review separate from migration/service restart authority: a dirty working tree must be enumerated and backed up, and owner approval is required for the exact pinned production delta.

For owner-authorized deployment followed by a complete Discord/Venary feature inventory and exact SOL gap advisory, use `references/ticket-webhook-deployment-and-sol-advisory.md`. It covers isolated static builds, database/static rollback proof, REST-only Discord permission/webhook verification, no-synthetic-message boundaries, and the implemented/partial/missing/runtime-unverified review matrix.

## Runtime — two implementations, one token

**Read `systemctl cat` before answering which bot is live.** Two implementations
exist and both are on disk:

| | Node (legacy, inside venary) | Rust (current target) |
|---|---|---|
| Code | `/var/www/VenaryService/server/modules/discord/` (19 files, ~11k lines) | `crates/bot/` in the webapp repo |
| Service | `venary.service` (also the site's :3199 MCP backend) | `vonix-bot.service` |
| Data | `venary_prod` `discord_*` tables | `vonix_bot` database (same 41 tables) |
| Gate | `VENARY_DISCORD_MODE=enabled` | its own unit |

One Discord token cannot hold two gateway sessions — the newer connect invalidates
the older. Whichever presents the socket last wins, and the loser looks like a bot
that randomly disconnected.

### Cutting over without stopping the site

`venary.service` is not just the bot — it is the :3199 MCP backend and the backend
for five subdomains, so stopping it to free the token takes those down. Instead:

1. Set `VENARY_DISCORD_MODE=disabled` in `/etc/venary.env` and confirm the read
   site in `server/index.js` actually gates the bot before trusting it — a code
   fact, not a promise.
2. `systemctl restart venary.service` so it releases the socket; poll until :3199
   binds again (~20s).
3. Confirm the Node bot is genuinely gone: count `Discord bot online` lines in the
   journal since the restart and require **0**. A bot that merely stopped logging
   is not a bot that stopped connecting.
4. Start the Rust unit, then prove READY from the journal — not from `is-active`.

Reversible with `VENARY_DISCORD_MODE=enabled` plus a venary restart. Never present
`active` on both units as coexistence.

**A probe must never be able to abort a cutover halfway.** A readiness check
written as a pipe into `xargs` exits non-zero when grep finds nothing, and under
`set -e` that killed a cutover *after* disabling the old bot and *before* starting
the new one — a window with no bot at all. Wrap every probe as `$(… || true)` with
a `${VAR:-0}` default.

### Before instrumenting any event, find which service owns the gateway

Adding a handler for a Discord event is the moment this mistake is made: `events.js`
looks like the obvious home for `guildMemberAdd` wiring because it already has the
listener, so the edit lands in Node while the Rust unit is the one holding the socket.
The change is syntactically valid, imports the helper it needs, passes `node --check`,
and does literally nothing — because that process never sees the event.

- **Resolve ownership first, from live state, not from the file you are reading:**
  `systemctl list-units --all | grep -iE 'bot|venary'` plus `grep -c registerListener`.
  A `vonix-bot.service` in `active (running)` means the Rust unit is the handler and
  `events.js` is dead code — anything added there is inert.
- **The event name existing in a tree is not evidence the tree runs it.** Grep the
  Rust side too (`grep -rn 'MemberAdd\|MemberRemove' crates/bot/src/`): if the event is
  already handled there, the task is to extend that handler, not to add a parallel one.
- **Revert a wrong-service edit fully and say so.** Restore from the timestamped backup
  and prove it with `grep -c '<marker>' <file>` returning 0. Leaving the inert edit in
  place doubles the surface area for the next person.

### `active` is not `working`

Measured: a fresh deploy reported `active` while the process had already panicked
and been restarted by systemd. Three checks, all needed:

- `systemctl show <unit> -p NRestarts --value` — non-zero on a young unit is a
  crash loop, not churn.
- `journalctl -u <unit> | grep -c panic` since start.
- `ps -o etime= -p <MainPID>` — uptime shorter than the elapsed time since deploy
  means it restarted.

## Tokio-postgres decodes by EXACT type — a mismatch is a panic, not a coercion

This single class cost four production crashes in one port. Reading an `INT4`
column as `i64`, or an `INTEGER` 0/1 column as `bool`, panics with
`error retrieving column N: error deserializing column N` — and inside a handler
that kills the whole process, so the surface looks intermittently dead rather than
broken.

For `error serializing parameter N`, inspect the actual SQL placeholder and schema:
tokio-postgres reports the bound-parameter index zero-based in this failure class, so
`N` maps to SQL `$N+1`. Do not guess from the Rust variable name or "repair" the
number by changing unrelated bindings; read `information_schema.columns`, align the
Rust value to the column's exact SQL width, and run the real INSERT path's tests.
PostgreSQL does not silently coerce every Rust `ToSql` type to the target integer
width.

The live Venary schema is not what the column names suggest. Verified shapes:

| Column | SQL type | Must read as |
|---|---|---|
| `discord_levels.xp` | bigint | `i64` |
| `discord_levels.level` | integer | `i32`, then widen |
| `discord_starboard_config.enabled` | integer | `i32 != 0` |
| `discord_custom_commands.is_embed` | integer | `i32 != 0` |
| `discord_event_messages.enabled` / `dm_user` | integer | `i32 != 0` |
| `discord_scheduled_messages.is_embed` | integer | `i32 != 0` |
| `discord_cases.case_no` | bigint | `i64` |
| `discord_cases.revoked` | integer | `i32` |
| `discord_level_channel_overrides.multiplier` | **real** | `f32`, then widen to f64 |
| `COUNT(*)` | bigint | `i64` |
| `SUM(int4_col)` | **numeric** | cast `::bigint` in SQL |
| `timestamptz` | binary | select `to_char(…,…)::text` |

Rules that follow:

- **Almost nothing in this schema is `boolean`.** Treat every `*_enabled`,
  `*_allowed`, `is_*`, `dm_user` column as `integer` until `information_schema`
  says otherwise.
- **`real` is `f32`, and the width matters.** `multiplier` read as `f64` panics
  the same way `int4`-as-`i64` does. Cast after decode (`v as f64`), never before.
- **`SUM()` over an integer column returns `numeric`**, which no integer type can
  decode. Cast in the SQL, not in Rust.
- **`timestamptz` has no native decode without a cargo feature.** Select it as
  text. A hand-rolled `FromSql` for it panics on the binary wire format.
- Run `scripts/check-bot-types.py` before every deploy — it compares each declared
  read against the column's real type and fails on a mismatch, turning this class
  from a crash into a gate.

### Column NAMES are just as invented-prone as types

A wrong column name fails at **runtime**, not compile time, and the caller usually
translates it into a misleading domain error. Measured in this port: a panel query
selected `color` (the real column is `button_color`), the driver returned
`column "color" does not exist`, and the handler reported it to the user as
**`panel_not_found`** — sending everyone to look for a missing row that was never
missing. Same session: `discord_tickets` has `opened_at` (not `created_at`) and
`closed_reason` (not `close_reason`); `discord_tempvoice_channels` has
`guild_id` + `owner_user_id` (not `owner_id` / `creator_channel_id`).

- **Never write a column name from the field name you want.** Dump the real shape
  first: `SELECT column_name || ':' || data_type FROM information_schema.columns
  WHERE table_name='<t>' ORDER BY ordinal_position`.
- **Do not let a driver error become a domain error.** `column X does not exist`
  is a schema defect; rendering it as `not_found` / `panel_not_found` / `missing`
  hides the cause and costs a whole debug cycle aimed at the wrong layer. Map
  `Db(err)` to a distinct code from `Ok(None)`.
- The same rule applies to `INSERT`/`UPDATE` column lists: a bogus name there
  fails silently into a generic `db error`, and the surrounding logic then
  "succeeds" while having written nothing — a tracked room that was never tracked.
- Run `scripts/check-bot-schema.py` alongside the type checker; it parses the SQL
  literals in the crate and fails on any column the live schema does not have.

Detail and the dispatch-panic wrapper: `references/rust-port-type-fidelity.md`.

### Isolate handler panics from the gateway

Every crash above was a panic inside a handler taking down the socket. Run dispatch
under `catch_unwind` over the future (`AssertUnwindSafe`) and log the event class,
so one malformed event costs one event and the bot stays up. Log each interaction
*before* handling — otherwise an unhandled click shows only "This interaction
failed" in Discord with no trace on our side to say whether it arrived.

## Ticket panel buttons — intake forms need a MODAL

A panel button can carry an intake form (`buttons[].form[]`). The handler must
answer the click with **response type 9 (MODAL)**, not defer-and-create: a handler
that defers opens a channel immediately and silently skips every question the
panel exists to ask, so tickets arrive with no details and nothing errors.

- Route the modal back with its own `custom_id` (`vtkt:form:<panel>:<button>`);
  answers return as `intake_0..N` and must be mapped back to their labels by index
  so the panel's own labels become the embed field names.
- Defer-and-create only when the button has **no** form.
- Parse the whole `custom_id` grammar in ONE function and test it — a mis-parse
  closes the wrong ticket.
- **Prove the panel query loads before blaming the interaction.** If a click
  produces `panel_not_found`, first run the panel SELECT by hand against the live
  DB: a bad column name in that query is the usual cause, not a missing row.
- **Prove the Discord call works before debugging the payload builder.** When a
  create/PATCH fails, replay the same request as a standalone script against the
  live API (identity, role permissions, category, then the create + delete). A
  create-and-delete probe answering `201`/`OK` isolates the fault to your handler
  instead of the bot's permissions or the guild — one request instead of several
  cycles reading source. Check `ADMINISTRATOR`/`MANAGE_CHANNELS` on the bot's
  managed role in the same probe; `ADMINISTRATOR: true` with
  `MANAGE_CHANNELS: false` is normal and not the bug.

## TempVoice: names, deletion, and the owner's flags

A `VOICE_STATE_UPDATE` payload carries the user **id only** — no username, no nick.
Passing it straight into the name template produces `1078426236147204219's channel`.

- Resolve the display name from the guild member before creating the channel, in
  preference order `nick` → `global_name` → `username`.
- Cache the result per process with a size bound — a voice-event storm otherwise
  costs one rate-limited member fetch per join.
- Keep a last-resort short suffix for when the lookup fails, so a failed fetch
  never produces a channel whose name is a raw snowflake.

### Deleting the room needs state the event does not carry

On leave, the gateway sends `channel_id: null`. The room therefore **cannot be
identified from the leave event at all**, and a handler that only reads
`vs.channel_id` will silently do nothing — rooms accumulate forever with no error.

Create-and-track is a two-system transaction. Discord may create the room before
Postgres accepts the tracking INSERT; if persistence fails, delete the newly created
channel (or retain a durable retry record) and surface the database error. Otherwise
boot reconciliation cannot find the orphan because it only knows tracked rows, and
an apparently healthy cleanup loop will leave stale channels forever. Before changing
this path, query the live `discord_tempvoice_channels` column types and inspect every
`Room` read/write, not only the INSERT.

- Keep a per-user `current_channel` map in the process, updated on **every**
  transition (join creator, move into a room, leave). The room to clean up is the
  one at the user's **previous** channel, captured before the map is updated.
- Decide emptiness from **live voice states** (`GET /guilds/{id}/voice-states`),
  not a local count: the gateway can drop a state during a reconnect and a local
  counter then never reaches zero, so the room is never deleted.
- Debounce the delete (~1.5s) and re-check occupancy at fire time. Without it, a
  member who hops out and back in loses their room to a delete already in flight.
- Keep the keep/delete/drop-row decision a **pure function** with unit tests, and
  have the handler call it rather than restating the rule. A room with occupants
  must never be deleted; a room whose channel already vanished only needs its
tracking row dropped, with no API call.

### Read the owner's flags before acting on either path

Live `discord_settings.tempvoice` is **camelCase** and carries switches a port
silently ignores at its peril:

```json
{"enabled": false, "autoRemove": true, "interfaceChannel": null,
 "creator_channel_ids": ["…"], "name_template": "{user}'s channel"}
```

- `enabled: false` means the module must do nothing at all. Ignoring it runs
  tempvoice while the owner has it switched off.
- `autoRemove: false` means empty rooms are **kept**. Ignoring it deletes channels
  the owner asked to preserve — the worst kind of bug, because it destroys state
  deliberately chosen.
- Accept both `autoRemove`/`auto_remove` and `interfaceChannel`/`interface_channel_id`,
  and parse the live shape in a test. Do not flip `enabled` as a "fix" for a code
  defect: it is an owner config decision, so report it and ask.

### Settings JSON keys are as assume-prone as column names

A settings blob is read by KEY, so a key that does not exist yields the struct
default **with no error** — the module runs on invented values while the owner's
configured ones sit unread. Measured on `xp_settings`: the live row stores a
RANGE and SECONDS

```json
{"enabled": true, "voice_enabled": true, "xp_min": 15, "xp_max": 25,
 "message_cooldown_seconds": 60, "voice_xp_per_min": 5,
 "announce_level_up": true, "announce_channel": "…",
 "announce_template": "🎉 {user} reached level **{level}**!"}
```

and the port read `xp_per_message` / `cooldown_ms`, which do not exist — so it
silently awarded a fixed default instead of rolling inside the owner's range, and
used a cooldown the owner never set. Levelling pace is player-visible, so this is a
behaviour regression with no failure signal at all.

- **Dump the live value before writing the parser**: `SELECT value FROM
discord_settings WHERE key='<feature>'` and parse *that exact string* in a test.
- **Default to the live values, not plausible ones.** A default that differs from
  production makes an unread key indistinguishable from a configured one.
- **A range means roll, not pick.** `xp_min`/`xp_max` is a random award per message;
  collapsing it to a constant changes the pace even though the average may match.
- This is the settings-path twin of the invented-column rule below: same silent
  class, different store.

## JSON null will not deserialize into a bare `Vec`, and the whole array dies

Serde rejects `null` for `Vec<T>`, and the rejection is **all-or-nothing**: one
null field poisons the entire enclosing array, which then falls back to the
default empty vec. Measured on this bot's ticket panel — `staff_role_ids: null`
and `form: null` are the normal stored shape for buttons without those values, so
`buttons` deserialized to `[]`, the panel looked correctly configured in the
database, and every click returned **`button_out_of_range`**.

- Any `Vec<T>` read from a live JSON column needs
  `#[serde(default, deserialize_with = "null_as_empty_vec")]`, where the helper
  does `Option::deserialize(d)? .unwrap_or_default()`.
- **Prove it against the real row, not a fixture you wrote.** Pull the actual
  column (`SELECT buttons FROM …`) and parse that exact string in a test or a
  one-shot `examples/` binary. A hand-written fixture omits the nulls that cause
  the failure.
- The error names the *last* consumer, not the cause: a downstream range/bounds
  error on a parsed collection almost always means the collection failed to parse
  and silently became empty. Check the count before debugging indices.

## A ported module that nothing calls is not ported

Compiling, unit-tested module code is not a delivered feature. This port shipped
`tempvoice`, `honeypot`, and voice XP as files that built and passed their own
tests while **nothing in dispatch invoked them** — so the owner's honeypot channel
was configured and inert, rooms were created but never deleted, and voice minutes
awarded nothing. Every one of those read as "the bot does not do X" rather than as
a missing wire.

- **Grep the dispatch path for each module's entry point** before calling a
  feature ported: if `handle_message` / `handle_voice` / the interaction router
  never names it, the code is dead regardless of its test count.
- **A feature gated on a settings row also needs the row READ.** The settings can
exist in production (`honeypot.channel_ids`, `xp_settings.voice_enabled`) with no
consumer, and the owner sees a configured-but-silent feature.
- **Accrual features need a ticker, not an event.** Voice XP cannot be earned on
  `VOICE_STATE_UPDATE` alone — a member sitting in a channel emits no events, so
  credit whole elapsed minutes on a ~60s ticker, advancing a stored join time by
  the credited amount so partial minutes are neither lost nor double-counted.
- Before reporting a port complete, enumerate the incumbent's admin routes
  (`grep -oE '/discord[a-z/-]*'` over its bundle) and name which ones the new
  surface covers. Silence about the uncovered ones is how a console ships with a
  quarter of the old feature set.
- **An existing handler with no route is the same defect at the HTTP layer.** The
  messenger store implemented `open_thread`, an axum handler for it existed, and
  nothing registered a path — so the feature could list and reply to conversations
  but never start one. Audit the router against the handler list, not the reverse:
  enumerate `async fn` names in the crate and confirm each appears inside a
  `.route(...)` before calling the surface complete.
- **Register one path once, with both methods on it.** Three separate
  `.route("/api/messenger/threads", …)` calls had accumulated from repeated
  patches; duplicates are rejected or shadowed, and the symptom looks like one
  method randomly missing. Grep the path literal and require exactly one match.

## An event arriving is not a transition happening

`GUILD_MEMBER_UPDATE` fires for a nickname change, a role change, a presence
change — dozens of reasons unrelated to boosting. A handler that announces "somebody
boosted" because the event arrived posts a fake boost with a random member's name
every few minutes, and the owner reads it as the bot hallucinating. Measured:
continuous false boost posts until the handler was gated.

- **Derive the transition; do not read the presence.** Keep the last-seen value per
  subject (`user_id -> Option<premium_since>`) and act only on `None -> Some`. A
  first sighting of a member who already has the flag is not a transition either.
- **If the discriminator is not in your struct, the feature cannot work.** `Member`
  parsed `user`, `nick`, `joined_at`, `roles` — never `premium_since` — so no
  handler logic could have been correct. Read the field the event exists to report
  before writing the branch.
- **The same shape occurs without an event: unthrottled repeat-posting.** The
  starboard handler reposted on every qualifying reaction with no threshold check
  and no record of what it had already posted, so three stars produced three posts.
  Count the live aggregate, compare it to the configured threshold, and key an
  entries table by source message id so the second reaction EDITS the existing post
  instead of creating another.

## Revisioned tables return their whole history, not the current state

`discord_application_questions` is versioned: every publish writes a new
`revision_id` and prior rows are kept. An unfiltered `SELECT` returned **109
questions for a 9-question form** — thirteen revisions flattened together, every
historical wording of the same question appearing as a duplicate, newest mixed with
oldest because only `sort_order` was ordered on.

- **Join to the owner's active pointer:**
  `WHERE q.revision_id IS NULL OR q.revision_id = a.active_revision_id`. `NULL` is
  legitimate on legacy rows; exclude only superseded revisions.
- **A write must attach to the active revision too.** An insert that omits
  `revision_id` lands outside the served set — the editor saves a question, the count
  rises, and the form members see never changes.
- **Tell the operator which revision they are editing.** The revision id in the panel
  header is what distinguishes "my edit did nothing" from "I edited a superseded
  draft".
- **Any table with a `revision_id` column is this shape.** Check
  `information_schema` for `%revision%` before writing a list query against a config
  table that has one.

## A no-effect action still has a success state, and identifiers are namespaced

Routing console moderation through the bot's own `apply_action` is right — a console
ban and an automod ban then produce identical cases, Discord effects and DM
notifications. Four defects surfaced while proving it against the live guild:

- **Never report `ok: true` for an action you did not apply.** `apply_action` already
  returned an `EffectStatus`; the handler discarded it and answered success
  unconditionally, so a Discord refusal read as a completed ban. Return the status,
  and use a non-200 for "case recorded, effect did not apply" so the caller can tell
  the two apart.
- **`Warn` and `Note` succeed by writing the case row.** Their status is
  `NotRequested` by design; treating any non-`Applied` result as failure returned a
  conflict for every successful warning. Decide success per action, not globally.
- **A guard comparing identifiers from two namespaces is inert.** The self-action
  check compared a Discord snowflake to a website account hash — different
  namespaces, never equal, so it never fired. Validate the target's FORMAT
  (snowflake = all digits, length >= 15) and compare against an id from the same
  namespace.
- **Resolve config the way the service does.** The action read
  `settings."guild_id"`, which is unset in production; the bot gets its guild from
  `DISCORD_GUILD_ID` with a compiled default. Every console action therefore
  reported "no guild configured". Share one resolver between the binary and the web
  process instead of re-deriving it.
- Prove hierarchy guards against the live guild before trusting them: the
  owner-immune path must refuse a ban of the guild owner with an explicit reason,
  not a generic permission error.

## Match on SQLSTATE, and never invent a status vocabulary

- **Duplicate detection must compare `SqlState::UNIQUE_VIOLATION` (23505), not the
  error string.** The driver reports a bare "db error" with the code attached, so
  substring matching missed every duplicate and returned 500 for what should be 409.
- **A status column has a live vocabulary — read it before writing one.** An invented
  `accepted`/`rejected` pair sat beside the bot's real
  `approved`/`denied`/`waitlisted`/`withdrawn` with its own transition map. Writing an
  out-of-vocabulary value leaves a row no query or view understands, and nothing
  errors at write time. `SELECT DISTINCT status FROM <t>` first, and mirror the
  incumbent's allowed transitions so the console cannot move a decided row back to
  open.

## A component with JS but no CSS renders as bare inline text

Eight classes existed in `admin.js` and in **no stylesheet** — `mini-avatar`,
`td-user`, `role-chip`, `role-select`, `td-mono`, `td-actions`, `audit-row`,
`review-empty`. An avatar `<span>` therefore rendered as a letter with no box, flush
against the username, so the members list read `OOGPargon` and `Mmrxd` — which looks
like duplicated data, not a missing style. The entire audit feed had no layout.

- **Audit class coverage; do not eyeball the page.** Extract every class the JS
  creates (`el("div","x")`, `className =`, `classList.add`) and diff it against the
  selectors defined across all CSS files. A non-empty diff is the bug list.
- **Two adjacent strings that should be separated by a box is the fingerprint.** A
  missing style is invisible in code review and obvious in a rendered check.
- **`0.7rem` at a 14px root is 9.8px.** Fractional-rem tokens computed to 9.8–10.5px
  for labels, hints and badges — unreadable at a glance. Pin small text to real pixel
  sizes (11.5–13px) and verify with
  `[...document.querySelectorAll(sel)].map(e=>parseFloat(getComputedStyle(e).fontSize)).filter(n=>n<11)`.

Console editor and chart-building patterns (master-detail layout, read-modify-write
for JSON columns, time-series shaping, range-selector and data-provenance rules):
`references/admin-console-surface.md`.

Theming and third-party component adoption (theme completeness checking, Tailwind
compilation, self-hosted font subsets, CSP capability measurement, mounting a
self-initialising component): `references/console-theming-and-csp-assets.md`, with
`scripts/csp_capability_probe.py` to measure the policy empirically.

**Assert the output changed, not that the control responded.** A range button can gain
`is-active`, fire its handler, and still leave the chart showing the same series — a
chart loader called once at boot never refetches. Same for any toolbar control: click it
and assert the *rendered data or labels* differ. Two rounds of "I fixed the chart" were
spent on a selector that only checked button state while the chart never reloaded.

## Themes are complete design systems, and CSP is never the reason to weaken policy

This owner adds dashboard themes repeatedly and supplies standalone HTML components
to adopt. Two standing requirements:

**"We shouldn't be blocking anything, just making it optimal."** When a supplied
component trips the production CSP (`default-src 'self'`), the fix is to remove the
reason the policy matters — self-host the font, compile the CSS once, move inline
blocks to external files — never to relax the policy. Done properly the result is
faster than the original: a Tailwind CDN runtime JIT was replaced by 23KB of the
utilities actually used. Every substitution is a delivery detail; say explicitly
when component logic was untouched.

**"The actual template" means the template.** Styling your own class names with a
kit's colours is not installing the kit — the layout, spacing and component rules
never apply. Adopt the kit's own class names and structure, then map the console's
existing ids onto it. Likewise a "theme" that overrides half the base stylesheet is
a skin; measure the overlap before claiming otherwise.

- **A theme must style every component, enforced mechanically.** Generate the
  inventory from the markup and JS, diff against the sheet, and fail on a gap. A
  hand-written list missed 123 classes.
- **`[hidden] { display: none !important }` belongs in every theme.** Without it a
  component's own `display: grid` outranks the attribute, so every modal renders open
  on load and Close does nothing.
- **Apply the theme from a synchronous `<head>` script**, resolving `?theme=` →
  `localStorage` → a server-stamped `data-theme`; a deferred sheet flashes the wrong
  theme on every page load.
- **Measure what the CSP permits instead of assuming.** Inline `<style>`, `style=""`
  attributes and style attributes set via `innerHTML` are blocked under
  `style-src 'self'` — but `el.style.x = y` and `setAttribute('style', …)` **work**,
  because the CSSOM is not governed by that directive. Verify with a probe page behind
  the real header before concluding a component needs rewriting.
- **Adding a route is a startup risk.** An invalid axum path (two parameters in one
  segment) panics at router construction and the whole service returns 502, not a 404.
  After any route change require `is-active` plus a journal scan for `panic`.

Mechanics — theme completeness checker, Tailwind compilation, Google-font subset
fetching, and the CSP capability probe: `references/console-theming-and-csp-assets.md`.

## Never discard a write result — `let _ =` is how a feature silently does nothing

This port produced three bugs with the identical shape: a write was attempted, failed,
and the error was dropped, so the surrounding logic "succeeded" while having persisted
nothing. The owner then reports a Discord-vs-dashboard disagreement that looks like a
rendering problem.

- **Staff reply appeared in Discord, vanished from the console.** The insert bound
  `ticket_id = 0` against a FK to `discord_tickets.id`, wrapped in `let _ =`. Resolve
  the real id from the row you already fetched, and log the failure.
- **TempVoice rooms were never tracked**, because the tracking insert used invented
  column names inside `let _ =`. Untracked rooms are also why deletion never fired:
  the cleaner had nothing to find.
- **The transcript never recorded inbound messages** because there was no write at
  all (see below).

Rules:

- **A best-effort write still logs at error level.** Reserve silent tolerance for
  genuinely cosmetic side effects (a typing indicator, a log embed). Anything a user
  or operator will later look for must surface its failure.
- **Audit every `let _ =` and `.ok()` on a write** before calling a feature done;
  `grep -n 'let _ = ' crates/bot/src/**` is a two-second check that this class needs.
- **`unwrap_or_default()` on a query is `let _ =` wearing a different hat.** It turns
  a failed query into an empty result, which is indistinguishable from "there is no
  data" — exactly how one broken presence query reported zero players while the
  table was full. Match the `Result` and log the error; reserve the default for a
  genuinely optional lookup.
- **Prefer FK-derived ids over constants.** A literal `0`, `''`, or `-1` in an
  INSERT for a referenced column is almost always a decode of "I did not resolve
  this", and the FK will reject it at runtime with a message that does not name
  your bug.

## Transcripts need both directions, or the console lies

A ticket console that only shows what the *old* system captured looks alive while
being stale: the member sees their message in Discord, staff see nothing, and the
thread silently stops at the cutover.

- **Write inbound Discord messages into the same message table the console reads.**
  Resolve the ticket by `channel_id` — not by the channel NAME, which breaks on
  rename and misfiles staff-created channels.
- **Label the direction** (`source: 'discord'` vs `'staff'`) so the console can
  distinguish the member from staff without guessing from the author string.
- **Idempotent on the Discord message id** (`ON CONFLICT (discord_message_id) DO
  NOTHING`) so a reconnect replay or a backfill cannot duplicate a conversation.
- Record the attachment COUNT rather than URLs — the files stay on Discord, and the
  console only needs to say that some existed.
- This is a separate acceptance gate from reply delivery: verify both by posting a
  reply (console→Discord) and by having a real member message arrive
  (Discord→console). Self-posting as the bot will be filtered as a bot message and
  proves neither.

## A dashboard that never boots shows the loading placeholder forever

A single-page console with a module-scope `boot()` call is fragile in a way that
looks like a backend outage: the template renders its `Loading…` / `Checking
services…` placeholder, boot throws, nothing replaces it, and there is no visible
error. The API can be perfectly healthy the whole time.

- **Call `boot()` as the LAST statement in the file.** Function declarations hoist;
  module-scope `const`/`let` do not. Every module appended *below* the boot call is
  still in the temporal dead zone when it runs — so appending a feature section
  under an existing `boot()` silently disables the entire page.
- **A test of the pieces is not a test of the page.** Calling each loader by hand in
  the console (`await loadStats()` → ok, `await loadServers()` → ok) proves nothing
  about boot order. Verify the rendered page: the hero text changed away from the
  placeholder, the KPI values are numbers, and a chart/series element exists.
- Prefer an explicit readiness signal over trusting the absence of console errors —
  `window.dispatchEvent(new CustomEvent('app:booted'))` plus a check for it catches
  a boot that died silently.

## Never run an already-formatted string through a number formatter

`NaN` on a stat card is almost always a formatting-layer type error, not a data
error. A shared `kpi(label, value)` helper that ran every value through
`Number(v).toLocaleString()` turned the already-formatted strings `"$25.00"` and
`"4/4"` into `NaN`, while the underlying totals were correct.

```js
const text = typeof value === "number" ? fmtNum(value) : String(value ?? "—");
```

- **A shared formatter must accept both raw and pre-formatted values**, or every
  caller with a currency/ratio string loses them.
- When one card shows `NaN` and its siblings are fine, suspect the value's TYPE
  before the query. Check the API response first: if the number is right in JSON,
  the bug is in the renderer.

## Admin console: settings belong in the UI, and navigation belongs in groups

This owner's standing requirement, stated twice: **every operational setting must be
controllable and settable from the admin dashboard, organised.** A settings JSON blob
that exists only in Postgres and requires a shell on the box is, to him, an
unfinished feature — not a deployment detail.

- **Ship a settings surface with the feature, not after it.** Read the live
  `discord_settings` keys first, then expose them schema-driven: booleans as toggles,
  numbers as number inputs, id lists as comma-separated fields, scalars plainly.
  Never make an operator hand-type JSON into a text box — that is a shell with extra
  steps and it invites malformed writes.
- **Allowlist the writable keys server-side** and reject anything else. The same
  table holds channel/role ids the bot depends on; letting the console rewrite those
  bricks a module. Audit every write.
- **Organise the rail into named groups** — Overview / Community / Support /
  Moderation / Server / Assistant — not a flat list of accumulating tabs. Group by
  what the operator is trying to do.
- **Survey the incumbent surface before declaring parity.**
  `grep -oE '/discord[a-z/-]*' <old bundle>/*.js | sort -u` enumerated 32 routes on
  the dashboard this replaced; the new console covered about five. Name the
  uncovered routes explicitly in the report rather than implying parity — silence
  reads as complete.
- **A `rail-label` group header is invisible on mobile.** The mobile rail becomes a
  horizontal scrolling strip; keep labels out of that layout and let the tab icons
  carry the grouping.

## Mobile is a separate layout, not a narrowed one

This owner works from a phone. A desktop-first console with a sticky sidebar and wide
tables does not merely look cramped on a 390px viewport — **sideways-scrolling tables
hide columns entirely**, which reads to him as data that is missing rather than data
that is off-screen.

- Convert tables to **stacked cards** below ~860px, and label each cell from a
  `data-label` attribute so a stacked row still says which column the value came
  from. Without the label the layout is unreadable even though it fits.
- Turn the sidebar into a horizontal scrolling tab strip, pinned to the top.
- Make modals **full-viewport** with a sticky action bar and `env(safe-area-inset-bottom)`.
- Set form inputs to `font-size: 16px` on small screens — anything smaller makes iOS
  zoom the whole page on focus, which feels like the layout breaking.
- Give touch targets ≥38–40px and drop hover-only affordances under
  `@media (hover: none) and (pointer: coarse)`.
- **Verify with a measurement, not a glance:** assert
  `document.documentElement.scrollWidth === clientWidth` at 390px, and assert the
  computed `display` of a table row changed to `grid`. "It fits" is a guess;
  `390 === 390` is evidence.

## Read back from the destination, not from your own return value

A `200 {"ok": true}` from your handler proves your handler returned `ok`. It does not
prove the message reached Discord, and it does not prove the row was persisted —
those are two different systems and both can fail while your response says fine.

- **For an outbound effect, `GET` the created object back by id** from the destination
  API and compare its content. Then delete the probe.
- **For a persisted effect, re-`SELECT` the row** and check the count moved by exactly
  one. "7 → 8 rows" is evidence; a 200 is not.
- **Probe the path the way the service sees it.** When a real user reports a 502 but
the journal shows nothing, run `scripts/probe-discord-path.py <channel_id>` — it does
identity → channel fetch → POST → DELETE with the same credential and permissions,
so all-OK isolates the fault to your handler and a failing step names the cause.
Never conclude "it must be Discord" without this.
- **Clean up every probe artifact** — both the Discord message and any database row
  it created. A test message left in a member's ticket is a real defect.

### The owner checks your numbers, so reconcile them before you report

This owner reads the console himself and replies with a screenshot and one line
(`still see 0s?`, `this graph still looks bad`, `??`). Every such round costs a full
cycle, so make the claim survive his check the first time:

- **Reconcile the displayed figure against the datastore**, not against your query's
  return value. If the panel shows 771 and `SELECT COUNT(*)` says 771, it is evidence;
  if you never ran the SELECT, you are guessing.
- **A number that looks wrong may be a correct number shown misleadingly.** 712 real
  samples presented with clock-time labels on a 30-day span read as fabricated. Check
  the presentation axis before assuming the data is broken — and state which one you
  found.
- **"Deployed" and "fixed" are different claims.** A deploy stamp proves a binary
  moved. It does not prove the owner's symptom is gone; state the symptom, the check
  that now passes, and the evidence for it, or report the deploy only.
- **When a fix is rejected, find the mechanism before patching again.** Two rounds on
  the same surface means the first diagnosis was wrong, not that the fix was
  incomplete — the second attempt should start from a measurement, not another edit.

## Ticket create fails at persist with a parameter-serialization error

`error serializing parameter N` on the ticket INSERT is a **type mismatch on a
bound parameter**, not a payload problem: `discord_tickets.button_idx` is `INT4`
and binding an `i64` refuses. The channel was already created by then, so the
failure path deletes it — the symptom the owner reports is a ticket that
"started then disappeared" with no row to show for it.

- Bind every integer parameter at its column's real width (`as i32` for
  `integer`, `i64` for `bigint`), the same rule as reads.
- Keep the channel-after-row ordering described above, and surface the insert
  error verbatim; a create that fails after the channel exists must be
  distinguishable from one that never started.

## A private-conversation console view is a privileged read

Reading a ticket thread from the dashboard opens a member's private conversation,
so it carries the same gate as report review: require
`content.review_reports`, write an audit entry naming the actor and ticket, and
keep it separate from the reply path.

- **Reply through the bot's own credential**, read from the same env file the
  service uses (`/etc/vonix-bot.env`) — the webapp must not hold a second Discord
  token. Refuse to reply on a closed ticket rather than posting into a channel
  that may already have been deleted.
- **Record the send outcome, not just the attempt**: store the message row with
  `sent`/`failed` plus the error string, so a Discord rejection is visible in the
  console instead of vanishing into a 502.
- **The intake-answer shape is `[{label, value}]`, not `[[label, value]]`.**
  Destructuring an object as a pair yields `undefined` and throws inside the
  renderer, which surfaces to the user as a generic "couldn't reach the service"
  on every ticket while the API is fine. Accept both shapes, and prove the
  renderer against a real row's `intake_answers`, not a fixture.
- Guard `null` on legacy rows for every field the UI formats (`opened_at`,
  `created_at`, message author): calling `.slice()` on null aborts the whole
  thread render.

## The bot's own database

`vonix_bot` holds the 41 `discord_*` tables plus presence and rank/donation tables.
Four facts:

- **Schema is embedded in the binary** (`include_str!`) and re-applied on every
  boot, so it must be idempotent — see `postgres-db-operations` for the
  constraint/index guards that requires. A non-idempotent schema means the second
  restart after deploy refuses to start.
- **Tables must be owned by the app role.** Tables created by `postgres` return
  `permission denied` to the app, and every query then returns EMPTY rather than
  erroring — which reads as "no data" instead of "no access".
- **Migrate by a discovered table list, never by a prefix you assume.** A sweep
  that copied only `discord_*` left `donation_ranks`, `donations`, `user_ranks` and
  three more behind, so the Supporters panel had no ladder and zero totals — an
  empty panel rather than an error. Enumerate every table the feature code reads
  (`information_schema`), not every table that looks related by name.
- **Row-count parity is not data parity.** The leveling copy matched 771 rows on
  both sides while being 389 XP short, because the incumbent kept writing until
  cutover and only the VALUE moved — the row already existed. After the incumbent
  is stopped, re-sync by upsert (`ON CONFLICT … DO UPDATE`) rather than INSERT, and
  verify on an aggregate (`COUNT(*), SUM(xp), MAX(level)`) instead of a count.

```sql
-- the check that catches a gap a row-count cannot see
SELECT COUNT(*), COALESCE(SUM(xp),0), COALESCE(MAX(level),0) FROM discord_levels;
```

## The bot's own database: cross-database FKs cannot survive the split

Several tables referenced `public.users(id)` in `venary_prod`. In `vonix_bot` that
table does not exist, so a dumped `ADD CONSTRAINT` fails the whole schema batch on
the very first apply. Keep the column and its index, drop the FK, and record why:
integrity becomes the caller's job (only write a `user_id` you just
authenticated). Applies to `discord_oauth_links`, `user_ranks`, `donations` and
`rank_conversions`.

## Related

- Ticket-panel one-off/reusable procedure: `references/ticket-panels.md`
- Console theming / CSP-safe component import: `references/console-theming-and-csp-assets.md`
- Category change + existing-channel move + Tickets editor: `references/ticket-panel-category-and-editor.md`
- Stack / nginx / secrets: `vonix-network`
- SaaS panel port of features: `discord-panel-dev` (+ product-boundary)
- Admin API for HTTP surfaces: `venary-admin-api`
- Nyx / public support: `nyx-management` / `veltbot-knowledge-ops`

# Admin console surfaces over the bot's Postgres

Depth for building or auditing a web console that reads and writes the bot's
`discord_*` tables. SKILL.md carries the always-on rules; this file carries the
layout, the JSON-column write pattern, and the chart-shaping recipe.

## Master-detail beats a stack of cards

An editor built as one column of full-width cards turns six fields plus five
categories into a scroll nobody can scan, and switching between records costs a
page navigation. Use a two-pane split:

```
.split { display: grid; grid-template-columns: 260px minmax(0,1fr); gap: 20px; }
.split-rail { position: sticky; top: 16px; max-height: calc(100vh - 120px); overflow-y: auto; }
@media (max-width: 980px) { .split { grid-template-columns: 1fr; } .split-rail { position: static; } }
```

- The rail lists records (`rail-item` with a name + a meta line: counts, disabled
  state). The main pane is ONE focused editor for the selected record.
- Keep the selected id in a module-level variable and re-apply `is-active` after a
  reload, falling back to the first record only when the current one vanished.
- Empty states are separate elements (`detail-empty`) shown when nothing is
  selected — never an empty editor with blank inputs, which reads as a record with
  no values.
- Grid collapse order: `grid-template-columns: repeat(2, minmax(0,1fr))` for the
  field grid, `1fr` below the breakpoint, with `form-row-wide` spanning
  `1 / -1` for textareas and long ids.

## Read-modify-write for JSON columns

`discord_ticket_panels.buttons` and the application `form` blobs are TEXT holding
JSON. The editor shows a subset of the keys; a full-replace update blanks every key
it did not send, and the column is nullable so nothing errors.

- Send only the changed field and let SQL do the merge:
  `SET name = COALESCE($2, name), buttons = COALESCE($11, buttons), …`.
- Treat an absent JSON field as "leave alone" and a present, wrong-typed one as a
  400 — `Some(v) if v.is_array() => Some(v.to_string()), Some(_) => return 400`.
  Writing a non-array into a column the bot parses as an array bricks the feature.
- Surface a stored value that will not parse as a distinct flag
  (`buttons_malformed`) rather than rendering an empty list. "Malformed" and
  "empty" look identical to an operator and have completely different fixes.
- Same rule for `discord_settings`: allowlist the writable keys server-side, reject
  anything else, and preserve keys the editor does not understand.

## Blocking deletes that would orphan live state

Before deleting a config record, count the live objects referencing it and refuse
with the count:

```sql
SELECT COUNT(*) FROM discord_tickets WHERE panel_id = $1 AND status <> 'closed';
SELECT COUNT(*) FROM discord_application_answers WHERE question_id = $1;
```

Deleting a panel with open tickets orphans their routing; deleting an answered
question erases submitted evidence. Return the count so the operator knows what to
clear first, not a bare refusal.

For parent/child config (role menu -> options), delete children first in the same
handler — an FK will otherwise block the parent or orphan the children depending on
its ON DELETE, and neither is the intent.

## Time-series charts: gap-fill, and count the right thing

A per-server player chart built on sparse buckets is wrong in two independent ways,
and both look like "bad data".

**Count concurrency, not distinct visitors.** `COUNT(DISTINCT username)` inside a
30-minute bucket counts a player once whether they played two minutes or the whole
half hour, so a busy evening and a brief login look identical. Take the peak of the
per-minute counts:

```sql
SELECT server_id, b, MAX(cnt)
FROM (
  SELECT server_id,
         EXTRACT(EPOCH FROM date_bin(make_interval(mins => $3),
                                     minute_ts::timestamptz,
                                     '1970-01-01'::timestamptz))::bigint AS b,
         COUNT(DISTINCT username) AS cnt
  FROM mc_player_minutes
  WHERE minute_ts >= $1 AND minute_ts <= $2
  GROUP BY server_id, minute_ts
) per_minute
GROUP BY server_id, b ORDER BY server_id, b;
```

**Compute the bucket once, inside the subquery.** Re-deriving `b` from `minute_ts` in
the outer SELECT references a column that is out of scope after the inner
`GROUP BY server_id, minute_ts`, and the whole query fails.

**Gap-fill every bucket in the range.** Servers log different amounts, so returning
only buckets that have rows gives each line a different x-axis and the chart draws
diagonals across hours of downtime. Collect the union of timestamps, then emit one
point per bucket per server with `0` where absent:

```rust
let mut t = start;
while t <= end {
    pts.push((t, lookup.get(&t).copied().unwrap_or(0)));
    t += bucket_secs;
}
```

Validation: every series must report the SAME point count and no duplicate
`t` values. `pts=41` on all four servers with a plausible zero count is the
evidence; a per-series point count that differs is the bug.

## A range selector is four separate wires, and a dead one is invisible

A chart the owner calls "bad" is usually not a data defect — it is the control surface
misrepresenting live data. Four failures, all of which read as "this is fake":

**The range control must refetch the chart, not just the KPIs.** A chart loader called
once at boot paints correctly and then never responds to anything: every range shows the
same series. Prefer one loader per data source, invoked from the range handler. Verify by
clicking each range and asserting the *caption and axis labels change* — not that the
button gained `is-active`.

```js
const d = await res.json();
renderInsights(d);
loadPlayersChart();   // its own endpoint and bucket resolution — must refetch
```

**Label the x-axis from the SPAN, never from the clock.** A 30-day series labelled
`04:00` reads as one day, which is exactly why real data looks invented. Branch on the
span: `HH:MM` under ~1 day, weekday names under ~8 days, `Mon D` beyond that.

**Say what the numbers are.** `"4 servers · 240 min buckets"` tells an operator nothing
about provenance. Report the span, the bucket size, the total sample count, and each
series' peak in the legend — those are the four facts that distinguish measured data from
a mock. `"4 servers · 24h · 30 min buckets · 96 samples"` plus `peak 10` is evidence.

**Fill under each line when series overlap.** Four coincident lines are unreadable;
a faint area path (opacity ~0.07) beneath each makes overlap legible without hiding
the stroke.

**A range longer than the data's retention is not a bug — say so.** A 90-day selector
over a table whose retention began at migration shows 30 days. State the retention
limit in the report so the owner reads it as data age rather than a broken query.

## Schema audit before writing any query

Both directions bite, and both fail at runtime:

```sql
SELECT table_name || ':' || string_agg(column_name || ' ' || data_type
         || CASE WHEN is_nullable='YES' THEN '?' ELSE '' END, ', '
         ORDER BY ordinal_position)
FROM information_schema.columns
WHERE table_schema='public' AND table_name IN ('t1','t2')
GROUP BY table_name;
```

Read the output for three things at once: the real column NAMES, which are
`integer` 0/1 rather than `boolean`, and whether a `revision_id` or similar
versioning column exists. `scripts/check-bot-schema.py` and
`scripts/check-bot-types.py` automate the column and type halves of this.

## UI verification loop that actually catches defects

A screenshot is not a test. Drive the page over CDP with the cache disabled and
assert on the computed DOM:

- Navigate with a cache-buster (`/control?cb=<n>`) and `Network.setCacheDisabled`,
  or a stale `/admin.js` runs old code against new markup and you debug a ghost.
- Per tab: click it, then assert the active pane is non-empty, contains no
  `Couldn't load` / `Is not defined` / `NaN`, and count its rendered records.
- Assert every loader name the page needs is a function:
  `names.filter(n => typeof window[n] !== 'function')` — a missing loader is a
  silently dead tab.
- Assert no duplicate `id=` attributes across the whole document; a colliding id
  makes `getElementById` return the wrong node and a renderer writes into the wrong
  container.
- Mobile: `document.body.scrollWidth === window.innerWidth` at 400px, plus the
  computed `grid-template-columns` collapsed to one column.

## Route coverage that matches the incumbent

To answer "does the new console cover the old one", enumerate both sides rather than
recalling:

```bash
# old surface (bundled JS)
grep -rhoE "router\.(get|post|put|patch|delete)\(['\"][^'\"]*" <old>/modules/*/*.js | sort -u
# new surface
grep -oE '"/api/admin/[^"]*"' crates/api/src/main.rs | sort -u
```

Group by first path segment and report read/write counts per area. Naming the
uncovered areas explicitly is the deliverable; "parity" without that list is a
claim the owner will falsify with one click.

# Theming the console, and importing third-party UI under a strict CSP

Depth for two adjacent jobs on the Vonix console: giving it a new design system,
and bringing in an owner-supplied HTML component without weakening the security
policy. SKILL.md carries the always-on rules; this file carries the mechanics.

## A theme is a complete design system, not an override layer

The failure is easy to ship and hard to see. Layering `themes/spark.css` on top of
the existing `admin.css` measured **170 selectors overridden and 208 base selectors
untouched** — so the first theme's typography, spacing and colour decisions leaked
through and the result read as half-applied. It was half-applied.

Detect it before shipping:

```python
def selectors(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out = set()
    for m in re.finditer(r'([^{}]+)\{', css):
        out.update(s.strip() for s in m.group(1).split(','))
    return out

base, theme = selectors(base_css), selectors(theme_css)
print(len(base & theme), "overridden", len(base - theme), "untouched")
```

A non-trivial `untouched` count means the theme is a skin. Either style those
selectors deliberately or accept them as the base's decisions — but say which.

### Enforce completeness with a generated inventory

Hand-writing "every component" from memory fails: the first pass missed 123
classes, each of which rendered as an unstyled fallback. Generate the list from the
markup and the JS, then diff against the stylesheet:

```python
# collect from class="…", el("div","x"), className =, classList.add/toggle
# then: missing = need - styled(css)
```

Ignore-list these, they carry no visual rule of their own: state hooks
(`is-active`, `is-spinning`, `is-up`), the body marker, `bi-*` icon glyph classes
(generated from the icon font file, never a theme's job), and template fragments
picked up from JS interpolation (`is-`, `is-${…}`). Filter the fragments by
rejecting names containing `$`, `` ` ``, `{`, quote or paren characters, ending in
`-`, or shorter than 3 chars.

Both themes then pass at the same count (`246/246`). A theme that passes but is a
stub is still a stub — also assert the file is more than a token block and
contains the sidebar selector.

### `[hidden]` must be in every theme

Omitting `[hidden] { display: none !important; }` does not merely lose a reset:
a component's own `display: grid` outranks the bare attribute, so **every modal
painted open on load and Close did nothing**. The owner reports "random windows I
can't close". Put the rule in the theme and make the checker fail a theme that
drops it.

### Runtime theme selection

- Apply the stylesheet from a small synchronous script in `<head>` (not a deferred
  one): a deferred sheet paints the default theme first and then swaps, which is a
  visible flash on every navigation.
- Resolution order: `?theme=` → `localStorage` → a `data-theme` attribute the server
  stamped on `<html>`. The server value is the fallback that survives blocked
  storage (private mode throws on `localStorage`).
- Persist a `?theme=` link into storage on arrival, or a shared link looks right once
  and reverts on the next page.
- An unknown theme id must fall back, never 404 or panic — stale bookmarks outlive
  theme removals.

## Importing a third-party HTML component under `default-src 'self'`

The owner supplies a standalone dashboard (Tailwind CDN, Google Fonts, inline
`<style>`, inline `<script>`) and asks for it "exactly as it is". Four of those are
blocked. The instinct — relax the CSP — is wrong; see the owner rule in SKILL.md.

### Measure what the policy actually permits before designing around it

Do not reason from the spec. Serve a page behind the exact production header and
read computed styles back. Measured result on `style-src 'self'` with no
`'unsafe-inline'`:

| Mechanism | Result |
|---|---|
| inline `<style>` element | **blocked** (computed colour stayed default) |
| `style="…"` attribute in markup | **blocked** |
| style attribute injected via `innerHTML` | **blocked** |
| `el.style.color = …` (CSSOM) | **works** |
| `el.setAttribute('style', …)` | **works** |

That last pair is what makes "import exactly as is" achievable: a component whose
dynamic colouring writes through the CSSOM needs **zero logic changes**. Count the
`style=` usages, then check whether they are string-built HTML (blocked, must
convert) or property writes (fine). `scripts/csp_capability_probe.py` reproduces the
measurement.

### The four substitutions that are delivery-only

| Original | Replacement |
|---|---|
| `<script src="cdn.tailwindcss.com">` | compile once to static CSS of the used utilities |
| `@import url('fonts.googleapis.com…')` | self-host the woff2 faces |
| inline `<style>` | external stylesheet from our origin |
| inline `<script>` | external JS from our origin |

None of these touch component logic, and the result is **faster** than the original:
the Tailwind CDN ships a runtime JIT compiler and compiles on every page load; a
compiled sheet for the classes actually used was **23KB**.

Compiling Tailwind for a single component:

```bash
npm install tailwindcss@3
# config: darkMode:'class', content:[the component html], theme.extend for custom
# fontFamily/colors the file declares in its tailwind.config block
npx tailwindcss -c tailwind.config.js -i in.css -o out.css --minify
```

Commit the config beside the output with the reason, so a future edit to the
component is recompiled rather than hand-patched.

### Self-hosting Google fonts correctly

A browser UA string determines the format served. A generic curl UA returns `.ttf`
and often a **1716-byte placeholder** rather than a real face — check the byte size.
Use a modern Chrome UA to get `.woff2`, then keep only the `latin` subset block
(latin-ext roughly doubles the bytes for an English UI).

The CSS splits blocks by subset comment; parse it that way rather than taking the
first URL per weight:

```python
parts = re.split(r'/\*\s*([a-z-]+)\s*\*/', css)
# parts[1::2] = subset names, parts[2::2] = their blocks
```

Load-order note: an `@font-face` in the base theme and the same family declared in
an imported component are independent. Put the faces with the component's CSS so it
works whether or not the console theme loads.

### Mounting a component that self-initialises

A component authored as a standalone page usually ends with
`window.addEventListener('DOMContentLoaded', init)`. Injecting its markup later and
appending its `<script>` means that event **has already fired**, so `init` never runs
and every `getElementById` is null. Fetch the fragment, insert it, then load the
script and re-dispatch the event:

```js
mount.innerHTML = await (await fetch('/component.html')).text();
const s = document.createElement('script');
s.src = '/component.js';
s.onload = () => {
  if (document.readyState !== 'loading') window.dispatchEvent(new Event('DOMContentLoaded'));
};
document.body.appendChild(s);
```

Serve the component as three separate assets (`.html` fragment, `.css`, `.js`) so it
stays a unit that can be replaced wholesale without touching the dashboard shell.

### Verify inside the real page, under the real headers

A standalone harness proves the component works; it does not prove it works inside
the console. Assert after mounting in `/control`: the chart renders its expected path
count, the legend and KPIs populate, both fonts resolve, and every toolbar mode
(layouts, curve styles, isolation) still responds.

## Axum: one parameter per path segment, or the whole service fails to start

`/themes/{id}.css` is an **invalid** axum route. The panic happens at router
construction, so the process exits during boot and every request returns 502 — not a
404 for the bad path, the entire service.

- Keep one parameter per segment: `/themes/{id}`, then strip the extension in the
  handler (`id.strip_suffix(".css")`).
- Register a path **once** with both methods on it
  (`get(h).post(h2)`); repeated `.route()` calls on the same literal shadow or are
  rejected, and the symptom is one method mysteriously missing.
- A new route is a startup risk, so verify with `systemctl is-active` **and**
  `journalctl -u <unit> | grep -i panic` after deploy. `activating` on a young unit
  is a crash loop, not a slow start.
- When a helper is typed `&'static str` and you need to pass a runtime-built value,
  relax it to `impl AsRef<str>` rather than leaking the string.

# Discord Applications — Question Coverage and Live Read-back

Use this reference for any Venary `/apply` staff-application catalog or DM-questionnaire change.

## Required applicant-context coverage

Every enabled application lane should contain explicit required questions for:

- timezone;
- dependable weekly availability/coverage;
- languages spoken, with proficiency or comfort level.

Do not infer these from a generic experience, availability, or communication question. Timezone without languages is an incomplete coverage contract.

## Activation gate

Before announcing or enabling a catalog:

1. Inspect every enabled slug's ordered prompts in the candidate configuration.
2. Assert each lane has explicit timezone, availability, and language prompts.
3. Seed through a transaction only after the candidate passes that matrix.
4. Query the live database by enabled application and ordered question.
5. Verify exact enabled slugs, question counts, prompt coverage, and order. Do not print applicant `answer_text` or private submissions.
6. Record the read-back evidence separately from source acceptance and messaging effects.

A successful seed transaction or a source configuration file is not proof that every required screening dimension reached live state.

## 2026-08-23 finding

The six live lanes had explicit timezone questions, but none had a languages-spoken question. The omission was detected only by a live Postgres read-back across all enabled slugs after the owner asked about it. The catalog was therefore not fully complete for the intended industry-grade intake contract.

Live schema note: `discord_applications.enabled` is an integer flag (`1`), not a Postgres boolean. Use `WHERE enabled = 1` in the verification probe.

## Safe probe shape

Use the service's `Config.getDatabaseConfig()` and an in-process `pg` pool. Emit only booleans, slugs, counts, and question sort positions; never emit connection strings, credentials, applicant answers, or raw submission payloads.

```sql
SELECT a.slug, a.name, q.sort_order, q.prompt
FROM discord_applications a
LEFT JOIN discord_application_questions q
  ON q.application_id = a.id
WHERE a.enabled = 1
ORDER BY a.slug, q.sort_order;
```

Classify prompts with explicit, reviewable checks for timezone, availability/coverage, and languages/speaking/proficiency. Keep the exact prompt text out of routine logs unless it is public configuration and needed for a bounded review.

## Catalog-question change recipe

Use this for a bounded change to an existing live `/apply` catalog.

### 1. Enumerate the live scope

Query enabled applications and ordered question metadata first. For a family
such as Minecraft-included applications, use the live slug predicate only to
find candidates, then record the exact resulting slug list and IDs in the
candidate. Do not silently include disabled lanes, historical lanes, or a
second application whose name merely contains a matching word.

Also record metadata-only counts before the effect:

```bash
sudo -u postgres psql -d venary_beta -P pager=off -F $'\\t' -At -c "SELECT a.slug,COUNT(s.id),COUNT(ans.id) FROM discord_applications a LEFT JOIN discord_application_submissions s ON s.application_id=a.id LEFT JOIN discord_application_answers ans ON ans.submission_id=s.id WHERE a.enabled=1 AND a.slug IN ('<exact-target>') GROUP BY a.slug ORDER BY a.slug;"
```

Check `status = 'in_progress'` separately. If any session is active, inspect
whether the runtime chooses the next unanswered question dynamically and decide
whether the new question is safe for that session; do not assume a catalog edit
is future-only without checking the state machine.

### 2. Build the candidate

Pin the exact baseline metadata hash, target IDs/slugs, desired prompt, required
flag, insertion position, existing-row standardizations, preservation rules,
forbidden tables/effects, and the expected read-back matrix. For a username
intake request, prefer one short required prompt and the existing generic answer
storage. Do not create a dedicated field merely to duplicate the answer path.

Preserve existing question IDs and relative order. If one target already has a
bare or semantically equivalent prompt, standardize that row in place. For each
missing target, shift its existing rows by one and insert the new prompt at
`sort_order = 0` in the same transaction. Do not append a second copy and plan
to remove it later.

### 3. Protect and apply the effect

Take a restricted custom-format database backup before mutation:

```bash
sudo -u postgres pg_dump --format=custom --no-owner --no-privileges --file=/tmp/<catalog>.dump venary_beta
install -o root -g root -m 600 /tmp/<catalog>.dump /root/work/<catalog>-pre-effect.dump
```

The SQL should begin with `BEGIN` and fail closed when exact target IDs/slugs,
enabled state, existing question identity, counts, or duplicate absence drift.
Shift only the pinned target rows, insert/update only the intended questions, and
write at most a metadata-only audit record. Never reference submission or answer
tables in the mutation.

If the SQL artifact is root-only, invoke it through shell stdin redirection:

```bash
sudo -u postgres psql -d venary_beta -v ON_ERROR_STOP=1 < /root/work/<catalog>/APPLY.sql
```

Do not use `psql -f` against a root-only path under the `postgres` user; the
server process may be unable to read the artifact even though the invoking shell
can.

### 4. Verify independently and read back

Before the effect, run deterministic candidate/pin, baseline, SQL-scope, backup,
and service-state gates. Have one independent read-only verifier inspect the
exact candidate and transaction without executing SQL, accessing credentials,
or reading applicant answers. Record Hermes acceptance separately from owner
effect authority.

After the effect, query fresh metadata and assert all of the following:

- every exact target lane has exactly one required copy at the intended order;
- existing question IDs remain present and their relative order is preserved;
- only the explicitly named equivalent prompt changed wording;
- no non-target application changed;
- the runtime resolver finds every target enabled;
- submission and answer counts equal the pre-effect metadata snapshot, unless
  a separately identified concurrent applicant action explains the delta;
- the metadata-only audit row identifies the candidate and says applicant answers
  were untouched;
- service state remains healthy, with no restart claimed unless one occurred.

Use the actual before snapshot for preservation counts. Never hard-code a count
from an earlier probe or session summary: a concurrent applicant can change the
submission count while the answer count remains stable, and a guessed baseline
can falsely mark a correct effect as failed.

### 5. Historical and review boundaries

New required questions affect future applications and may be selected for an
in-progress session by the dynamic `nextUnansweredQuestion` query. Do not
backfill completed submissions or rewrite historical answers. The existing admin
submission-detail path is sufficient for reviewing a generic username answer;
separate Minecraft account-link or API verification is a different feature and
requires its own candidate and authority.

Keep candidate, verifier, acceptance, effect, backup, and read-back artifacts in
one reusable work directory. Record exact hashes and paths, but never preserve
answer text, connection strings, tokens, or other protected payloads.

# Discord application submission embeds

Use for Venary `/apply` submission notifications that must remain privacy-safe and dashboard-controlled.

## Runtime contract

Store a JSON setting under `discord_settings.key = 'application_submissions'` with explicit fields:

```json
{
  "enabled": true,
  "channel_id": "<staff-channel-snowflake>",
  "dashboard_url": "https://admin.vonix.network/discord/applications",
  "include_answers": false
}
```

Completed submissions publish a metadata-only embed. Safe fields are application name/slug, applicant mention/username, submission ID, answer count, submitted timestamp, and a dashboard link. Never copy answer text/value, passwords, tokens, recovery codes, API keys, connection strings, or other secrets into Discord messages, logs, audit payloads, or candidate artifacts.

Do not attach Discord components/buttons or add a Discord approval/denial route. The embed must explicitly direct staff to the Admin Dashboard. The dashboard transition persists the authenticated account in `decided_by` and the application audit actor; display the decision account in submission detail.

Persist notification outcome fields on the submission:

- `notification_channel_id`
- `notification_message_id`
- `notification_sent_at`
- `notification_error`

Audit `submission.embed_posted` and `submission.embed_failed` with channel/message metadata only. A notification failure must not erase or reverse the submitted application.

## Candidate and production sequence

1. Inspect live migration head, `discord_settings` keys, application module, dashboard route, and dirty-tree ownership.
2. Add an idempotent migration for the four notification columns and default setting. Use `ON CONFLICT (key) DO NOTHING` to avoid silently overwriting an existing operator setting.
3. Run syntax, focused application contract tests, the full backend suite, and the Admin production build. If repository-wide lint scans ignored/generated rollback bundles, lint only edited Admin sources as a separate gate and record the scope.
4. Freeze exact source hashes in a candidate/pin. Independently verify the exact pin read-only. If a verifier reports a pin mismatch after a material fix, create a successor pin; never repair the pinned candidate in place.
5. Apply the migration only through the normal service boot path under separate owner effect authority. Read back the migration head, four columns, setting booleans/channel ID, service state, bot-online logs, and health endpoint.
6. Do not create a fake applicant submission to exercise delivery without explicit disposable-test authority. If no such authority exists, record click-through as intentionally unexercised and do not backfill pre-existing submissions without separate authorization.

## Pitfalls

- Snowflake validation can be silently broken by over-escaping during patching. The runtime validator must be `/^\d{15,25}$/`, not a pattern matching a literal backslash followed by `d`. Test the exact requested channel ID in a pure helper/contract test before restart.
- `discord_settings` is cached at process startup. A database insert is not proof that the running bot has loaded it; verify after the normal restart/settings-load path.
- Service active, bot-online logs, and HTTP health do not prove Discord delivery. Delivery proof requires a real message ID read-back; never invent one.
- Existing submitted rows predate the feature. Historical backfill is a separate external effect; do not silently send old applicant metadata.
- Acceptance, independent verification, migration application, restart authority, and live effect evidence remain separate records.

# Guild-wide channel naming standardization

Reusable recipe for an owner request to rename/reorganize many or all channels in one
guild into a consistent `<emoji>┃<name>` style. Rename-only: no moves, no reorder, no
permission, topic, or type changes.

## Shape of the effect

```text
read-only guild preimage -> deterministic plan + gates -> dry-run eligibility
-> owner apply authority -> PATCH /channels/:id {name} -> per-channel read-back
-> guild-wide reconciliation -> acceptance record (separate from the effect)
```

## 1. Preimage must be hash-stable

Capture id, name, `type`, `parent_id`, `position`, `topic`, `nsfw`,
`rate_limit_per_user`, `bitrate`, `user_limit`, and `permission_overwrites` for every
channel in one `GET /guilds/{id}/channels`.

Sort `permission_overwrites` by `id` (then `type`) before serializing. Discord returns
the overwrite array in an order that varies between identical requests, so a raw capture
re-hashes to a different value each time and no plan can be pinned to it. Verify the fix
by building the preimage twice and requiring identical SHA-256 before you publish any
pin that references it.

Do not paste the whole preimage into the conversation or a report; it is full of channel
metadata. Emit a non-secret fingerprint plus a channel count, and keep the file at mode
`600`.

## 2. Plan derivation

Build exactly one plan entry per live channel, keyed by channel id, always carrying:

- the pinned `old_name` (copied from the preimage, never retyped),
- the derived `new_name`,
- the numeric `type`,
- a venue-class label derived from `type` (`4`=category, `0`=text, `5`=news,
  `15`=forum, `2`=voice, `13`=stage),
- the preimage `parent_id` and `position` as *reference* values for drift detection.

Derive the label from `type`; do not hand-write it. A label that contradicts the source
field is a real defect even when the rename itself is correct, and a reviewer will catch
it. Keep reference values in names that cannot be confused with PATCH payload fields
(`preimage_parent_id`, not `parent_id`), and record the PATCH-able field set explicitly
so a reviewer can confirm only `name` is ever sent.

## 3. Style gates

- Exactly one separator per name, and it must be the exact codepoint the rest of the
  guild already uses. Confirm against the live production generator rather than assuming:
  `server/modules/discord/tickets.js` builds `🎟️┃<n>-<user>` with **U+2503 HEAVY
  VERTICAL BAR**. Reject ASCII `|` `0x7C`, `U+2223`, `U+FF5C`, and `U+01C0`.
- One pictograph before the separator; the check should accept a trailing `U+FE0F`
  variation selector (emoji presentation) and reject a second symbol.
- Name length ≤100 characters. Names beyond ~25 characters also truncate badly in the
  Discord sidebar, so keep working names short.
- No two channels may share a name inside the same parent, and category names must be
  unique across the guild. Check the postimage namespace, not just the new names.
- Slug-shaped text channels read best and keep existing deep links/pasted references
  recognizable; changing only the emoji prefix and separator avoids churn in a channel's
  slug characters.

## 4. Pre-flight the refactor hazard

The real risk of a rename is deployed config that resolves a channel **by name**. Search
`/var/www/VenaryService/server`, `data/config.json` (keys/structure only, never values),
`/root/.hermes/config.yaml`, the skills tree, and `/etc/systemd/system` for each old name.
Classify every hit as ID-based (survives) or name-literal (breaks).

Guild-level settings — `rules_channel_id`, `public_updates_channel_id`,
`system_channel_id` — are ID-based and must be left alone. Hit counts in documentation or
skill reference files are prose labels, not runtime lookups; say so rather than filing
them as breakages.

## 5. Dry run, then apply

Dry-run each entry with a fresh per-channel `GET`, failing closed per channel on:
channel unavailable, guild mismatch, live name != pinned `old_name`, or type mismatch.
A plan with zero blocked entries is ready for the effect decision — it is **not** apply
authority. Present the itemized mapping grouped by parent category and wait.

On apply:

1. Re-verify the pinned preimage and plan hashes inside the effect script and abort on
   mismatch before the first request.
2. Snapshot the guarded fields (`type`, `parent_id`, `position`, `topic`,
   `permission_overwrites`, `bitrate`, `user_limit`, `rate_limit_per_user`, `nsfw`)
   before each PATCH.
3. `PATCH /channels/:id` with `{"name": ...}` and an `X-Audit-Log-Reason` header. URL-encode
   the reason.
4. Re-`GET` the channel and require the new name, the configured guild, and byte-equal
   guarded fields. Record renamed_verified / skipped_drift / patch_failed / renamed_unexpected_state
   per channel rather than a single summary.
5. Honor `retry_after` on 429 with a bounded retry and no busier loop than ~1 request per
   0.3s, so the guild-wide run does not trip rate limits.

## 6. Reconciliation, acceptance, rollback

The acceptance record states that the rename happened; the effect record states that the
owner authorized it and it was executed. Keep them separate, and do not read a clean
pre-flight as acceptance.

- Record the pinned plan hash, the plan id count, the independent verifier's verdict, and
  an explicit `effects: NOT_PERFORMED` until the apply actually runs.
- Rollback is the pinned preimage: it holds every original name, so a full revert is one
  pass of the same PATCH loop in the opposite direction.

## Pitfalls

1. **A coarse venue-class label is a defect.** Mapping voice/stage and text/forum/news
   into a single `kind` makes the plan disagree with its own numeric type; a reviewer will
   reject it. Derive the label from `type`.
2. **Never re-derive a pinned preimage mid-flight.** Discord's overwrite ordering makes an
   unsorted capture unstable, so a byte-stable pin requires the sort; if you already
   published an unstable pin, issue a successor and correct the prose in one pass rather
   than editing the reviewed artifact in place.
3. **A successor dispatch must not overwrite the predecessor's verdict file.** Give every
   round its own versioned output path; if a verdict is lost, mark it superseded and
   restore it as provenance from the captured transcript, not as acceptance evidence.
4. **Do not renumber or reformat the plan to match a reviewer's incidental count.** If a
   reviewer flags a prose count, fix the prose — the reviewed plan and preimage bytes stay
   exactly as they were reviewed.

# Minecraft server-option parity session reference

## What failed and why

A first candidate appended seven ticket buttons from the current `mc_servers` roster while preserving the eight old buttons. The live panel already contained semantic equivalents for some current servers, including `Linggango`. Independent Sol verification correctly rejected the candidate because `Linggango` appeared twice.

A second correction was attempted on top of that flawed candidate and appended another six buttons, which compounded duplicates. The reliable recovery was to use a fresh rollback dump captured before the correction, rebuild the candidate from that immutable baseline, and then apply one narrow transaction.

## Correct candidate rules

1. Use stable `mc_servers.id` values as the join key.
2. Build explicit semantic mappings before additions:
   - `Wings Of Berk` ↔ `Wings of Berk`
   - `OtherWorld [DND]` ↔ `Otherworld [Dungeons & Dragons]`
   - `Stone Block 4` ↔ `FTB StoneBlock 4`
   - `Linggango` ↔ `Linggango`
3. Append only truly absent ticket entries. In the verified run, the final ticket count was 11: eight original entries plus three missing current servers (`Better Minecraft 6`, `How To Train Your Dragon`, `Guns Magic And Dragons`).
4. Preserve all original role-option tuples and append missing proven role mappings at the end. The verified run ended with 13 role options and the newly added HTTYD role at `sort_order=12`; existing options retained their original order.
5. If a candidate has already been applied and is rejected, do not append another correction on top. Re-export or restore the pre-change state, capture a new rollback artifact, and rebuild from that baseline.

## Independent verification evidence shape

The verifier should inspect only a pinned candidate, the immutable rollback dump, and a live read-back artifact. It should check:

- candidate digest matches the exact expected digest;
- first eight ticket objects equal the rollback baseline in order;
- live ticket array equals the intended baseline transformation;
- semantic server coverage is exactly one per authoritative roster entry;
- original 12 role tuples are preserved in order;
- all authoritative role IDs occur exactly once;
- no unrelated rows/columns are changed.

A rejected verifier result is preserved as evidence; issue a successor pin with `supersedes_pin_digest` and explain the correction.

## Publish/read-back shape

Ticket and role messages are separate Discord effects. For each one, require:

- HTTP 200 PATCH/publish response;
- unchanged channel/message identity when editing in place, or explicit evidence of a new message if fallback send occurs;
- fresh Discord message GET showing the expected component count and custom-ID family (`vtkt:open:<panel>:<index>` or `vrm:btn:<menu>:<role_id>`).

Database row counts do not prove Discord visibility. No service restart is needed for JSON panel/menu changes when runtime reads configuration during publish/interactions.

# Minecraft server-option parity reference

Use this reference for the recurring request: every authoritative Minecraft server must be represented in both the Venary ticket panel and the Minecraft react-role surface.

## Live data model

- Authoritative roster: `venary_beta.mc_servers`
- Ticket surface: `discord_ticket_panels.buttons` JSON, target row identified by the live panel inspection
- React-role surface: `discord_role_menus` plus `discord_role_menu_options`, target menu identified by the live menu inspection
- Runtime publishers: `tickets.publishPanel(panelId)` and `roleMenus.publish(menuId)`
- Admin API routes: `POST /api/admin/discord/ticket-panels/:id/publish` and `POST /api/admin/discord/role-menus/:id/publish`

## Candidate construction

Use stable `mc_servers.id` values as the internal join key. Current display names are data, not identifiers. Preserve unrelated ticket buttons and role-menu options in their existing order. Add or update only the server entries requested by the owner.

For each server, record:

```text
mc_server_id | current_name | ticket_button_label | ticket_button_emoji | role_id | role_option_label | role_option_emoji
```

The `role_id` column must be populated only after a live guild-role read proves that the role snowflake exists in the configured guild. A row in `discord_role_menu_options` is historical configuration, not live Discord evidence.

## Validation gates

- Ticket buttons: normalize using the same limits as `normalizeButtonsForStorage` in `server/modules/discord/index.js`; maximum 25 buttons, label ≤80, emoji ≤32, valid button color, and maximum 5 modal fields.
- Role menu: verify the menu style/mode and Discord component limits. Button-style menus are capped at 25 options; select menus are also capped at 25 options.
- Parity: every authoritative server has exactly one intended ticket entry and one proven role mapping; no duplicate server IDs; unrelated options remain unchanged.
- Effect: database read-back proves stored candidate equality only. Each publish must be treated as a separate external Discord effect with its own response and message-identity/read-back evidence.

## Known roster-shape example

A live roster may include entries such as Better Minecraft 6, Wings Of Berk, How To Train Your Dragon, Linggango, OtherWorld [DND], Stone Block 4, and Guns Magic And Dragons. Never hard-code this list; re-query `mc_servers` each session because servers can be added, renamed, or retired.

## Stop conditions

Stop before mutation or publish when:

- the authoritative roster cannot be identified;
- the target panel/menu is ambiguous;
- any server's role snowflake is guessed, stale, or not proven against the configured guild;
- a missing Discord role would need to be created without separate owner authority;
- the candidate exceeds Discord component caps or cannot preserve existing entries;
- independent verification or downstream message read-back is unavailable.

Do not claim "all servers are covered" from database labels alone. Report ticket-panel parity, role-menu parity, and Discord visibility as separate states.

# Rust port type fidelity (tokio-postgres against the Venary schema)

Depth for the SKILL.md rule: tokio-postgres decodes by EXACT SQL type, so a
wrong Rust target is a runtime panic, not a coercion. In a long-lived service
that panic is a process death.

## The failure signature

```
thread 'main' panicked at crates/bot/src/...: error retrieving column 3:
  error deserializing column 3
```

It names a column INDEX, not a column name, so the first job is mapping the index
back to the query. Print the query next to the index; do not guess from the struct
order.

The second-order symptom is what makes this expensive: systemd restarts the
process, so the unit reads `active`, the health probe passes, and only the code
path that touched the bad column is dead. A surface that "sometimes" does nothing
is usually this.

## Enumerate the real types before writing a decode

```sql
SELECT table_name || '|' || column_name || '|' || data_type
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;
```

Three categories matter:

| Category | SQL type | Rust target | Note |
|---|---|---|---|
| Counts | `bigint` | `i64` | `COUNT(*)` is always bigint |
| Flags | `integer` (0/1) | `i32`, compare `!= 0` | almost never real `boolean` |
| Sums | `numeric` | cast `::bigint` in SQL | `SUM(int4)` widens to numeric |
| Time | `timestamptz` | `to_char(...)::text` | binary format needs a cargo feature |

A `SELECT pg_typeof(SUM(col))` settles the aggregate question in one query
instead of a rebuild cycle.

## The two aggregate traps

`SUM()` over an `integer` column returns `numeric`. No integer Rust type decodes
it, and the panic looks identical to an int4/i64 mismatch. Cast in the query:

```sql
SELECT COUNT(*), COALESCE(SUM(xp), 0)::bigint FROM discord_levels
```

`timestamptz` needs the `with-chrono-*` feature to decode natively. Without it, a
hand-rolled `FromSql` impl that parses the text form panics on the binary wire
format instead — the impl looks right and never runs on the bytes it receives.
Select text and skip the problem:

```sql
SELECT to_char(date_trunc('day', bucket_utc), 'YYYY-MM-DD"T"HH24:MI:SS') AS b
```

## The pre-deploy gate

`scripts/check-bot-types.py` (in this skill) holds a table of
`(table, column, rust_target)` and fails when a declared read does not match the
column's real type. Run it against the live database before deploying.

Extend the table whenever a new query is added — the check is only as good as its
list, and the point is to make the fifth occurrence impossible rather than to
have caught the first four.

Two verdict tables exist deliberately: `STRICT` (what actually decodes) and a
looser `COMPAT`. Report from `STRICT`. A `bigint` column CAN be narrowed to `i32`
in some paths, but an `integer` column can never be widened to `i64` — the
asymmetry is the whole bug.

## The sibling trap: JSON `null` into a non-`Option` container

Type fidelity is not only about SQL. The same all-or-nothing decode failure happens
in serde when a live JSON column stores `null` for an empty list:

```json
{"label": "General Tickets", "staff_role_ids": null, "form": null}
```

A bare `Vec<String>` / `Vec<FormField>` **cannot** deserialize `null`, and serde
rejects the enclosing struct — so a `Vec<PanelButton>` built from that array
becomes `[]`. The row is correctly configured in the database, the panel renders,
and every click returns `button_out_of_range` because the button list is empty.

This is the JSON twin of the int4/i64 panic: a silent type assumption that
manifests as a domain error far from its cause.

```rust
fn null_as_empty_vec<'de, D, T>(d: D) -> Result<Vec<T>, D::Error>
where D: serde::Deserializer<'de>, T: serde::Deserialize<'de>
{
    Ok(Option::<Vec<T>>::deserialize(d)?.unwrap_or_default())
}
```

- Apply `#[serde(default, deserialize_with = "null_as_empty_vec")]` to **every**
  `Vec<T>` read from a live JSON column until you have seen the real value.
- **Bound the damage from an empty collection.** A downstream bounds/range error
  (`out_of_range`, `index out of bounds`, `no such item`) on a parsed collection
  almost always means the collection failed to parse. Log the parsed length at the
  point of use so an empty list is visible rather than inferred.

## Proving a fix against real data, not a fixture

The gate that matters is not "a test exists" but "the test uses the bytes the
server will actually send". A hand-written fixture omits exactly the nulls, odd
casing and camelCase keys that cause the failure.

Pull the real value and parse that string:

```bash
psql -At -c "SELECT buttons FROM discord_ticket_panels WHERE id=1" > /tmp/live.json
cargo run --example livepanel    # parses /tmp/live.json, asserts the counts
```

A one-shot `examples/` binary is the cheapest harness for this: it links the real
crate type, takes the real payload, and can assert structure (`len() == 5`,
`form.len() == 1`) that a fixture-based unit test would have got wrong in the same
way the code did. Delete it after, or keep it as a regression check.

## The containment layer

A type mismatch is unavoidable to find; a process death is not acceptable. Wrap
dispatch so a panic is one dropped event:

```rust
let fut = std::panic::AssertUnwindSafe(dispatch(&app, ev));
if futures_util::FutureExt::catch_unwind(fut).await.is_err() {
    tracing::error!(event = label, "handler panicked; event dropped");
}
```

The label must name the event class (`interaction`, `message_create`,
`reaction_add`, …), because the panic message itself only names a column index.

This is a containment layer, not a substitute for the type gate: a dropped event
is better than an outage, and still wrong.

# Ticket channel rename recipe

This reference captures the validated legacy-channel reconciliation pattern for the in-house Venary bot.

## Candidate plan

Use the live `discord_tickets` table as the authoritative ticket identity source. Store only metadata needed for the effect: ticket number, channel ID, current name, desired name, HTTP status, and a reason code. Keep the plan mode 0600 when it contains usernames or channel metadata.

```text
DB rows -> Discord GET /channels/:id -> eligibility checks -> collision check -> pinned plan
```

Eligibility is deliberately narrow:

- `guild_id` equals `Config.get('discord.guildId')`;
- channel `type === 0`;
- current name starts with the legacy `ticket-` prefix;
- current name equals the pinned plan value;
- desired names are unique.

Use one deterministic safe-name function for ticket creation, synchronization, and the rename plan. Preserve the ticket number. The username component should be bounded and Discord-safe; the plan must not silently truncate the number or produce an empty name.

## Effect and verification

For each pinned eligible row:

1. Fresh GET and exact precondition check.
2. `PATCH /channels/:id` with only `{name: desired}` and an audit reason.
3. Fresh GET of the same channel.
4. Require HTTP 200, configured guild, type 0, and exact desired name.
5. Record `renamed_verified`, `patch_failed`, `skipped_drift_or_unavailable`, or `renamed_unverified`.

Run a separate read-only verifier in a new process over the pinned target list. Then GET the entire configured guild channel list and report remaining names beginning with `ticket-`. A generic channel such as `ticket-completions` is not a ticket row and must remain unchanged unless separately named. Missing Discord channels referenced by the database are stale references, not rename failures requiring guessed replacements.

## Safe secret handling

Use `Config.get('discord.botToken')` only in process memory. Do not put the token in argv, temporary JSON, logs, tool output, or the final report. Output only counts, public channel names/IDs when necessary, and status/reason fields.

## Validated outcome pattern

A successful run should retain four artifacts beside the deployment record:

- `discord-channel-rename-plan.json`
- `discord-channel-rename-results.json`
- `discord-channel-rename-verification.json`
- `discord-guild-legacy-channel-scan.json`

Acceptance requires exact target-list read-back plus the independent verifier. The guild-wide scan is a completeness check, not permission to rename untracked or generic channels.

# Venary ticket message synchronization

Use this reference whenever a Venary Discord ticket conversation is expected to synchronize automatically into `discord_ticket_messages` and the admin dashboard.

## Contract

Treat synchronization as four separate contracts:

1. **Gateway capture** — `messageCreate` is registered on the live Discord client after the bot is ready and receives eligible messages.
2. **Historical/recovery reconciliation** — messages that existed before startup, or whose gateway event was missed, are imported without requiring an operator to press a manual Sync button.
3. **Persistence integrity** — inserts are idempotent by Discord message ID and lifecycle-bound to the ticket's current status, channel, and lifecycle version.
4. **Dashboard freshness** — the detail endpoint performs a bounded recent reconciliation and the selected-ticket query refreshes automatically; database insertion alone is not UI proof.

A listener registration, a successful manual Sync endpoint, a row count, or a service `active` state proves only one narrow property. Do not call auto-sync complete until all four contracts have evidence.

## Safe implementation pattern

- On bot readiness, run a full backfill for active/non-closed tickets. Record per-ticket scanned and inserted counts and surface ticket-level failures.
- Keep a bounded recent reconciliation loop for active tickets. Fetch the latest message window rather than using only a `last stored ID` cursor: a cursor can permanently skip an older event if a newer event was stored first. Use `ON CONFLICT`/equivalent idempotency to make overlap safe.
- If a startup pass partially fails, keep bootstrap incomplete and retry failed tickets. Do not report success because the outer loop returned or because most tickets passed.
- Coalesce concurrent recent-sync requests per ticket and cache briefly so dashboard polling cannot multiply Discord API traffic linearly with viewer count.
- Pass `expectedStatus`, `expectedChannelId`, and `expectedLifecycleVersion` into the persistence boundary. A message read before close/reopen must not be inserted after the ticket lifecycle has changed.
- Exclude only the configured bot's own outbound messages and the stored opening-message ID. Do not discard every `author.bot` message: third-party bot/webhook messages can be part of the ticket conversation.
- Preserve attachment-only messages and give embed/sticker/system-only messages a bounded visible metadata marker instead of silently dropping them.
- Keep the original opening request as a separate ticket snapshot; do not use the opening snapshot as proof that conversation synchronization works.

## Verification matrix

Before deployment, run focused helper/contract tests, the full relevant suite, syntax/build/lint/diff checks, and an exact independent review of the pinned candidate. After activation:

- verify a fresh PID/start time, clean startup journal, and no auto-sync failure lines;
- read back per-ticket startup reconciliation evidence;
- compare live Discord message IDs against stored `discord_ticket_messages` IDs for every active ticket, excluding only the configured bot's opening snapshot; report missing and unexpected sets, not just counts;
- verify duplicate Discord IDs are zero;
- verify the served dashboard asset hash matches the local accepted artifact and that the unauthenticated API status remains the expected auth response;
- if a fresh event is required, use a disposable test channel or an explicitly authorized live test post. Do not create a synthetic message in a customer ticket merely to manufacture evidence.

Historical reconciliation and ID parity are strong live evidence, but they do not prove a post-deploy third-party event unless one actually occurs. State that gate honestly and offer a bounded owner action when needed.

## Common false-completion cases

- `messageCreate` exists, but only future messages are captured; pre-existing channel history remains manual-only.
- The database receives the event, but React Query never refetches, so the operator sees stale conversation data.
- A full-history sync skips all bot authors and silently loses third-party bot/webhook messages.
- A `last stored ID` cursor misses a hole after out-of-order event handling.
- Per-ticket errors are caught and logged while the top-level bootstrap still reports success.
- A service restart is healthy, but the active process loaded a different source/artifact than the reviewed candidate.
- A public test post is sent into a real ticket without explicit disposable-channel authority.

## Related production evidence

Pair this reference with `candidate-acceptance-verification` for exact candidate pins and independent review, and `production-deployment-operations` for dirty-tree deployment, prior-artifact rollback, fresh PID/readiness, and public asset read-back.

# Ticket panel category + Tickets editor (2026-08-16)

Session evidence for moving new tickets into a Discord category and adding a real panel editor. Durable rules live in `SKILL.md` and `references/ticket-panels.md`.

## Live identities (guild `1206196176337240104`)

| Object | ID | Note |
|---|---|---|
| Panel row | `1` / name `Tickets` | Single live `discord_ticket_panels` row |
| Panel publish channel | `1465902840751853600` | `#open-ticket`; leave under Support unless owner names it |
| Old category | `1465902707692011520` | Discord category `Support` |
| New category | `1538454511318863872` | Discord category `Tickets` |
| Transcript channel | `1518701567165857883` | Unchanged this session |
| Buttons digest | `8ef4b943b520cd67f686984ad1ca07627b2a024f3e030fd33a3a3d62e598cbad` | 11 buttons, all inherit panel default |

## What is not automatic

- Stored `category_id` affects **new** ticket channel create only (`parent: categoryId` in `_createTicketCore`).
- Existing open ticket channels stay in the old category until each is PATCH'd to the new `parent_id`.
- Category-only DB writes do **not** need a panel republish or Venary restart.
- The Tickets page used to expose only New / Publish / Delete. Edit now exists; it still does not send `buttons`.

## Merge-safe PUT (required)

`PUT /api/admin/discord/ticket-panels/:id` in `server/modules/discord/index.js` MUST load the existing row and keep omitted fields, especially `buttons`. Omit or `null` `buttons` keeps the stored TEXT JSON. An explicit array replaces it. A full-replace PUT from the new editor would have wiped all 11 buttons.

Restart `venary` after that handler change. Do not restart for a DB-only `category_id` write.

## Admin UI deploy

- Source: `/var/www/VenaryService/admin-mui/src/pages/discord/DiscordTickets.tsx`
- Live static root: `/var/www/VenaryService/admin-mui/dist` via `admin.vonix.network`
- Stale: `/var/www/VenaryAdminMUI`, `betaadmin.vonix.network`
- Build: `VITE_USE_MOCK=0 npm run build` in `admin-mui`. Archive `dist/` first.
- Editor fields: name, panel channel, ticket category, transcript channel, title, description, open message, enabled. Select menus need an unknown-ID fallback MenuItem so a saved snowflake still renders if the channel list is incomplete.

## Channel move recipe

1. Backup panel row + `buttons` + open-ticket channel IDs under `/root/DEV/backups/venary-ticket-panel-category-<stamp>/`.
2. Update `category_id` with a guarded peer-auth UPDATE (`WHERE id = 1 AND category_id = <old>`).
3. Read back category, button count, and buttons SHA-256 against the backup digest.
4. PATCH only the owner-authorized open ticket channel IDs. Verify each `parent_id`. Re-fetch the publish channel and confirm it did **not** move.
5. Do not print ticket message contents or the bot token. Config load stays in-process.

This session moved open tickets `63, 77, 82, 96, 97, 100, 104, 107, 109`. `#open-ticket` stayed under Support.

## Query trap

`discord_ticket_panels.buttons` is TEXT, not jsonb. `jsonb_typeof(buttons)` fails. Export to a file, then `json.loads`.

# Live Venary ticket-panel change workflow

Use for bounded changes to the in-house Venary Discord ticket panel stored in `venary_beta.discord_ticket_panels`. This is for the internal Venary bot, not Discord Panel SaaS.

## Evidence-gated sequence

1. **Classify as R3.** A live database mutation is production state; republishing the panel is an external Discord write. Keep database acceptance and Discord effect authority separate. The owner's explicit request may pin both effects when the requested outcome clearly includes visibility, but record that authority in the session pin.
2. **Inspect one target row.** Confirm the panel id/name, enabled state, channel id, message id, and current `buttons` JSON. Avoid broad `SELECT *` output if unrelated fields could contain sensitive data. Use peer-auth Postgres (`runuser -u postgres -- psql -d venary_beta`) rather than application-password authentication.
3. **Build a rollback artifact before mutation.** Save the complete pre-change array and metadata in a dated backup directory. Construct the candidate by appending or editing only the requested button. Do not reorder or silently alter existing buttons.
4. **Validate the candidate.** Match the storage normalizer in `server/modules/discord/index.js`: maximum 25 buttons; label ≤80; emoji ≤32; color in `primary|secondary|success|danger`; up to 5 fields; form label ≤45; placeholder ≤100; min/max 0–4000. Keep JSON form entries bounded and Discord-valid.
5. **Pin the candidate.** Store a risk preflight and session pin. Hash the pin using the canonical algorithm: remove only the top-level `pin_digest`, `json.dumps(..., sort_keys=True, separators=(',', ':'))`, UTF-8 encode, and SHA-256. Preserve the exact digest in every worker/verifier brief. A typo in a verifier-supplied expected digest is a verifier-input defect: correct the brief and rerun Sol; do not mutate the candidate or treat the stale verdict as binding.
6. **Apply narrowly.** Update only `discord_ticket_panels.buttons` for the pinned panel id through peer-auth Postgres. A `psql` file with `\set` + backtick command reading a prepared JSON artifact avoids fragile shell quoting for emoji, apostrophes, and nested JSON.
7. **Read back exact equality.** Query the same row with CSV framing or another delimiter-safe format; JSON-parse the returned `buttons`; require one row, enabled state as expected, exact candidate equality, unchanged pre-existing entries, and the intended new button schema.
8. **Independently verify.** Use a separate read-only Routera Sol execution. Sol must inspect the pin digest, candidate structure, live row, source runtime path, button cap/indexing, scoped git diff, backups, and any existing publish metadata. Sol must not call publish or send endpoints and must not read secrets.
9. **Republish only after acceptance.** Call `POST /api/admin/discord/ticket-panels/:id/publish` using the PAT path from `venary-admin-api`; keep the PAT in-process and never print it. Expect a structured HTTP 200 result. The publish implementation first tries to fetch/edit the stored message; if that fails, it sends a new message and updates `message_id`. Record which outcome is evidenced.
10. **Post-effect verification.** Re-read panel id, channel id, message id, enabled state, and button count. HTTP 200 proves the route returned success, not that a human can see the message. If no Discord message fetch/read-back tool is available, report visibility as externally unverified rather than inventing it.

## Required report

- Disposition: accepted/blocked/rejected.
- Candidate: panel id, before/after counts, new button label, exact pin digest.
- Evidence: backup path, live read-back result, Sol verdict, publish status and HTTP code.
- Changed paths: database target and local evidence files only.
- Runtime: restart required or not; for button JSON changes, no restart is required because ticket interaction/panel rendering reads the row at interaction/publish time.
- Residual risk: distinguish database acceptance, external publish result, and actual Discord visibility.

## Category change is not a channel move

`category_id` (panel default or per-button override) is applied only when a ticket channel is created. Updating the stored category does not relocate existing ticket channels. IF the owner wants current open tickets under the new category, THEN PATCH those channels' `parent_id` as a separate Discord write, read back every parent, and leave the panel publish channel in place unless the owner named it. Do not republish for a category-only change.

`PUT /api/admin/discord/ticket-panels/:id` MUST merge omitted fields. The Tickets editor does not send `buttons`; a full-replace PUT would wipe the stored array. Omit or `null` `buttons` keeps the existing TEXT JSON. Session IDs and editor/deploy notes: `references/ticket-panel-category-and-editor.md`.

## Common pitfalls

- Database mutation without republishing leaves the visible Discord panel stale.
- Treating an HTTP 200 publish response as message-visibility proof.
- Using a broad query or raw config read that leaks credentials or ticket contents.
- Passing JSON inline through shell quoting; use a prepared artifact plus peer-auth `psql`.
- Replacing the panel array wholesale without proving all prior entries are unchanged.
- Rerunning a rejected verifier result after a corrected brief without stating why the earlier rejection was invalid; preserve the original result as a stale-input finding and record the corrected independent verdict.
- Calling `systemctl restart venary` for a DB-only panel change; it is unnecessary and adds availability risk.
- Assuming a category_id write moves existing ticket channels; it only affects new creates.
- Sending a full-replace PUT from the Tickets editor without `buttons`; that wipes the live button array unless the handler merges omitted fields.
- Querying `buttons` as jsonb (`jsonb_typeof`); the column is TEXT.
- Using stale admin roots (`/var/www/VenaryAdminMUI`, `betaadmin`); live source is `VenaryService/admin-mui` and nginx root is `admin-mui/dist`.

# Ticket webhook deployment and complete-feature SOL advisory

Use this reference when deploying a Venary Discord ticket candidate that adds webhook identity delivery, live synchronization, realtime admin updates, encrypted webhook storage, leases, or reconciliation, and the owner asks for a SOL review of what already exists and what should be added.

## Validated deployment sequence

1. Bind the exact accepted candidate pin and independent verdict immediately before mutation. Recompute every scoped source hash; reject a moving or mismatched tree.
2. Inspect the live unit and topology. If the unit runs from `/var/www/VenaryService` directly, treat it as a dirty editable runtime tree and preserve the prior deployed lineage separately. Do not present a post-edit copy as the old rollback source.
3. Create a fresh PostgreSQL custom-format backup without printing the connection value. Verify it with `pg_restore --list`. Preserve a prior backend release archive and a prior static archive as rollback handles.
4. Build the admin frontend in an isolated copy. Never run a build that writes directly into the nginx-served `admin-mui/dist`; the build itself is a public effect and can destroy the prior static rollback point.
5. Hash the isolated artifact, atomically swap only the static root on the same filesystem, and read back every staged file hash. Preserve the pre-swap directory.
6. Restart the service only after the static swap and rollback artifacts are verified. Migrations apply through the canonical boot runner; verify the migration ledger, target tables/columns, service PID/start time, active/running state, zero restarts, current-window startup logs, and `nginx -t`.
7. Verify the public edge, not only local files: fetch the homepage, parse candidate JS/CSS assets, fetch each exact asset with `curl --compressed`, and compare public bytes/SHA-256 to the active local files. Verify the unauthenticated ticket route returns its expected 401.
8. Verify Discord without synthetic customer messages. A bounded REST-only bot probe is preferable to opening a second gateway session: read `/users/@me`, guild roles/member/channels, compute `Manage Webhooks` from role/channel overwrites, and report counts only. Keep tokens in-process and never print them.
9. When startup provisions webhooks, read the database rows without exposing ciphertext and compare each stored webhook ID against `GET /channels/:id/webhooks`. Verify channel match, bot ownership, expected name, non-empty encrypted ciphertext, and no surplus same-name bot-owned webhooks. This is provisioning proof, not proof that an authenticated admin reply rendered correctly.
10. Run final database integrity checks: ledger count, non-null/distinct Discord IDs, duplicate-ID groups, message statuses, webhook rows, lease rows, and active-channel count. Record all handles in a deployment record. Keep admin send, customer open/reply/close, lifecycle, and customer realtime user paths explicitly unverified unless exercised with an authorized disposable/test identity.

## Complete ticket-feature review before SOL

After the owner-authorized deployment and parent verification, inventory the complete existing surface before dispatching SOL. Include the Discord panel/buttons/forms/routing/channel permissions/opening snapshot/claim/close/reopen/transcript/delete/recreate paths; gateway capture/startup backfill/periodic reconciliation/manual sync/idempotency/unknown delivery; admin API permissions and routes; encrypted webhook identity/leases/fencing; Socket.IO authorization/fan-out; public Venary ownership-scoped API; Velt MCP ticket tools; admin UI; migrations/indexes/audit/rate limits/retention/observability/backup implications.

Freeze a review packet with:

- exact candidate/deployment identity;
- every relevant source file, including site API, MCP tools, bot wrapper, realtime, admin UI/types, and all ticket migrations;
- parent feature inventory;
- redacted live evidence: service state, migration probe, DB integrity, public asset verification, Discord permission probe, and webhook read probe;
- explicit effect boundaries: no token values, no synthetic messages, no extra production writes.

Ask exact read-only `openai/gpt-5.6-sol` through `routera_codex` to classify every area as `IMPLEMENTED`, `PARTIAL`, `MISSING`, or `RUNTIME_UNVERIFIED`. Require ranked P0-P3 recommendations with category, rationale, dependencies, and a `required_for_current_delivery` flag. Require explicit separation of correctness/security blockers, product improvements, and missing runtime proof. A static acceptance verdict is not a feature-completeness review.

## Lessons from the validated review

- A service being active, source being present, a public HTTP 200, or a static test passing is not proof of a real admin/customer user path.
- Provisioning all bot-owned webhooks and verifying encrypted storage does not prove an admin message displayed the correct profile name/avatar; keep that gate separate.
- Current admin realtime does not imply customer realtime. Check room authorization and event consumers for both audiences.
- A ticket list capped at 100 with client-side filtering is not search/pagination. Inspect both server query contracts and UI behavior.
- Filesystem transcripts and Discord-hosted attachment URLs are not durable transcript/attachment retention or restore proof.
- Partial-effect rows without an operator-visible reconciliation queue are operationally stranded even when the backend records reconciliation state.
- Close controls need an explicit opener/staff authorization policy; channel access alone may be too broad.
- Unknown-delivery matching needs duplicate/ambiguity handling, and pending/unknown states need durable health visibility and alerting.
- Do not inject synthetic customer messages merely to prove delivery. Use an explicitly authorized disposable ticket/channel and identity, or label the live user-path gate unverified.

Keep deployment records, review packets, and SOL output paths in the deployment evidence directory; do not copy credential values or customer ticket contents into the skill reference.

# Ticket webhook identity, live delivery, and reconciliation

Use this reference when adding live admin replies to Venary Discord tickets.

## Contract

- The Discord bot owns one webhook per numbered ticket channel. Admin replies must use `WebhookClient`, never silently fall back to the default bot identity.
- Webhook username is the authenticated admin's sanitized display name; resolve the site avatar first, then a trusted Discord avatar URL if available, then `https://vonix.network/assets/vonix-logo.png`.
- Store only an encrypted webhook token at rest. AES-256-GCM with a random 96-bit IV and authentication tag is appropriate; derive the key from an existing protected service secret and never project/decode it into API, Socket.IO, or logs.
- Gateway messages from the owned webhook are not ordinary inbound rows, but they must be usable to reconcile an ambiguous admin delivery.

## Backend shape

1. Add a migration for `discord_ticket_webhooks` keyed by `ticket_id`, with unique `channel_id`/`webhook_id` and an encrypted token column.
2. Add a durable per-ticket operation lease table. Use separate operation values for `delivery` and `webhook`; acquire with an atomic `INSERT ... ON CONFLICT ... WHERE lease_until < now RETURNING`, release only with the owner token, and give leases a bounded expiry.
3. Put the entire webhook inspect → create/reuse → encrypted upsert path under the webhook lease. The upsert itself must be fenced by `owner_token` and an unexpired lease in both the insert and conflict-update paths. A stale owner must not overwrite a recovered winner.
4. After a winner is stored, remove only surplus same-name webhooks owned by the configured bot. If a stale owner created a webhook but lost its lease, check for the stored winner and active successor lease before deleting; defer cleanup while another owner is active.
5. Put the complete outbound delivery lifecycle under the delivery lease. In the reservation transaction, lock the ticket row on PostgreSQL, convert expired `pending` rows to `unknown`, reject fresh pending rows, and reject any existing unknown admin row.
6. Persist `unknown` for ambiguous network outcomes. Do not mark an ambiguous send `failed`, and do not allow another server request to send until reconciliation proves the outcome.
7. Reconcile unknown rows against owned-webhook messages using webhook ID, exact content, author name when present, and a bounded timestamp window. Resolve from both `messageCreate` and historical/recent Sync. Update the original row with the Discord message ID; do not insert a second copy.
8. Emit persisted row transitions to an authorized admin Socket.IO room only. Join the room only after checking the existing `discord.read` permission. The dashboard should invalidate the selected ticket and list on the event, while retaining polling/reconciliation as a recovery path.

## Verification gates

- Unit-test identity sanitization, avatar fallback, no-mention payloads, AES-GCM round trip/tamper rejection, correlation matching, lease contention/expiry, and fenced upsert denial for stale owners.
- Run full tests, admin production build, scoped lint, syntax/module-load checks, and `git diff --check`.
- Review the exact immutable candidate source hashes with an independent read-only verifier. A worker summary or route probe is not acceptance; incomplete review output is no verdict.
- Verify live only after explicit owner effect authority: migration application, service restart, webhook creation/reuse count, no plaintext token in DB/API/logs, a real admin reply in a disposable/authorized ticket, Socket.IO/dashboard receipt, and Discord-vs-ledger reconciliation.

## Pitfalls learned

- Process-local in-flight maps do not protect a second service process or a restart. Use a database lease and fence the write, not just an in-memory map.
- A lease without an expiry recovery path turns a crashed process into a permanent block; expiry must produce `unknown`/reconcile-required, not an automatic retry.
- A webhook create can succeed before DB storage fails. Clean up only a webhook created by this operation, and do not delete a webhook that a successor has already stored or is actively provisioning.
- `WebhookClient.send` errors may contain request details; persist/log stable code/status summaries, never raw webhook errors.
- A clean test/build result does not authorize deployment. On a dirty live tree, enumerate inherited changes and preserve a rollback packet; obtain owner approval for the exact pinned delta before restart or migration.

# Voice attendance: who was in a VC, and what the evidence can prove

Answers "who joined me in voice while I was away" / "was anyone in that channel".
The hard rule: **Venary persists voice as XP state, not as a join log.** Everything
below reconstructs attendance from that state, and the report must carry the
reconstruction's limits.

## Step 0 — is there a real log at all?

`server/modules/discord/logging.js` advertises five categories
(`messages`, `members`, `voice`, `server`, `joins`) and registers
`voiceStateUpdate` with join/leave/move embeds. None of it fires unless
`discord_log_config` has a row:

```sql
SELECT count(*) FROM discord_log_config;                       -- 0 = nothing was ever posted
SELECT category, channel_id, enabled FROM discord_log_config;   -- else: which channel, and is it on
```

`send()` returns immediately when `!cfg?.enabled || !cfg.channel_id`, so an empty
table means the feature is **unconfigured**, not broken. Enablement path (a live
config effect requiring separate authority): insert/update the `voice` row via
`PUT /api/admin/discord/logging/:category` or an equivalent narrow write, plus
`loggingMod.reloadConfig()` or a `venary.service` restart. Only a row plus that
reload makes future events appear.

Also confirm the search did not silently fail: querying the audit log and the log
channels and finding nothing is only meaningful once you have proven the table is
empty. Report both facts.

## Step 1 — what Discord itself will and will not tell you

Audit log action types that touch voice:

| Type | Name | What it means |
|---|---|---|
| 26 | `MEMBER_MOVE` | a moderator/bot moved one member (`options.member_id`, `options.channel_id`) |
| 27 | `MEMBER_DISCONNECT` | a moderator/bot disconnected one member |
| 72 | `MEMBER_VOICE_MOVE` | mass move |
| 73 | `MEMBER_VOICE_DISCONNECT` | mass disconnect |

A member joining or leaving a channel **on their own produces no entry**. Do not
present audit-log silence as evidence of absence. What it *is* good for: proving a
bot moved someone (for example a TempVoice `createTempChannel` →
`member.voice.setChannel`), which fixes the start time of that member's session and
identifies the room owner.

## Step 2 — current occupancy (live, read-only)

Run `scripts/voice_occupancy_probe.py <guild_id>`. It opens a short-lived gateway
connection with `guilds` + `voice_states` intents, waits for `GUILD_CREATE` to settle,
prints occupied channels with member ids/names/bot flags, and closes. No messages, no
voice join, no writes. Use it to answer "is anyone in there right now" and to confirm
a room is still alive before describing it as closed.

## Step 3 — reconstruct historical sessions from `discord_levels`

`leveling.js` `onVoiceState`:

- join (`!wasIn && nowIn`) → records `voiceJoinedAt[userId] = Date.now()` in memory
- leave (`wasIn && !nowIn`) → `seconds = now - joinedAt`; if `>= 60` it awards
  `floor(seconds / 60) * voice_xp_per_min` (default 5) and runs
  `UPDATE discord_levels SET voice_seconds = voice_seconds + ?, updated_at = now`
- channel switch → flushes the old channel like a leave, then restarts the timer

So one row-update per voice *departure* (or switch), and `voice_seconds` is a
durable total. In-memory `voiceJoinedAt` means a service restart mid-session loses
that segment — sessions spanning a restart under-report.

```sql
SELECT user_id, username, xp, voice_seconds, updated_at, last_message_at
FROM discord_levels
WHERE updated_at >= '<window start>'
ORDER BY updated_at;
```

Then per candidate:

- `joined ≈ updated_at - voice_seconds` only if that was their first/last segment; for
  a returning member use `updated_at - (voice_seconds_delta)`. When `voice_seconds`
  was previously 0 or small, the whole value is that session.
- Cross-check the XP delta: a pure voice flush satisfies
  `xp_delta == floor(voice_seconds/60) * voice_xp_per_min`. If the recorded XP matches
  that formula exactly, there was no message XP mixed into the write.

## Step 4 — the exclusion rule that makes the answer honest

Message XP writes the same `discord_levels` row (`last_message_at` and `updated_at`),
so **a row update alone is not a voice session**. For each candidate, pull their
messages in the window and compare:

- `updated_at` equal to a message timestamp at second resolution → message write.
- has messages in the window and XP grew by more than the voice formula → mixed;
  cannot attribute without the channel.
- **zero messages in the window** and `updated_at` equal to a plausible leave
  moment and XP matching the formula → voice flush. This is the strong signal.

Message rows live in every text channel; scan `type` 0 and 5 channels with
`GET /channels/:id/messages?limit=100` (paginate with `before`) and filter by author
id before looking at content. Do not read DM channels and do not persist content.

## Step 5 — pinning sessions to a specific room (TempVoice only)

For a join-to-create room, `discord_tempvoice_channels` holds one row per live room
(`channel_id`, `guild_id`, `owner_user_id`, `name`, `created_at`, `panel_message_id`),
and `data/logs/combined-<date>.log` has `tempvoice_created`,
`tempvoice_room_interface_sent`, and `tempvoice_reconcile_done` with timestamps and
ids. `discord_tempvoice_acl` / `discord_tempvoice_operators` are empty for a room
whose owner never invited or promoted anyone — treat that as "private room, no
co-owners", not as missing instrumentation.

The room's own text channel contains only the control panel embed from the bot; it is
**not** a transcript of who spoke in voice. Never imply voice content was recorded.

## Reporting shape

- Lead with the direct answer (names + local-time join/leave), then the one-paragraph
  method, then the caveats.
- Convert to the owner's timezone explicitly; keep the raw UTC in the working notes.
- Name the gap: which logging category is unconfigured, and what one config row would
  make this answer instant next time — offered as a separate effect, not performed.
- Mark derived times as derived ("joined ≈", "span"), and say when two candidates
  could belong to different channels because only one TempVoice room is tracked.

## Pitfalls

1. Snowflake columns in this schema are `TEXT`: `WHERE channel_id = '1571…'`. A bare
   integer gives `operator does not exist: text = bigint`, which reads like a schema
   problem and burns turns; `\d <table>` (or
   `information_schema.columns`) settles the column type in one call.
2. Quoting through `ssh ... '...'` collapses nested quotes. Pipe a heredoc instead:
   `ssh host 'bash -s' <<'REMOTE' … REMOTE`, and define a `Q()` helper that runs
   `sudo -u postgres psql -d "$DB" -At -c "$1"`.
3. `-At` (unaligned, tuples-only) keeps DB output compact; `-c "\d table"` output is
   pipe-delimited and fine to read directly.
4. The DB name is not stable across hosts — enumerate `pg_database` first instead of
   carrying a remembered name forward.
5. A `MEMBER_MOVE` entry whose `options.member_id` is a real member is the tempvoice
   bot moving a room owner in; the same `action_type` with a bot `user_id` and no
   `member_id` is a bulk/mod action. Read `options` before concluding who moved whom.
6. Voice XP only accrues for stays `>= 60` seconds; a sub-minute in-and-out leaves a
   timestamp update with **no** `voice_seconds` change. Absence of `voice_seconds`
   growth therefore means "no qualifying stay", not "never connected".

# check-bot-schema.py

```python
#!/usr/bin/env python3
"""Verify that every column named in the bot's SQL actually exists on its table.

A wrong column NAME fails at runtime, not at compile time, and the caller usually
renders it as a misleading domain error -- a missing `color` column surfaced to
the user as `panel_not_found`, because the panel SELECT failed and the handler
read the driver error as "no such row".

This is the companion to check-bot-types.py:
  check-bot-types.py   -> is the column's TYPE what the Rust read expects?
  check-bot-schema.py  -> does the column NAME exist at all?

Run on a host that can reach the bot database as a superuser (the queries use
information_schema only -- it never reads row data).

    python3 check-bot-schema.py [path/to/crates/bot/src] [dbname]

Exits non-zero and names each missing column, so it can gate a deploy.
"""

import re
import subprocess
import sys
import pathlib

DEFAULT_SRC = "crates/bot/src"
DEFAULT_DB = "vonix_bot"

# SQL statement starts worth scanning. Kept narrow so a prose string that merely
# contains the word "select" is not mistaken for a query.
STATEMENT = re.compile(
    r'"\s*(SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b', re.I
)

SQL_KEYWORDS = {
    "select", "from", "where", "and", "or", "not", "null", "is", "in",
    "as", "on", "join", "left", "right", "inner", "outer", "group", "order",
    "by", "limit", "offset", "desc", "asc", "distinct", "having", "union",
    "all", "case", "when", "then", "else", "end", "insert", "into", "values",
    "update", "set", "delete", "returning", "conflict", "do", "nothing",
    "excluded", "coalesce", "nullif", "greatest", "least", "count", "sum",
    "max", "min", "avg", "now", "interval", "date_trunc", "to_char", "extract",
    "epoch", "cast", "int", "bigint", "text", "boolean", "numeric", "true",
    "false", "exists", "with", "over", "partition", "row_number", "public",
}


def load_schema(db: str) -> dict:
    sql = (
        "SELECT table_name || '|' || column_name "
        "FROM information_schema.columns WHERE table_schema='public'"
    )
    out = subprocess.run(
        ["sudo", "-u", "postgres", "psql", "-d", db, "-At", "-c", sql],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if out.returncode != 0:
        print(f"psql failed: {out.stderr[:300]}", file=sys.stderr)
        sys.exit(2)
    cols: dict[str, set] = {}
    for line in out.stdout.splitlines():
        if "|" in line:
            table, column = line.split("|", 1)
            cols.setdefault(table, set()).add(column)
    if not cols:
        print("REFUSED: no tables found -- wrong database?", file=sys.stderr)
        sys.exit(2)
    return cols


def sql_literals(src: str):
    """Yield string literals that begin a SQL statement."""
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src, re.S):
        body = m.group(1)
        if STATEMENT.match('"' + body):
            yield body


def check_file(path: pathlib.Path, cols: dict) -> list:
    problems = []
    text = path.read_text()

    for sql in sql_literals(text):
        # Which of our real tables does this statement touch?
        tables = [
            t
            for t in re.findall(
                r"\b(?:FROM|INTO|UPDATE)\s+(?:public\.)?([a-z_][a-z0-9_]*)", sql, re.I
            )
            if t in cols
        ]
        if not tables:
            continue

        known = set()
        for t in tables:
            known |= cols[t]

        # Verify the SELECT list and the INSERT column list -- the two places an
        # invented name actually lands.
        targets = []

        sel = re.match(r"\s*SELECT\s+(.*?)\s+FROM\s", sql, re.S | re.I)
        if sel:
            targets.append(sel.group(1))

        ins = re.search(r"INSERT\s+INTO\s+[a-z_.]+\s*\(([^)]*)\)", sql, re.I | re.S)
        if ins:
            targets.append(ins.group(1))

        for body in targets:
            for ident in re.findall(r"(?<![\w.'])([a-z_][a-z0-9_]*)(?![\w(])", body.lower()):
                if ident in SQL_KEYWORDS or len(ident) < 3:
                    continue
                if ident in known:
                    continue
                # Aliases defined in the same list are legitimate.
                if re.search(rf"\bAS\s+{re.escape(ident)}\b", sql, re.I):
                    continue
                problems.append((path.name, ident, ",".join(tables)))

    return problems


def main() -> int:
    src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC)
    db = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DB

    if not src.is_dir():
        print(f"REFUSED: source dir not found: {src}", file=sys.stderr)
        return 2

    cols = load_schema(db)
    print(f"loaded {len(cols)} tables from {db}")

    files = sorted(list(src.glob("*.rs")) + list(src.glob("bin/*.rs")))
    if not files:
        print(f"REFUSED: no .rs files under {src}", file=sys.stderr)
        return 2

    problems = []
    for f in files:
        problems.extend(check_file(f, cols))

    print(f"scanned {len(files)} source files")
    print()

    if problems:
        for name, ident, tables in problems:
            print(f"  {name}: column '{ident}' not in {tables}")
        print()
        print(f"{len(problems)} unknown column reference(s)")
        print("Each one fails at runtime with a driver message that the caller")
        print("will probably render as a misleading domain error.")
        return 1

    print("no unknown column references found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# check-bot-types.py

```python
#!/usr/bin/env python3
"""Compare every column the bot reads against its real SQL type.

tokio-postgres decodes by EXACT type: bool from an integer column, or i64 from an
int4 column, is a PANIC at "error deserializing column N" -- not a conversion.
Inside a handler that panic kills the whole process, which then looks like an
intermittently dead surface rather than a type bug.

Run against the live database before every deploy. Extend READS whenever a query
is added: the check is only as good as its list.

Exit 1 on any mismatch, so it can gate a deploy script.
"""
import subprocess
import sys

# (table, column, what the code reads it as)
READS = [
    ("discord_starboard_config", "enabled", "bool"),
    ("discord_starboard_config", "threshold", "i64"),
    ("discord_starboard_config", "bot_messages_allowed", "bool"),
    ("discord_levels", "xp", "i64"),
    ("discord_levels", "level", "i64"),
    ("discord_custom_commands", "is_embed", "bool"),
    ("discord_event_messages", "enabled", "bool"),
    ("discord_event_messages", "is_embed", "bool"),
    ("discord_event_messages", "dm_user", "bool"),
    ("discord_scheduled_messages", "is_embed", "bool"),
    ("discord_cases", "revoked", "i32"),
    ("discord_cases", "case_no", "i64"),
    ("discord_role_menus", "id", "i64"),
    ("discord_ticket_panels", "id", "i64"),
    ("discord_tickets", "ticket_no", "i64"),
    ("mc_player_minutes", "minute_ts", "text"),
]

DB = "vonix_bot"

SQL = """
SELECT table_name || '|' || column_name || '|' || data_type
FROM information_schema.columns
WHERE table_schema = 'public'
"""

# What each Rust target can actually decode. STRICT only: a bigint CAN be
# narrowed to i32 in some paths, but an integer can never be widened to i64, and
# that asymmetry is the whole bug.
STRICT = {
    "bool": {"boolean"},
    "i32": {"integer", "smallint"},
    "i64": {"bigint"},
    "text": {"text", "character varying"},
}


def main() -> int:
    out = subprocess.run(
        ["sudo", "-u", "postgres", "psql", "-d", DB, "-At", "-c", SQL],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if out.returncode != 0:
        print("psql failed:", out.stderr[:300], file=sys.stderr)
        return 1

    types = {}
    for line in out.stdout.splitlines():
        parts = line.split("|")
        if len(parts) == 3:
            types[(parts[0], parts[1])] = parts[2]

    bad = 0
    print(f"{'table.column':52s} {'sql type':10s} {'read as':8s} verdict")
    for table, col, read_as in READS:
        sql_type = types.get((table, col))
        if sql_type is None:
            print(f"{table + '.' + col:52s} {'MISSING':10s} {read_as:8s} SKIP")
            continue
        ok = sql_type in STRICT.get(read_as, set())
        if not ok:
            bad += 1
        print(
            f"{table + '.' + col:52s} {sql_type:10s} {read_as:8s} "
            + ("ok" if ok else "MISMATCH")
        )

    print()
    if bad:
        print(f"{bad} MISMATCH(ES) -- each one is a runtime panic waiting to fire")
        return 1
    print("all reads match their column types")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# csp_capability_probe.py

```python
#!/usr/bin/env python3
"""Measure what a strict CSP actually permits, instead of assuming.

Serves a probe page behind a given Content-Security-Policy and reports, per
mechanism, the computed colour that actually applied. The distinction that
matters most: `style=""` attributes are gated by style-src, but CSSOM writes
(`el.style.x = y`) and `setAttribute('style', ...)` are NOT — so a component
whose dynamic styling goes through the CSSOM needs no rewriting.

Usage:
    python3 csp_capability_probe.py                 # production policy
    python3 csp_capability_probe.py --port 8892

Then drive it with any headless browser:
    navigate http://127.0.0.1:<port>/ and read
    getComputedStyle(document.getElementById('<id>')).color

The page sets window.__probeResult itself when a browser has run the JS.
"""
from __future__ import annotations

import argparse
import http.server
import socketserver
import textwrap

PRODUCTION_CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; "
    "script-src 'self'; connect-src 'self'; font-src 'self'; "
    "form-action 'self'; frame-ancestors 'none'; base-uri 'none'; "
    "object-src 'none'"
)

PAGE = textwrap.dedent(
    """\
    <!doctype html>
    <html lang="en">
    <head>
    <meta charset="utf-8">
    <title>CSP capability probe</title>
    <style>
      /* external-vs-inline: this block is only honoured when 'unsafe-inline'
         is present or a nonce/hash matches. */
      #inline_style_el { color: rgb(1, 2, 3); }
    </style>
    </head>
    <body>
    <div id="inline_style_el">styled by an inline style element</div>
    <div id="style_attr" style="color: rgb(4, 5, 6);">styled by a style attribute</div>
    <div id="innerhtml_host"></div>
    <div id="cssom">styled by el.style (CSSOM)</div>
    <div id="setattr">styled by setAttribute('style')</div>
    <script src="/probe.js"></script>
    </body>
    </html>
    """
)

PROBE_JS = textwrap.dedent(
    """\
    // Style attribute injected through innerHTML — gated by style-src.
    document.getElementById('innerhtml_host').innerHTML =
      '<span id="innerhtml" style="color: rgb(7, 8, 9);">via innerHTML</span>';

    // CSSOM property write — NOT gated by style-src.
    document.getElementById('cssom').style.color = 'rgb(10, 11, 12)';

    // setAttribute('style') — also not gated.
    document.getElementById('setattr').setAttribute('style', 'color: rgb(13, 14, 15);');

    window.__probeResult = {
      inline_style_element: getComputedStyle(document.getElementById('inline_style_el')).color,
      style_attribute:      getComputedStyle(document.getElementById('style_attr')).color,
      innerhtml_style_attr: getComputedStyle(document.getElementById('innerhtml')).color,
      cssom_el_style:       getComputedStyle(document.getElementById('cssom')).color,
      setattr_style:        getComputedStyle(document.getElementById('setattr')).color
    };
    """
)

# Each expected value if the mechanism is PERMITTED.
EXPECTED = {
    "inline_style_element": "rgb(1, 2, 3)",
    "style_attribute": "rgb(4, 5, 6)",
    "innerhtml_style_attr": "rgb(7, 8, 9)",
    "cssom_el_style": "rgb(10, 11, 12)",
    "setattr_style": "rgb(13, 14, 15)",
}


def make_handler(csp: str):
    class H(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                body = PAGE.encode()
                ctype = "text/html; charset=utf-8"
            elif path == "/probe.js":
                body = PROBE_JS.encode()
                ctype = "application/javascript; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def end_headers(self):
            self.send_header("Content-Security-Policy", csp)
            super().end_headers()

        def log_message(self, *a):
            pass

    return H


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8892)
    ap.add_argument("--csp", default=PRODUCTION_CSP)
    args = ap.parse_args()

    socketserver.TCPServer.allow_reuse_address = True
    print(f"probe: http://127.0.0.1:{args.port}/")
    print("policy:", args.csp)
    print()
    print("Permitted mechanisms (expected if allowed):")
    for k, v in EXPECTED.items():
        print(f"  {k:24s} {v}")
    print()
    print("Read window.__probeResult in a headless browser, then compare:")
    print("  value == expected            -> permitted")
    print("  value == rgb(0, 0, 0)        -> blocked (style did not apply)")
    print()
    with socketserver.TCPServer(("127.0.0.1", args.port), make_handler(args.csp)) as s:
        s.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# probe-discord-path.py

```python
#!/usr/bin/env python3
"""Probe the Discord outbound path the way the SERVICE sees it.

Run this ON the host as the bot's user BEFORE suspecting your own code. If every
step here passes, the fault is in your handler, not in the credential, the
permissions, or Discord. If one step fails, it names the cause.

Steps: read token -> verify identity -> fetch channel -> post -> DELETE the post.

The delete matters: a probe message left in a member's ticket channel is itself a
defect. Always clean up.

Usage:
    probe-discord-path.py <channel_id>

Exit codes: 0 all steps passed, 1 a step failed (message names which).
"""
import json
import sys
import urllib.error
import urllib.request

ENV_PATHS = ["/etc/vonix-bot.env", "/etc/default/vonix-bot"]
API = "https://discord.com/api/v10"
# Discord returns a bare 403 for requests without a User-Agent, which looks
# exactly like a revoked token. Always send one.
UA = "DiscordBot (https://vonix.network, 1.0)"


def load_token():
    for path in ENV_PATHS:
        try:
            for line in open(path):
                if line.startswith("DISCORD_BOT_TOKEN="):
                    return line.split("=", 1)[1].strip()
        except FileNotFoundError:
            continue
    raise SystemExit(f"no DISCORD_BOT_TOKEN in any of {ENV_PATHS}")


def call(token, method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        API + path,
        data=data,
        headers={
            "Authorization": "Bot " + token,
            "User-Agent": UA,
            "Content-Type": "application/json",
        },
        method=method,
    )
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    channel_id = sys.argv[1]
    token = load_token()
    print(f"token: {len(token)} chars")

    try:
        me = call(token, "GET", "/users/@me")
        print(f"identity: {me['username']} {me['id']}")

        ch = call(token, "GET", f"/channels/{channel_id}")
        print(f"channel: #{ch.get('name')} type={ch.get('type')} guild={ch.get('guild_id')}")

        msg = call(token, "POST", f"/channels/{channel_id}/messages",
                   {"content": "Vonix path probe - deleting"})
        print(f"posted: {msg['id']}")

        call(token, "DELETE", f"/channels/{channel_id}/messages/{msg['id']}")
        print("deleted: probe removed")
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        print(f"FAILED HTTP {e.code}: {body}")
        return 1

    print("ALL STEPS PASSED - fault is in the application handler")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

# send_embed_venary_verified.py

```python
#!/usr/bin/env python3
"""Venary-bot native Discord embed sender with target verification and exact read-back.

Same contract as the Hermes-credential sender in the `discord-direct-embed-send` skill, but the
credential is the in-house Venary bot token held by venary.service:

    /var/www/VenaryService/data/config.json -> discord.botToken

Use this when the target guild is served by the Venary bot application (1397443792361099396)
rather than by the Hermes bot. A bot that is not a member of the target guild cannot post there,
so pick the credential by which bot serves the guild.

Token is read in-process and never printed, logged, or written to evidence. Fixed base URL and
fixed routes only. A POST is not completion: the message is re-GET and compared field by field.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://discord.com/api/v10"
CONFIG_PATH = Path("/var/www/VenaryService/data/config.json")


# --- multi-embed support (applied) ---
def stop(message: str) -> None:
    raise SystemExit(f"BLOCKED: {message}")


def token() -> str:
    try:
        mode = stat.S_IMODE(CONFIG_PATH.stat().st_mode)
        if mode & 0o077:
            stop("credential store permissions are too broad")
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        stop("credential store unavailable")
    value = str(cfg.get("discord", {}).get("botToken", "")).strip()
    if not value or value.startswith("${"):
        stop("Discord bot token unavailable")
    return value


def request(method: str, route: str, bearer: str, body: dict | None = None) -> dict | list:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {
        "Authorization": f"Bot {bearer}",
        "Accept": "application/json",
        "User-Agent": "Vonix-Oro-Discord-Embed-Sender/1.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{API}{route}", data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=30) as response:
            return json.loads(response.read(1_100_000).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"DISCORD_HTTP_ERROR status={exc.code} route={route}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise SystemExit(f"DISCORD_NETWORK_OR_RESPONSE_ERROR route={route}") from None


def candidate(path: Path) -> tuple[dict, str]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        stop("candidate unreadable")
    if isinstance(value, list):
        # Multi-embed candidate: validate each embed, hash the whole list.
        if not value:
            stop("candidate array is empty")
        if len(value) > 10:
            stop("candidate exceeds Discord's 10-embed limit")
        for index, embed in enumerate(value):
            if not isinstance(embed, dict):
                stop(f"candidate embed {index} is not an object")
            _validate_embed(embed, index)
        canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return value, hashlib.sha256(canonical).hexdigest()
    if not isinstance(value, dict):
        stop("candidate must be a bare embed object or an array of embeds")
    _validate_embed(value, 0)
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return value, hashlib.sha256(canonical).hexdigest()


def _validate_embed(value: dict, index: int = 0) -> None:
    """Bound-check one embed object (title/description/fields/footer totals)."""
    title = value.get("title", "")
    description = value.get("description", "")
    fields = value.get("fields") or []
    footer = value.get("footer") or {}
    if not isinstance(title, str) or not isinstance(description, str) or not isinstance(fields, list):
        stop("candidate text or fields invalid")
    if len(title) > 256 or len(description) > 4096 or len(fields) > 25:
        stop("candidate exceeds Discord bounds")
    total = len(title) + len(description)
    if isinstance(footer, dict):
        footer_text = footer.get("text", "")
        if not isinstance(footer_text, str) or len(footer_text) > 2048:
            stop("footer exceeds Discord bounds")
        total += len(footer_text)
    else:
        stop("footer must be an object")
    for field in fields:
        if not isinstance(field, dict):
            stop("field must be an object")
        name, body = field.get("name", ""), field.get("value", "")
        if not isinstance(name, str) or not isinstance(body, str) or len(name) > 256 or len(body) > 1024:
            stop("field exceeds Discord bounds")
        total += len(name) + len(body)
    if total > 6000:
        stop("candidate exceeds total embed text bound")


def matches_one(candidate_value: dict, actual: dict) -> bool:
    for key, expected in candidate_value.items():
        if key == "fields":
            expected_fields = expected or []
            actual_fields = actual.get("fields") or []
            if len(expected_fields) != len(actual_fields):
                return False
            for left, right in zip(expected_fields, actual_fields):
                for field_key, field_value in left.items():
                    if right.get(field_key) != field_value:
                        return False
        elif actual.get(key) != expected:
            return False
    return True


def matches(candidate_value, actual: dict) -> bool:
    """Accept a bare embed dict or a list; require exact ordered equality."""
    if isinstance(candidate_value, list):
        if not isinstance(actual, list) or len(actual) != len(candidate_value):
            return False
        return all(matches_one(c, a) for c, a in zip(candidate_value, actual))
    return matches_one(candidate_value, actual)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--guild-id", required=True)
    parser.add_argument("--channel-id", required=True)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--expect-bot-id", default="1397443792361099396",
                        help="expected authenticated bot application id")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--expect-duplicate", action="store_true",
                        help="treat ALREADY_PRESENT as success instead of a stop")
    args = parser.parse_args()
    if not args.guild_id.isdigit() or not args.channel_id.isdigit():
        stop("guild and channel IDs must be snowflakes")
    embed, digest = candidate(args.candidate)
    bearer = token()

    channel = request("GET", f"/channels/{args.channel_id}", bearer)
    if not isinstance(channel, dict) or str(channel.get("id")) != args.channel_id:
        stop("target channel identity mismatch")
    if str(channel.get("guild_id")) != args.guild_id:
        stop("target channel guild mismatch")

    me = request("GET", "/users/@me", bearer)
    if not isinstance(me, dict) or not me.get("bot") or not isinstance(me.get("id"), str):
        stop("authenticated principal is not a bot")
    bot_id = me["id"]
    if args.expect_bot_id and bot_id != args.expect_bot_id:
        stop("authenticated bot identity is not the expected application")

    # Prove the sending bot is actually a member of the target guild.
    guilds = request("GET", "/users/@me/guilds", bearer)
    if not isinstance(guilds, list) or args.guild_id not in {str(g.get("id")) for g in guilds if isinstance(g, dict)}:
        stop("sending bot is not a member of the target guild")

    if args.dry_run:
        print(json.dumps({
            "status": "DRY_RUN_OK",
            "guild_id": args.guild_id,
            "channel_id": args.channel_id,
            "channel_name": channel.get("name"),
            "channel_type": channel.get("type"),
            "bot_id": bot_id,
            "bot_username": me.get("username"),
            "candidate_sha256": digest,
            "embed_count": len(embed) if isinstance(embed, list) else 1,
            "embed_text_total": sum(
                len(e.get("title", "")) + len(e.get("description", ""))
                + sum(len(f.get("name", "")) + len(f.get("value", "")) for f in e.get("fields") or [])
                + len((e.get("footer") or {}).get("text", ""))
                for e in (embed if isinstance(embed, list) else [embed])
            ),
            "effects": "NOT_PERFORMED",
        }, ensure_ascii=False, separators=(",", ":")))
        return

    query = urllib.parse.urlencode({"limit": "20"})
    recent = request("GET", f"/channels/{args.channel_id}/messages?{query}", bearer)
    if isinstance(recent, list):
        for message in recent:
            if not isinstance(message, dict) or str(message.get("author", {}).get("id")) != bot_id:
                continue
            embeds = message.get("embeds") or []
            if embeds and matches(embed, embeds):
                message_id = str(message.get("id"))
                result = {
                    "status": "ALREADY_PRESENT",
                    "guild_id": args.guild_id,
                    "channel_id": args.channel_id,
                    "message_id": message_id,
                    "candidate_sha256": digest,
                    "message_url": f"https://discord.com/channels/{args.guild_id}/{args.channel_id}/{message_id}",
                }
                if args.expect_duplicate:
                    print(json.dumps(result, separators=(",", ":")))
                    return
                stop("an identical bot-authored embed already exists in this channel")

    posted = request("POST", f"/channels/{args.channel_id}/messages", bearer, {
        "content": "",
        "embeds": embed if isinstance(embed, list) else [embed],
        "allowed_mentions": {"parse": []},
    })
    if not isinstance(posted, dict):
        stop("POST returned an invalid message object")
    message_id = posted.get("id")
    if not isinstance(message_id, str) or str(posted.get("channel_id")) != args.channel_id or not posted.get("embeds"):
        stop("POST did not return a rendered embed")

    readback = request("GET", f"/channels/{args.channel_id}/messages/{message_id}", bearer)
    embeds = readback.get("embeds") if isinstance(readback, dict) else None
    if (
        not isinstance(readback, dict)
        or str(readback.get("id")) != message_id
        or str(readback.get("channel_id")) != args.channel_id
        or str(readback.get("author", {}).get("id")) != bot_id
        or not embeds
        or not matches(embed, embeds)
    ):
        stop("exact message read-back mismatch")

    print(json.dumps({
        "status": "SENT_AND_VERIFIED",
        "guild_id": args.guild_id,
        "channel_id": args.channel_id,
        "message_id": message_id,
        "candidate_sha256": digest,
        "message_url": f"https://discord.com/channels/{args.guild_id}/{args.channel_id}/{message_id}",
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()
```

# voice_occupancy_probe.py

```python
#!/usr/bin/env python3
"""Read-only live voice occupancy probe for a Discord guild.

Opens a short-lived gateway session with only `guilds` + `voice_states` intents,
lets GUILD_CREATE settle, prints every occupied voice/stage channel with its
members, then disconnects. Sends no messages, joins no voice, writes nothing.

Usage:
    python3 voice_occupancy_probe.py <guild_id> [--env PATH] [--settle SECONDS]

Token resolution: DISCORD_BOT_TOKEN from --env (default: the Hermes profile .env),
falling back to the environment variable of the same name. Only the token
*filename* is ever printed, never the value.
"""
import argparse
import asyncio
import os
import sys

DEFAULT_ENV = os.path.expanduser("~/.hermes/profile/.env")


def load_token(path):
    token = None
    try:
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if line.startswith("DISCORD_BOT_TOKEN="):
                    token = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    except FileNotFoundError:
        pass
    if not token:
        token = os.environ.get("DISCORD_BOT_TOKEN")
    if not token:
        sys.exit("no DISCORD_BOT_TOKEN in %s or environment" % path)
    return token


async def probe(guild_id, token, settle):
    import discord

    intents = discord.Intents.none()
    intents.guilds = True
    intents.voice_states = True

    class Probe(discord.Client):
        async def on_ready(self):
            print("READY as", self.user)
            guild = self.get_guild(guild_id)
            if guild is None:
                print("guild not in cache — is the bot a member?")
                await self.close()
                return
            await asyncio.sleep(settle)  # let GUILD_CREATE voice states arrive
            rows = []
            for ch in guild.voice_channels:
                members = list(ch.members)
                if members:
                    rows.append((ch.id, ch.name,
                                 ch.category.name if ch.category else None, members))
            print("\noccupied voice channels in %s (%d):" % (guild.name, guild.id))
            for ch_id, name, cat, members in rows:
                print("  %s [%s] %s" % (ch_id, cat or "-", name))
                for m in members:
                    print("      %s %s (%s)" % (m.id, m.display_name, "BOT" if m.bot else "user"))
            if not rows:
                print("  none")
            await self.close()

    async with Probe(intents=intents) as client:
        try:
            await asyncio.wait_for(client.start(token), timeout=45)
        except asyncio.TimeoutError:
            print("timeout waiting for READY")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guild_id", type=int)
    ap.add_argument("--env", default=DEFAULT_ENV)
    ap.add_argument("--settle", type=float, default=3.0)
    args = ap.parse_args()
    asyncio.run(probe(args.guild_id, load_token(args.env), args.settle))


if __name__ == "__main__":
    main()
```

# honeypot-warning-embed.json

```json
{
  "title": "⚠️ Do not send messages here",
  "description": "This channel is a **honeypot trap**. It exists to catch compromised accounts and raid bots, which post in every channel they can see — this one included.\n\n**Any message posted here by a human account triggers an automatic softban** (immediate ban + unban with a 24-hour message wipe). There is no warning period and no prompt.",
  "color": 15548997,
  "fields": [
    {
      "name": "🤖 Bots",
      "value": "Bot accounts are ignored by the trap.",
      "inline": true
    },
    {
      "name": "👑 Guild owner",
      "value": "Permanently immune — never actioned.",
      "inline": true
    },
    {
      "name": "🛡️ Staff",
      "value": "**Not** exempt by default. A compromised staff account is exactly what this trap is for, so do not test it here.",
      "inline": false
    },
    {
      "name": "✅ Where to go instead",
      "value": "Use <#REPLACE_WITH_TICKET_OR_SUPPORT_CHANNEL_ID> for support or <#REPLACE_WITH_GENERAL_CHANNEL_ID> for general chat.",
      "inline": false
    }
  ],
  "footer": {
    "text": "Vonix Community · automated security"
  }
}
```

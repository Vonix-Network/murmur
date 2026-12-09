---
name: discord-server-setup-audit
description: Audit a Discord guild setup for missing channels or config.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: discord
---

<!-- provenance: hermes-oro:discord/discord-server-setup-audit sha256:6fe5bfe276110e02; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Discord server setup audit

Use `discord-management` for shared live guild/channel identity resolution and message read-back. This skill owns only read-only guild configuration audits and their report format.

Audit a guild against what a community of its size needs, using the REST API. Evidence-bounded: distinguish "missing" from "not found by my probe".

## Core pitfall: an empty `content` field is not an empty channel

Most Vonix-style channels hold an **embed**, a **component panel**, or an **attachment**, with `content == ""`.
A probe that reads only `m['content']` reports every one of these as empty and produces a false
"channel is a stub" finding. This has already caused one wrong audit report.

Always count a message as present if ANY of these is non-empty: `content`, `embeds`, `components`,
`attachments`. Measured on the live Vonix Community guild: a content-only probe scored `#rules`,
`#open-ticket`, `#get-roles`, `#how-to-apply`, `#honeypot-trap` and 4 more at zero; the real
figures were 1 embed + 1 pinned (6,241 chars) for `#rules` and panel embeds with button
components for the ticket and self-role channels.

## Pitfall: `total_channels` in a grouped channel listing is not the guild channel count

The grouped listing returned `total_channels: 27` for a guild that actually has 36 channels
(own-question artefacts: the count is not the channel count). For a true count, call
`GET /guilds/{id}/channels` and `len()` it.

## Procedure

Token: read the bot token from the running config (`grep -m1 '^DISCORD_BOT_TOKEN=' ~/.hermes/.env`),
write it to a `chmod 600` file under the scratch dir, and reference the file. Never echo it.

1. `GET /guilds/{id}/channels` -> real channel list and true count.
2. `GET /guilds/{id}` -> `system_channel_id`, `system_channel_flags`, `verification_level`,
   `afk_channel_id`, `widget_enabled`, `features`.
3. `GET /guilds/{id}/onboarding` -> `enabled`, `prompts`. `GET /guilds/{id}/welcome-screen`
   (10069 `Unknown Guild Welcome Screen` = never configured).
4. `GET /guilds/{id}/vanity-url` (`50001 Missing Access` = bot lacks Manage Guild, not proof of
   absence) and `GET /guilds/{id}/widget.json` (50004 = disabled).
5. `GET /guilds/{id}/auto-moderation/rules` -> check `exempt_roles` / `exempt_channels` are
   non-empty, or staff get blocked by their own filters.
6. `GET /guilds/{id}/integrations` -> integration-managed roles, and which role the bots wear.
7. Per channel, the embed-aware presence probe above (`limit=50`, count text/embed/attach/comp/pinned
   and total chars).
8. Role hierarchy: OR all role permission integers to get the max-permission role value, then
   compare against the bot's own role positions to find which roles it can actually modify.

## Voice-channel presence is not answerable from this probe set

"Who was in my voice channel while I was away" is an **attendance-history** question, not a
configuration audit. It cannot be answered from guild config, channel message reads, or the
audit log: Discord records only moderator/bot voice actions (`MEMBER_MOVE`, `MEMBER_DISCONNECT`,
mass variants), and a member's own join/leave leaves no entry. Send that class of request to
`venary-discord-bot` skill, in its own reference `voice-attendance-forensics.md`, which
reconstructs sessions from `discord_levels` voice flushes and carries a live occupancy probe. Reporting audit-log
silence as evidence nobody was present is a false negative, not a clean result.

## Reporting rules

- Report a channel as empty ONLY after an embed-aware probe returns nothing. State which probe was used.
- Keep "cannot verify" separate from "missing". Vanity/invite history from third-party indexes
  (disdex.io) is inference, not API evidence; label it as such.
- When a prior claim is contradicted by a screenshot or new evidence, retract it explicitly and
  re-run the check, then re-verify every other finding from the same faulty probe.

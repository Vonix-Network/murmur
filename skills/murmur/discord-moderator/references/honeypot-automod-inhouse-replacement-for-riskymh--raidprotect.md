<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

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

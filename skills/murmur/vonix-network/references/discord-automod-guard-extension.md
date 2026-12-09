# Extending Venary's Discord automod with a new guard

Use this when replacing a third-party Discord moderation bot (Honeypot,
Wickbot, AntiRaid, etc.) with a Venary-native feature, OR when adding a
new automod-class behavior (link-shortener trap, slowmode-bypass detector,
phishing-domain bait, raid spike detector, etc.).

## Architecture: Venary's automod pipeline

`server/modules/discord/automod.js → handleMessage(message)` runs on every
`messageCreate` + `messageUpdate`. The pipeline is:

1. **Early bail**: bots ignored, DMs ignored.
2. **Pre-rule guards** (no DB rules, run on settings only — high-priority):
   - Honeypot trap channels (new)
   - `raid_mode` (young-account auto-ban)
   - *Add new top-of-pipeline guards here.*
3. **Rule iteration**: `rulesCache` from `discord_automod_rules` table —
   pattern-matched (keyword/regex/invite/link/mass_mention/caps/repeat).
   First match wins.

Guards run BEFORE rules because they're channel- or identity-based (no
pattern matching needed), so they short-circuit faster and stay cleaner
than overloading `rule_type='honeypot'` with a fake `pattern` column.

## Decision tree: guard vs rule type

- **Channel-based or identity-based, no patterns?** → Guard
  (settings row + branch in `handleMessage` before raid_mode).
- **Pattern-matched against message content?** → Rule type
  (add to `rule_type` enum + extend `violates()` in automod.js + UI in
  `public/js/discord/pages/automod.js`).

Honeypot is a guard. A phishing-domain-block is a rule type. A
"link-shortener trap" (any t.co/bit.ly = softban) is a guard if you keep
the domain list in settings, a rule type if you want per-rule actions.

## Pattern: settings-driven guard

1. **Storage**: One row in `discord_settings` (key/value JSON store, cached
   in `_lib.js settingsCache`). Get via `lib.getSetting('<key>')`, set via
   `lib.setSetting('<key>', obj)`. NO migration needed — table is generic
   KV.

   Honeypot example:
   ```json
   {"enabled":true,"channel_ids":["1520627236091330591"],"action":"softban","exempt_role_ids":[]}
   ```

2. **Branch** at the top of `handleMessage` (BEFORE raid_mode block).
   Template:
   ```js
   const cfg = lib.getSetting('<key>');
   if (cfg?.enabled && <trigger condition>) {
       // Role exemptions (always honor — staff/test exempts)
       const exemptRoles = Array.isArray(cfg.exempt_role_ids) ? cfg.exempt_role_ids : [];
       const exempt = exemptRoles.length && message.member?.roles?.cache?.some(r => exemptRoles.includes(r.id));
       if (!exempt) {
           // Snapshot BEFORE action (message may be deleted)
           const snippet = (message.content || '').slice(0, 200);
           const action = ['softban','kick','ban'].includes(cfg.action) ? cfg.action : 'softban';

           await lib.audit({
               actor: '<GuardName>',
               action: '<guard>_trigger',
               payload: { action, target_user_id: message.author.id, ... },
           });

           try {
               await moderation.applyAction({
                   action,
                   target_user_id: message.author.id,
                   target_username: message.author.tag,
                   moderator_label: '<GuardName>',
                   reason: '<human-readable cause>',
                   source: 'automod',
                   notify_user: false,
               });
           } catch (e) { logger.warn('<guard>_action_failed', { err: e.message }); }

           try { if (message.deletable) await message.delete(); } catch {}
           return; // short-circuit — don't fall through to rules
       }
   }
   ```

3. **Mod-log embed is automatic**: `moderation.applyAction` posts to
   `discord_settings.mod_log_channel` via `postLog()`. No extra work.

## moderation.applyAction action whitelist

The valid set is hardcoded as an `if (!['warn','mute',...].includes(action))`
check at the top of `applyAction`. **Adding a new action requires editing
THREE things**:

1. The whitelist array.
2. A new `else if (action === '<x>')` branch implementing the Discord-side
   call.
3. `ACTION_COLOR` map (so mod-log embeds render).

Optional 4th: DM verb in the `verbs` map (skip with `notify_user: false`
if the action is silent like honeypot/softban).

## Softban (ban + immediate unban + 24h wipe)

Discord's "softban" idiom = `guild.bans.create(uid, {deleteMessageSeconds: 86400})`
then `guild.bans.remove(uid)`. Effect: user is removed, last 24h of their
messages purged server-wide, but they're not permanently banned (can rejoin
via new invite). This is what RiskyMH's Honeypot does by default and
matches "spam bot blasted 10 channels — wipe them all" intent.

Added to Venary `moderation.applyAction` 2026-06-28. Use
`{action: 'softban', notify_user: false}` from guards. Never DM the user
on softban — they're a spam bot.

## Seeding a guard setting (one-shot)

```bash
sudo -u postgres psql -d venary_beta -c \
  "INSERT INTO discord_settings (key, value, updated_at)
   VALUES ('honeypot', '{\"enabled\":true,...}', NOW())
   ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = EXCLUDED.updated_at
   RETURNING key, value;"
```

Then `systemctl restart venary.service` (cache reloads at boot — no hot-reload
of `discord_settings` exists today; this is a known gap, fine for low-churn
guard configs).

## Verification

1. `systemctl is-active venary.service` → `active`
2. `journalctl -u venary.service -n 25 --no-pager` → look for
   `Discord modules registered`, `Discord bot online`, `Discord commands deployed`.
3. Live test in a staging/private channel: post with a throwaway alt OR
   add yourself to `exempt_role_ids`, then remove. Check
   `discord_audit` table:
   ```bash
   sudo -u postgres psql -d venary_beta -c \
     "SELECT created_at, actor, action, payload FROM discord_audit
      WHERE action LIKE '%honeypot%' OR action LIKE '%trigger%'
      ORDER BY created_at DESC LIMIT 5;"
   ```
4. Mod-log embed posted to `mod_log_channel` confirms `moderation.applyAction`
   wired correctly.

## Pitfalls

- **Don't try to verify the bot's permissions from a one-shot Node script.**
  The running bot's client lives in the venary process; you can't grab it
  from a forked script via `require.cache`. Use `GET /api/admin/discord/channels`
  via the admin API skill, or just trust the channel ID and verify by
  observing the trigger.
- **`bot.fetchGuild()` is single-guild today.** Venary's bot helper is
  written assuming one primary guild. If you need multi-guild guards
  (selling Venary as a SaaS Discord bot), this needs widening — see
  `server/modules/discord/_lib.js` for the bot wrapper.
- **Setting cache is boot-time only.** No SIGHUP, no `/api/admin/discord/settings`
  invalidation reload. Edit via API → restart, OR edit via psql → restart.
  Future improvement: emit a settings-changed event in `setSetting`.
- **`source` field on cases**: use `'automod'` for guards (matches
  raid_mode precedent), not `'panel'`. Filters work correctly that way.
- **Audit action naming**: use `<guard>_trigger` (e.g. `honeypot_trigger`)
  not `mod.<guard>` — keeps it visually distinct from the `mod.ban` etc.
  entries that `applyAction` emits separately.

## When to also add UI / slash command

Skip both unless the user asks. For one-off ops-driven traps, psql seeding
+ mod-log embed is plenty. Add `/honeypot` slash command (mirror RiskyMH's
UX) if WeedMeister wants in-Discord toggle. Add admin dashboard panel
under `/admin/discord/automod` if other staff need to manage it without
shell access.

## Replacement-bot decommission checklist

When replacing a third-party Discord bot with a Venary feature:

1. ✅ Build + verify Venary feature in staging trap channel.
2. ✅ Confirm mod-log embeds posting correctly.
3. 📢 Announce in staff channel via `POST /api/admin/discord/send` (Venary
   bot voice, not Hermes).
4. 🦵 Kick the old bot via Discord UI (agent can't do this — Discord-side
   action).
5. 🗑 Remove the old bot's role from role hierarchy if it created one.
6. 📝 Note the replacement in this references/ folder if novel.

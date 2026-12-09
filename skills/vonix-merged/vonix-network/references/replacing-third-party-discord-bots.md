# Replacing a third-party Discord bot with native Venary features

When WeedMeister says "build [bot X] into Venary and kick the bot we already use" — this is the playbook. Vendor-independence pattern: own the pipeline, don't rent it.

## Architecture pattern

Venary's Discord module already has the scaffolding for most third-party-bot features:

- **`server/modules/discord/automod.js`** — `messageCreate` listener, rules cache from `discord_automod_rules`, action pipeline routed through `moderation.applyAction()`, `raid_mode` guard. New behaviours that key off message events slot in as guard branches at the top of `handleMessage` BEFORE rule iteration (first-match wins, zero cost when disabled).
- **`server/modules/discord/moderation.js`** — `applyAction({action, ...})` is the single dispatch point. Valid actions live in an explicit allowlist at the top; extending it means adding to the allowlist AND adding a branch in the try block AND (optional) adding a colour to `ACTION_COLOR`.
- **`discord_settings` KV table** — JSON values keyed by name. Read via `lib.getSetting(key, fallback)`, write via `lib.setSetting(key, value)`. This is the canonical home for "feature config" (raid_mode, honeypot, mod_log_channel, etc.) — no migration needed.
- **`/api/admin/discord/settings/:key`** PUT endpoint — already gates writes through auth + admin perms. Any new feature config gets a dashboard form by reusing this endpoint; never add a one-off route.

## Worked example: honeypot (replacing RiskyMH's `Honeypot` bot, June 2026)

Third-party bot did one thing: monitor a "bait" channel, softban anyone who posts there. 30k servers / 200k bans on their stats page. We replaced it in one session.

### What was added

1. **`softban` action in `moderation.applyAction`** (ban + immediate unban with `deleteMessageSeconds: 86400` for the 24h message wipe). Added to the allowlist, added a branch, added an ACTION_COLOR entry.
2. **Honeypot guard at the top of `automod.handleMessage`** — reads `lib.getSetting('honeypot')`, short-circuits if message.channelId is in `channel_ids`, fires `moderation.applyAction({action: honey.action || 'softban', ...})`, posts an embed to `honey.log_channel_id` if set (separate from mod-log), audits `honeypot_trigger`, deletes the message as belt-and-braces.
3. **`/honeypot` slash command** — subcommands `status / enable / disable / add / remove / setaction / setlog`. Gated to `PermissionFlagsBits.BanMembers`. All reads/writes go through `lib.getSetting`/`lib.setSetting`. Registered via `bot.registerCommand(cmd, handler)` in `automod.register()` — no need to touch `moderation.js` or `events.js`.
4. **Dashboard card** in `public/js/discord/pages/automod.js` — slotted between Raid mode and Rules. Saves via existing `PUT /api/admin/discord/settings/honeypot`. Used `ChannelPicker.create()` / `RolePicker.create()` (async factories) — see picker API note below.
5. **Dedicated log channel** — `honey.log_channel_id` in the same JSON; if present, trigger embed posts there; if absent, falls back to mod-log via `applyAction`'s existing log path.

### Setting shape (canonical)

```json
{
  "enabled": true,
  "channel_ids": ["<trap_channel_id>", "..."],
  "action": "softban",
  "exempt_role_ids": ["<staff_role_id>", "..."],
  "log_channel_id": "<honeypot_log_channel_id>"
}
```

Seed via `INSERT INTO discord_settings (key, value, updated_at) VALUES ('honeypot', '{...}'::text, NOW()) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = EXCLUDED.updated_at`.

## Kicking the third-party bot

You don't need Discord UI access. Venary's bot has `BanMembers`, which means it can also kick. Discord treats bot kicks the same as member kicks. Use the REST API directly with the same token Venary loads.

### Pattern (two-stage: find role-holder, then DELETE)

The third-party bot has a role pingable as `<@&...>` — that's the ROLE ID, not the bot's user ID. Discord requires the user ID for the kick.

**Stage 1: find the bot's user ID by scanning guild members for the role.** Stage 2: `DELETE /guilds/:id/members/:user_id` with `X-Audit-Log-Reason`.

Token resolution (try in order — Venary may load it from either env or `data/config.json`):

```js
const cfg = require('/var/www/VenaryService/server/config');
let token = null;
try { token = cfg.resolveDiscordToken && cfg.resolveDiscordToken(); } catch {}
if (!token) {
    const TKEY = 'DISCORD' + '_' + 'TOKEN';   // prefix-as-variable — script-render hygiene
    token = process.env[TKEY];
}
if (!token) {
    try {
        const c = cfg.get && cfg.get('discord');
        token = c && (c.botToken || c.token);
    } catch {}
}
```

**Resolving the guild ID** when it's not in `discord_settings`: pick any known channel in the target guild (e.g. the trap channel, mod-log, anything), GET `/api/v10/channels/:id`, read `guild_id` off the response.

**Finding role-holders:**
```
GET /api/v10/guilds/:guild/members?limit=1000&after=<cursor>
```
Paginate by feeding `members[members.length-1].user.id` back as the `after` cursor until you get fewer than 1000 in a page. Filter by `m.roles.includes(ROLE_ID)`.

**The kick:**
```
DELETE /api/v10/guilds/:guild/members/:user_id
Headers: Authorization: Bot <token>, X-Audit-Log-Reason: <why>
```

Returns 204 No Content on success. Re-run the find scan after to verify `matches: []`.

## Channel picker API (dashboard frontend)

`public/js/discord/components/picker.js` exports `ChannelPicker` and `RolePicker` as factory objects, NOT classes:

```js
// CORRECT
const picker = await ChannelPicker.create(hostEl, { value: existing, multi: true });
const chosen = picker.value();   // getter is .value(), not .getValue()
picker.set(newValue);

// WRONG (what I tried first)
const picker = new ChannelPicker({ value: existing, multi: true });   // not a class
picker.getValue();                                                     // not the API
hostEl.appendChild(picker.el);                                         // not exposed
```

Returned shape from `createPicker`: `{ value: readValue, set, root }`. The factory wraps it and appends `root` to the container for you. Always `await` the `.create()` call — it fetches the channel/role list.

## Pitfalls (verified this session)

- **`PUT /api/admin/discord/settings/:key`** expects body shape `{ value: <whatever> }` — not the value at the top level. The `cur = r.settings?.honeypot || {}` read also unwraps from a `settings` envelope on GET.
- **Dashboard pickers are async-factory-construction**, not `new` constructors. Don't guess at the API — read the file.
- **Adding a new `applyAction` action requires three edits**, all in one PR: (1) the allowlist literal at the top of the function, (2) the if/else-if branch in the try block, (3) an `ACTION_COLOR` entry. Miss any one and you get either `invalid_action` thrown or weird mod-log colours. Optionally also a DM verb in the `verbs` map and a slash command in `moderation.register`.
- **First-match-wins** in `automod.handleMessage` — your new guard at the top of the function MUST `return` after acting, or the rule loop will run on a deleted message and emit double-actions.
- **`bot.sendToChannel(channelId, payload)`** is the right way to post bot messages from a module — don't reach for `client.channels.fetch` patterns from one-off scripts.
- **House rule reminder:** announcements ABOUT the new feature go through `POST /api/admin/discord/send` as the Venary bot, not through Hermes Agent's `send_message`. See main SKILL.md "House rule".

## When this pattern applies

Look for these traits in any "replace [bot] with our own" request:
- The third-party bot reads message events and takes a moderation action → fits as an automod guard.
- It posts logs to a channel → reuse `bot.sendToChannel` + a `*_log_channel_id` field in the setting.
- It has a slash command → register under the relevant module (automod, moderation, leveling) — don't create a new module per feature.
- It has a dashboard → add a card to the existing `/admin/discord/<module>` page that PUTs to `/api/admin/discord/settings/:key`.

When it doesn't fit:
- The bot needs voice/audio events, scheduled jobs at sub-minute granularity, ML inference, or any persistent in-memory state larger than a Map of IDs — those want their own module with its own `register({bot})` function, mirroring the existing modules (tickets, leveling, starboard).

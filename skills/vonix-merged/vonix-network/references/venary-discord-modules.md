# Venary Discord modules — adding a new module

Pattern reference for adding a feature module under `server/modules/discord/`. Last validated when shipping `tempvoice.js` (TempVoice bot replacement, 745 LOC).

## File layout

- `server/modules/discord/<feature>.js` — the module itself
- `server/db/migrations/NNN_discord_<feature>.sql` — schema (idempotent, `CREATE TABLE IF NOT EXISTS`)
- `server/modules/discord/index.js` — `require` it, call `<feature>.register({ bot })` inside `registerAll()`, add REST routes before `module.exports`

## Module skeleton

```js
const db = require('../../db');
const logger = require('../../services/logger');
const lib = require('./_lib');

let bot = null;

function register({ bot: discordBot }) {
    bot = discordBot;
    bot.registerListener('voiceStateUpdate', onVoiceStateUpdate);   // or messageCreate, etc.
    bot.registerListener('ready', () => setTimeout(reconcile, 5000));
    bot.registerInteractionRoute(isMine, handleInteraction);        // custom-id prefix routing
    bot.registerCommand(buildSlash(), executeSlash);                 // optional /slash
}

module.exports = { register, /* anything REST needs */ };
```

## Conventions

- **Interaction routing by customId prefix**: every component customId starts with a short tag (`vrm:` role-menus, `vtv:` tempvoice, `vt:` tickets). `isMine(i)` returns `i.customId?.startsWith('vtv:')`. Encode subaction in the same string: `vtv:user-select:trust`.
- **Settings**: free-form JSON KV via `lib.getSetting(key, fallback)` / `lib.setSetting(key, value)`. Backed by `discord_settings` table. ⚠️ `loadAllSettings()` runs ONCE at boot — seeding via direct SQL requires a `systemctl restart venary` or the in-memory cache won't see the new row.
- **REST**: add routes to `server/modules/discord/index.js` (mounted at `/api/admin/discord/<feature>`). All admin-gated via `authenticateToken, loadAdminPerms, requireAdmin` middleware at the router top.
- **Slash deploy is automatic**: `bot.deployCommands()` runs after `registerAll()`; check `journalctl` for `"Discord commands deployed"` count incrementing by your additions.
- **discord.js v15 deprecation**: `'ready'` event is renamed to `'clientReady'`. Listener still works (warning only). When refactoring, switch to `clientReady`.
- **`ephemeral: true`** is deprecated in favour of `flags: 64` but still works (warning only).

## Postgres reserved-word pitfall (boot loop)

⚠️ **Never name a column `grant`, `user`, `order`, `group`, `type`, `from`, `to`, `select`, etc.** without quoting. Postgres will throw `syntax error at or near "grant"` deep inside the pg-pool stack with no hint that it's a reserved word.

Use `grant_type`, `user_id`, `sort_order`, etc. instead.

**If you trip it:** migration runner splits on `;` and runs statements sequentially. Earlier `CREATE TABLE`s succeed and commit BEFORE the bad statement aborts. Result: partial schema + boot loop. Fix:

```bash
# 1. Find which migration is half-applied
sudo -u postgres psql -d venary_beta -c "\dt discord_<feature>*"

# 2. Drop the partially-created tables
sudo -u postgres psql -d venary_beta -c "DROP TABLE IF EXISTS discord_<feature>_X CASCADE; ..."

# 3. Delete the schema_migrations row so the runner re-tries (it doesn't track per-statement)
sudo -u postgres psql -d venary_beta -c "DELETE FROM schema_migrations WHERE id = 'NNN_discord_<feature>.sql';"

# 4. Fix the SQL + every JS reference to the column (db.all/db.run query strings + JS row.PROP accesses)
# 5. systemctl restart venary
```

The migration runner: `_runMigrations()` in `server/db/index.js` reads `schema_migrations` table, runs each `NNN_*.sql` file once, splits on `;\s*$`, swallows `already exists|duplicate column` errors only. Anything else throws and aborts the whole boot.

## Reconciliation pattern (state-bearing modules)

If your module creates Discord state (channels, threads, messages), add a `reconcile()` that runs on `ready`:

- Walk DB rows, `client.channels.fetch(id).catch(() => null)`.
- If channel vanished → drop DB row.
- If channel survived but is empty/stale → delete + drop DB row.

`setTimeout(reconcile, 5000)` after ready gives the cache time to populate.

## Seeding settings without an admin token

For dev/bootstrap, write `discord_settings` directly via SQL, then restart. Use a Python helper (NOT `psql -c` with embedded JSON — quoting hell):

```python
import json, subprocess
payload = {"key1": "val", "nested": {"a": 1}}
sql = f"INSERT INTO discord_settings (key, value, updated_at) VALUES ('mykey', $${json.dumps(payload)}$$, NOW()::text) " \
      "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = EXCLUDED.updated_at;"
subprocess.run(["sudo","-u","postgres","psql","-d","venary_beta","-c",sql])
# THEN: systemctl restart venary  (so settingsCache reloads)
```

The `$$ ... $$` dollar-quoting avoids escaping `'` and `"` inside the JSON payload.

## Cutover discipline for replacing third-party bots

When replacing a third-party Discord bot (e.g. TempVoice.xyz) with an in-house module:

1. Ship + deploy the module.
2. Verify boot: `is-active` + `journalctl` shows module registered + commands deployed count incremented.
3. Seed config.
4. **Live verification by operator** (join the trigger, click a button, observe cleanup).
5. **Only after ✅** → kick the old bot.

Kicking first creates a dead-trigger window for users. The old bot keeps UX intact while you debug.

## Files I cribbed from when building TempVoice

- `role-menus.js` — gold reference for `registerInteractionRoute` + customId prefix routing + select-menu handling
- `moderation.js` — `SlashCommandBuilder` patterns with subcommand groups
- `tickets.js` — modal + button + ephemeral reply flow
- `_lib.js` — `getSetting`/`setSetting` semantics

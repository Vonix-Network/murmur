# Discord OAuth + XP System — Vonix wiring

The "how do users link Discord, and how does XP work" stack on Venary. Two pieces
that look separate but are tightly coupled: linking lets `discord-xp-sync` mirror
Discord activity onto the Vonix site profile.

## 1. Where users link Discord

**Vonix site `/profile` page** — `public/js/pages/profile.js` renders a card with
either a **Link Discord** button (when unlinked) or a **Unlink** button (when
linked), driven by `Api.discordLinkStatus()` against `/api/auth/discord/me`.

Button href is hardcoded **same-origin**:
```js
href: '/api/auth/discord/start?return=' + encodeURIComponent('/profile')
```

That same-origin assumption is what blew up the 2026-06-22 setup — see
"Apex `/api` proxy gap" below.

## 2. Config required

In `/var/www/VenaryService/data/config.json`:

```json
"discord": {
  "botToken": "…",
  "guildId": "1206196176337240104",
  "oauth": {
    "enabled": true,
    "clientId": "…",
    "clientSecret": "…",
    "scopes": "identify email"
    // redirectUri optional — defaults to siteUrl + /api/auth/discord/callback
  }
}
```

Safe edit pattern per the secret policy: `execute_code` / `python -c` with
`json.loads` → mutate the `discord.oauth` subtree → `json.dumps(indent=2)`.
Never `cat`/`grep -A/-B/-C` `data/config.json`.

Check without leaking values:
```python
import json
c = json.load(open('/var/www/VenaryService/data/config.json'))
o = (c.get('discord') or {}).get('oauth') or {}
print('enabled:', bool(o.get('enabled')))
print('clientId_present:', bool(o.get('clientId')))
print('clientSecret_present:', bool(o.get('clientSecret')))
print('redirectUri:', o.get('redirectUri') or '(falls back to siteUrl + /api/auth/discord/callback)')
print('scopes:', o.get('scopes') or '(default: identify email)')
print('siteUrl:', c.get('siteUrl'))
```

After edit: `systemctl restart venary` (the OAuth router caches enabled state on
first request — restart is the clean move).

## 3. The redirectUri rule (and why it's not "hard-set")

`server/modules/auth/discord.js::getOAuthConfig()`:

```js
redirectUri: String(o.redirectUri || '').trim() || (
    (c.siteUrl || '').replace(/\/+$/, '') + '/api/auth/discord/callback'
),
```

- Leave `redirectUri` out of config → builds from `siteUrl`.
- Set it explicitly only when you want a host different from `siteUrl`
  (staging subdomain, or `api.vonix.network` if you ever migrate the callback
  off the apex).
- **Whatever value Venary uses MUST exactly match a redirect URI registered in
  the Discord Developer Portal** (byte-for-byte: scheme, host, path, no trailing
  slash). Mismatch → Discord returns `invalid_redirect_uri` and the flow dies
  before the user ever sees consent.

Rejects:
- `http://` (Discord requires HTTPS except for `localhost`)
- Trailing slash (`…/callback/`)
- IP / `localhost` in production

**Default for Vonix prod:** omit `redirectUri` in config, register
`https://vonix.network/api/auth/discord/callback` in the Discord portal. One
source of truth (`siteUrl`).

## 4. ⚠️ Apex `/api` proxy gap — the structural trap

`/etc/nginx/sites-enabled/vonix.network` only contains location blocks for:
- `/` (Astro static)
- `/_astro/`
- `/wiki` and `/wiki/` (301 to wiki.vonix.network)

**There is no `/api/*` proxy on the apex.** Same-origin calls from the home site
(including the `/api/auth/discord/start` button on `/profile`) return **nginx
404** — not a Venary 401, not a JSON error, a literal `<html>` 404 page. If you
pipe such a response to `jq`, the error is `parse error: Invalid numeric literal
at line 1, column 7` (jq trying to parse `<html>`). **That error is the
fingerprint of this gap, not an auth problem.**

Same gotcha will hit any future "same-origin /api call from the apex" feature
(donation flow, search, etc.). Two fixes — pick per architecture:

### Fix A — Add `/api/*` proxy to the apex vhost (recommended for site-side features)

Add inside the HTTPS `server` block in `/etc/nginx/sites-enabled/vonix.network`:

```nginx
location /api/ {
    proxy_pass http://127.0.0.1:3199;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Then `nginx -t && systemctl reload nginx`. Redirect URI stays
`https://vonix.network/api/auth/discord/callback` — register that in the Discord
Dev Portal.

**Why recommended:** the Profile page (and probably future home-site features)
already assumes same-origin via relative `/api/*` URLs. Adding the proxy avoids
a CORS migration and matches `Api.discordLinkStatus()`-style helpers.

### Fix B — Point the button at `api.vonix.network` and use that as the OAuth host

Change `profile.js`:
```js
href: 'https://api.vonix.network/api/auth/discord/start?return=https://vonix.network/profile'
```

Register `https://api.vonix.network/api/auth/discord/callback` in Discord
portal. Set `discord.oauth.redirectUri` to match. Cross-origin; needs CORS on
the OAuth routes (already there on api.vonix.network for the unified API host).

Use this only if the operator has decided the apex should NEVER proxy `/api/*`
(intentional separation). Most cases want Fix A.

### Diagnosis recipe (run any time the apex `/api/*` flow misbehaves)

```sh
# Apex: should be 401 (auth-gated Venary) or 404 (no proxy yet)
curl -sS -o /dev/null -w "%{http_code}\n" https://vonix.network/api/auth/discord/me

# api.vonix.network: should be 401 (Venary asking for JWT)
curl -sS -o /dev/null -w "%{http_code}\n" https://api.vonix.network/api/auth/discord/me

# Compare:
# 404 + 401  → apex proxy missing → apply Fix A
# 401 + 401  → both proxied; problem is elsewhere (config, JWT, CORS, etc.)
# 404 + 404  → Venary isn't running or :3199 isn't bound — check `systemctl is-active venary`
```

The first command returning HTML+404 (instead of JSON+401) is the canonical
signal — same as the jq parse error.

## 5. OAuth flow (server-side, for debugging)

`server/modules/auth/discord.js`:

| Route | Auth | Purpose |
|---|---|---|
| `GET /api/auth/discord/start?return=…` | Bearer JWT | Mint HMAC-signed state nonce, 302 to Discord authorize URL |
| `GET /api/auth/discord/callback?code=…&state=…` | None (Discord redirect) | Verify state nonce, exchange code, fetch `/users/@me`, upsert `discord_oauth_links`, 302 to `returnUrl?discord=linked` |
| `GET /api/auth/discord/me` | Bearer JWT | `{ configured, linked, discord: { id, username, avatar, linked_at } }` |
| `DELETE /api/auth/discord/link` | Bearer JWT | Revoke token at Discord (best-effort), delete row, clear `user_xp_sources.discord` credit |

Anti-CSRF: state is `nonce.HMAC(jwtSecret, nonce + '|' + userId + '|' + returnUrl)`.
In-memory nonce store with 10 min TTL, single-use (consumed on callback).
Cross-origin replay defended: callback re-validates the userId baked into state
against the authenticated session.

Open-redirect defense: `safeReturnUrl` accepts same-origin paths or full URLs
matching `siteUrl` origin only; falls back to `/profile` for anything else.

503 status (distinct from 401/403) is returned by `ensureConfigured()` when
`enabled=false || !clientId || !clientSecret` — the frontend uses this to show
a "Discord OAuth isn't configured" hint instead of treating it as auth failure.

On unlink, `user_xp_sources WHERE source='discord'` is cleared so a re-link
credits from zero rather than applying the same delta on stale data. This is
why backfill works correctly across unlink/relink cycles.

## 6. XP system mechanics (`server/modules/discord/leveling.js`)

### Two earn paths

**Chat messages** — 15–25 XP per qualifying message (`xp_min=15`, `xp_max=25`),
60-second per-user cooldown, bots and DMs skipped.

**Voice activity** — 5 XP per minute (`voice_xp_per_min=5`). Tracked on
`voiceStateUpdate`: XP awarded when user *leaves* or *switches* channels (not
real-time). Sessions <60s award nothing (anti-AFK-flip). Channel switches
flush prior segment then restart clock.

### Per-channel multipliers (table `discord_level_channel_overrides`)

```
channel_id | multiplier | note
```

- Default (no row) = 1×
- `multiplier=0` blacklists the channel (no XP at all)
- Apply with `INSERT INTO discord_level_channel_overrides (channel_id, multiplier, note) VALUES (...)` — config-only, no service restart needed (reloaded on next message handler reentry)

### Curve

`xpForLevel(L) = 100 · L²`. So L1=100, L2=400, L3=900, L5=2500, L10=10000.
Linear-ish ramp, matches Carl-bot's feel.

### Level-up announce + role rewards

**Announce channel** lives in `xp_settings.announce_channel` (Postgres key/value
in `discord_settings` table, JSON value). Template:
`{user} reached level **{level}**!` (defaults). Falls back to the channel where
the level-up triggered if not set.

**Role rewards** in `discord_level_rewards`:
```
level | role_id | stack
```
- `stack=true` keeps lower-tier roles on level up
- `stack=false` swaps to highest earned (removes prior reward roles)

If the table is empty, no automatic role grants happen — common state when XP is
newly enabled. Quick win: seed L5/L10/L25 milestone roles for visible progression.

### Cross-platform sync

Every Discord XP gain calls `discord-xp-sync.syncByDiscordId(userId)` from
`awardXp()` (fire-and-forget). For users with a `discord_oauth_links` row, the
delta mirrors into platform `users.xp` via `adjustXp()` in `server/utils/xp.js`,
which also recomputes `users.level` using `levelThresholds` from `Config`.

**Until OAuth is enabled and a user links, this sync silently no-ops** — site
XP and Discord XP diverge. After OAuth goes live, `discord-xp-sync.syncOne(userId)`
runs on link to backfill the full historical delta.

The reverse (site activity → Discord XP) is **not** wired. `server/modules/social/index.js`
calls `adjustXp()` for posts/comments/likes, but those land in platform XP only.
If the operator ever wants two-way mirroring, that's a small reverse-sync
addition in social — not currently scoped.

## 7. Verification matrix (post-setup)

```sh
# 1. Config sane (no values leaked):
python3 -c "
import json
c = json.load(open('/var/www/VenaryService/data/config.json'))
o = (c.get('discord') or {}).get('oauth') or {}
assert o.get('enabled') is True, 'enabled is not True'
assert o.get('clientId'), 'clientId missing'
assert o.get('clientSecret'), 'clientSecret missing'
print('OK config')
"

# 2. Venary up:
systemctl is-active venary
systemctl show venary -p ActiveEnterTimestamp --value

# 3. Apex /api proxied (expect 401, NOT 404):
curl -sS -o /dev/null -w "apex:    %{http_code}\n" https://vonix.network/api/auth/discord/me
curl -sS -o /dev/null -w "api.host: %{http_code}\n" https://api.vonix.network/api/auth/discord/me

# 4. End-to-end (after manual /profile → Link Discord → consent):
sudo -u postgres psql -d venary_beta -c \
  "SELECT user_id, discord_username, linked_at FROM discord_oauth_links;"
sudo -u postgres psql -d venary_beta -c \
  "SELECT user_id, source, applied_xp, updated_at FROM user_xp_sources WHERE source='discord';"

# 5. XP settings as expected:
sudo -u postgres psql -d venary_beta -c \
  "SELECT value FROM discord_settings WHERE key='xp_settings';"
```

Empty `discord_oauth_links` after a successful link attempt = the OAuth callback
never reached Venary. Re-run step 3 and check apex returns 401 not 404. If apex
returns 404, Fix A is missing.

## 8. Pitfalls

- **jq "Invalid numeric literal at line 1, column 7" on `/api/auth/discord/me`** —
  almost always the apex `/api` proxy gap (nginx returned HTML 404, not JSON).
  Don't chase it as an auth/JWT issue first; check `curl -w "%{http_code}"`.
- **`<your_jwt>` placeholder isn't the bug.** Even with a missing JWT, a properly
  proxied request returns Venary's 401 JSON. Apex 404 means the request never
  reached Venary at all.
- **`redirectUri` mismatch produces a Discord-side error, not a Venary error.**
  Symptom is the user lands on Discord's consent page with `invalid_redirect_uri`
  before ever clicking Authorize. Fix is in the Discord Dev Portal, not Venary.
- **Profile button is hardcoded to `/api/auth/discord/start`.** If you migrate
  the OAuth host to `api.vonix.network`, edit `public/js/pages/profile.js` AND
  the returnUrl handling in the OAuth callback (`safeReturnUrl` accepts
  same-origin only — cross-origin returnUrl will be replaced with `/profile`).
- **`discord_oauth_links` is single-user-per-Discord.** Re-linking the same
  Discord account to a different Vonix user returns `error:already_linked_other`
  on the redirect. There's no admin "force re-link" UI — DELETE the row in psql
  first.
- **The OAuth router uses in-memory state.** Single Node process; if Venary
  scales to multi-process, move `stateStore` to Redis or Postgres.
- **`xp_settings.announce_channel` is per-guild but stored as a flat key.**
  The current setup has one guild (`1206196176337240104`); multi-guild support
  would need rekeying.

# discord-panel — Discord bot management SaaS (Carlbot + Appy.gg competitor)

Standalone Vonix property, **own private repo `Vonix-Network/discord-panel`**,
SEPARATE from VenaryService. LIVE at `https://panel.vonix.network`. Mirrors the
Tectonic Agents architecture (see `tecton-control-plane-standup.md`).

## Topology (systemd on `servercheap`)

| Service | Port | Stack | Notes |
|---|---|---|---|
| `discord-panel-control-plane` | 127.0.0.1:8092 | Rust/Axum | API. Migrations run on boot. |
| `discord-panel-dashboard` | 127.0.0.1:3410 | Next.js standalone | customer UI |
| `discord-panel-bot` | (no inbound) | Node/discord.js v14 sharded | INACTIVE until `DISCORD_BOT_TOKEN` set |

- nginx vhost `panel.vonix.network`: `/api/`→:8092 (trailing-slash strips prefix), `/`→:3410. Own LE cert.
- Prod layout: `/opt/discord-panel/{control-plane,bot,dashboard}/{releases/<ts>,current}` (immutable release dirs + `current` symlink).
- Root-only env: `/etc/discord-panel/{control-plane,bot,dashboard}.env` (mode 600).
- DB `discord_panel` on system PG16, **two-role RLS** (`dp_admin` BYPASSRLS / `dp_app` NOBYPASSRLS), tenant boundary = a Discord **guild** (`SET LOCAL app.guild_id`).
- Bot exec model = single shared sharded bot (Carlbot/MEE6 style); premium white-label deferred behind tier flag.
- Deployed Discord app: bot user `DaPanel#4583`, client_id `1526099340517572648`.
- Deferred (schema-ready, not built): music, economy, Stripe payment wiring.

## Scripts (repo `scripts/`)
- `prod-bootstrap.sh` — one-time: service user, DB + two roles, `/etc/discord-panel/*.env` (secrets generated in-script, trust-gate-safe).
- `deploy.sh` — build all 3 → stage to `releases/<ts>` → flip `current` → restart. Idempotent. Run from repo root.
- `set-dev-guild.sh <guild_id>` — appends `DP_DEV_GUILD_ID` to bot.env for INSTANT slash-command registration to a test guild (global registration takes ~1h).
- `bot-db-smoke.sh` — proves the bot's `withGuild()` RLS isolation against the live DB (sources .env in-script).

## DEPLOY TRAPS (both bit this build — check every time)

1. **`deploy.sh` stages a service from the current `DEV` tree at run time.** If you
   edit source AFTER kicking off a background deploy, the staged release is STALE.
   Always deploy AFTER all edits land, or do a targeted re-stage. Verify the running
   release actually contains your change:
   `grep -c "<unique-token-from-your-edit>" /opt/discord-panel/<svc>/current/src/....`
   A green "OK: deployed" does NOT prove your edit shipped.
2. **Migrations are copied into the release dir, not read from source.** A hand-
   restart of the control-plane runs migrations from
   `/opt/discord-panel/control-plane/current/migrations` — if you added a migration
   to the source tree but didn't re-stage, it won't apply. Either run `deploy.sh`
   (copies `migrations/.`) or `cp` the new file into the live release dir + restart.
3. **Service names are `discord-panel-control-plane` (NOT `-control`), `-bot`, `-dashboard`.**
4. **Rust linter false-positive:** the file-edit linter compiles `.rs` files standalone
   without Cargo edition context → reports `error[E0670]: async fn is not permitted in
   Rust 2015` on every handler. IGNORE it. `Cargo.toml` declares `edition = "2021"`;
   `cargo check`/`cargo build` are authoritative and pass clean.

## Bot architecture (discord.js v14, `bot/src/`)

- `db.js#withGuild(guildId, fn)` — opens a txn, `SET LOCAL app.guild_id`, runs fn under RLS. Every guild-scoped bot query MUST go through this (proven isolation).
- `guild-sync.js` — on `guildCreate`/boot-reconcile writes the `guilds` row incl. **`owner_discord_id`** (a snowflake). Bot has NO write access to `accounts` (revoked); it never creates login accounts.
- `commands/` — `index.js` aggregates modules + `registerCommands(clientId)` (REST PUT, dev-guild if `DP_DEV_GUILD_ID` else global). `registry` Map (name→{data,run}). Modules: moderation, leveling, utility, community. Dispatched from `features/interactions.js#onSlash` on `isChatInputCommand`.
- `features/tier.js` — `guildTier`/`requirePremium` (60s cache). Premium gate is **fail-CLOSED** (deny on read error); free features fail-open. Anti-nuke is the runtime premium-gated feature.
- **Wiring pitfall:** feature handler files (`starboard.js`, `tempvoice.js`, `antinuke.js`) were written but not hooked into `bot.js` event listeners for a full build cycle — dead code despite existing. After writing any handler, GREP `bot.js` to confirm it's actually wired to a `client.on(Events.X, ...)`.

## Auth flow gotchas (fixed this build)

- OAuth callback (`control-plane/src/oauth.rs`) must **302-redirect** to the dashboard
  `/auth/callback#session_token=...` (fragment), NOT return `Json(AuthResult)` — else the
  browser shows raw session JSON. Dashboard page reads the fragment → localStorage → scrub URL.
- `/auth/login` authenticates the USER; **`/auth/invite`** is a SEPARATE route that
  redirects to Discord's bot-add URL (`scope=bot applications.commands`, permissions int).
  The "Invite the bot" button must point at `/api/auth/invite`, never `/api/auth/login`.
- Guild picker self-heals membership: `/me/guilds` upserts `guild_members` (role 'owner')
  for any bot-present guild whose `owner_discord_id` = the caller's discord id — so a guild
  invited AFTER login appears without a re-login.
- **Privileged intents**: bot login fails `Used disallowed intents` until Server Members +
  Message Content intents are toggled ON in the Discord Developer Portal (operator action).

## Feature surface (parity target)
19 areas, ~39 tables: moderation, automod, leveling, starboard, logging, scheduled,
welcome/autoroles, role-menus, tempvoice, tickets, custom-commands, Applications
(Appy.gg parity: forms + review queue + accept/deny + requirements + blacklist),
embed builder, suggestions, polls, giveaways, feeds, anti-nuke, verification. Full
matrix in repo `docs/FEATURE-MATRIX.md`; architecture in `docs/ARCHITECTURE.md`.
Branding: "Vany" (Discord logo × van, blurple) concept proposed but NOT locked —
gate branding discussion before building the public landing/pricing pages.

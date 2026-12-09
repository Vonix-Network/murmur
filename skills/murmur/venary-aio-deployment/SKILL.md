---
name: venary-aio-deployment
description: Use when deploying, migrating, or previewing Vonix.
license: MIT
author: Hermes Agent
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/venary-aio-deployment sha256:105fbf556cbd322a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Venary AIO deployment

## When to Use

Load when: deploying or reinstalling the Venary/Vonix web platform on new
hardware; working on the unified `www-vonix-network` rebuild/rebrand; pulling up
a local visual preview; a fresh install fails mid-migration; migrating
`venary_beta` data; needing a rootless Postgres; or fetching the private
`Venary2` source.

Venary2 (`github.com/Vonix-Network/Venary2`, private) is **one Express app**
serving the public social site, admin dashboard, API, and Socket.IO — 30+
feature modules under `server/modules/`, no-build vanilla-ESM SPA in `public/`.

### AIO consolidation: check the CURRENT tree, not the historical split

The ecosystem **was** two projects (marketing Astro home + Venary2). The
consolidation has since been carried out in Venary2: the home site's public
surfaces were ported into `public/landing/` and served under one origin. Do not
assume the split still exists either way — **verify against the live tree**:

- `ls public/landing/` — if present, landing/about/donations/status/support/
social/ai/legal/minecraft are ported and served locally.
- `ls public/admin-ui/` — if present, the admin SPA is served at `/admin`.
- `grep -n 'vonix.network' public/js/core/router.js server/app.js` — any
  remaining outbound hop is a deliberate, still-unported surface.

A route existing in the SPA shell (`public/pages/`) does **not** by itself mean a
surface was ported, and an old redirect does not mean it is still unported.
Inspect before claiming either state.

Treat build-state and migration documents as hypotheses, not live proof. After a
staged run, reacquire the target's hostname, running units, listening ports,
nginx vhosts, real HTTP content, database identity/size, and scoped row counts.
If the document says "empty DB" or "one vhost" but live read-back shows data or
multiple vhosts, mark the document stale and report the live state; never blend
old and new evidence into one completion claim.

### Porting a static surface from the home site (procedure)

When another static surface still needs bringing in:

1. `rsync` its build output into a namespaced dir under `public/` (e.g.
   `public/landing/<surface>/`). Never drop it at the public root — see the
   asset-collision note below.
2. Rewrite its **root-absolute** refs to the namespace: `/_astro/` →
   `/landing/_astro/`, `/assets/` → `/landing/assets/`, plus `/icons/`, `/data/`.
   Both the landing site and the admin build use root-absolute paths and collide
   with the app's own `/assets` (`avatar-default.svg`, `logo.png`, …).
3. Register explicit routes in `server/app.js` **before** the SPA catch-all
   `app.get('*')`, or the shell swallows them.
4. Verify every referenced resource resolves — crawl the served HTML for
   `(?:src|href)="/([^"]+)"` and assert each returns < 400. A page can render
   its title fine while silently 404ing its CSS/JS.
5. Remove the outbound redirect that pointed at the old host.

### The unified rebuild — `www-vonix-network`

Current owner direction (restated verbatim): **original Vonix Network home
design + Venary service backend + new styled social platform + the original
server rotator.** All four are in one tree; the build-state doc is
`docs/UNIFIED-BUILD-STATE.md` — read it first.

- The **server rotator** is real: `renderWorldRotator()` in
  `public/js/components/worlds-ui.js` paints the Nexus `WORLD / NN` plate
  (stamp, `NN of TT`, ghost number, presence pill, address, Details / Copy
  address, arrows + dots, 9s auto-advance off under `prefers-reduced-motion`)
  from `/api/minecraft/servers` + `/servers/status/recent` via `live-model.js`.
  It is mounted on `/live` (`data-slot="live-rotator"`) and the guest feed
  (`data-slot="feed-live-rotator"`). **Call `stopRotator()` in the router's
  `render()`** — it owns a module-level interval that otherwise survives SPA
  navigation.
- The `nexus` theme is the default in **six** places, not four: `index.html`
  `data-theme` + `theme-stylesheet` href + pre-paint `|| 'nexus'` and its
  `CHROME` map, `theme-picker.js` (`THEME_CHROME`, `DEFAULT_CHROME`, fallback
  list, `STORAGE` default), plus `messenger.html` and `setup.html`
  `data-theme`/stylesheet, and `settings.js`'s `|| 'nexus'`.
- **Base links inherit `--accent-2`** (`public/css/base/tokens.css` styles
  every `a`), which is the warm signal colour on nexus — override
  `:root[data-theme='nexus'] a { color: var(--accent) }` or inline links read
  as stray orange.
- **Auth surfaces are part of the Nexus design, not the old split.** All four
  fragments (`public/pages/auth-login.html`, `auth-register`, `auth-forgot`,
  `auth-reset`) use the home site's structure: `vn-auth-page` wrapper →
  `nx-rail` label (`nx-rail-label`) → `auth-grid` → `auth-pitch` (left) +
  `auth-card` with `auth-card__eyebrow`/`auth-card__title` (right). Write new
  auth surfaces to match. What must NOT come back: `auth-side__bg`, the
  full-bleed `auth-form-wrap` split, and the `auth-tabs` strip — the owner
  rejected that Venary-era card as "the bad venary login".
- **Keep the controller hooks when you restyle a fragment.** The fragment is
  only markup; `public/js/pages/auth-*.js` drives it through
  `data-field="…"`, `data-action="submit-login|submit-register|submit-forgot|
  submit-reset"`, `data-slot="error"` / `"error-text"` /
  `"password-strength"` / `"network-strip"`, and `data-stat="…"`. Rewriting a
  fragment without carrying them across leaves a form that renders and never
  submits. A contract test that loops all four fragments and asserts both the
  Nexus structure and every hook is the cheap guard — see
  `tests/nexus-brand-contract.test.js`.
- Design-reference hierarchy, same-origin structure, delegated-build workflow,
  test baseline: `references/vonix-unified-rebuild.md`.
- Static surfaces are served **under a namespace**, never at the root: the
  landing build's root-absolute refs are rewritten to `/landing/_astro/`,
  `/landing/assets/`, `/landing/icons/`, `/landing/data/`. The app's own
  `/assets` (avatar-default.svg, logo.png) collides otherwise. `server/app.js`
  registers explicit landing/admin routes *before* the SPA catch-all
  `app.get('*')`, and requires `fs.existsSync` on the candidate file for
  `/minecraft/*` (no blind `sendFile`, which would throw on a missing path).
  Verified on the rebuilt tree: every `css`/`js` ref on `/`, `/about`, and
  `/admin/` resolves 200, including `/landing/_astro/*` and the vendored
  `/vendor/fontsource/*`.
- **The local AIO rebuild tree already contains the whole unified product.**
  Before "porting" the landing or admin surfaces, check
  `~/migrate/projects/www-vonix-network-groundup-20261013` — `server/` is
  prod-parity (identical module list, 54/54 migrations) **plus**
  `public/landing/` (30 MB), `public/admin-ui/` (2.3 MB),
  `public/css/themes/nexus.css`, the live-rotator pages, and single-origin
  routing in `server/app.js` (~459 lines vs prod's 430). Enumerate the delta
  rather than assuming: `diff -rq <prod-clone>/server <AIO>/server` shows only
  `app.js`, `index.js` (one banner string), `db/index.js`, `auth/index.js`,
  `auth/twofa.js`, `discord/applications.js`, `pterodactyl/*`; `public/`
  differs by ~159 files (almost all landing + admin-ui) and **exactly one prod
  file is absent**: `css/components/bg.css`, the smoke-canvas rule the Nexus
  rebrand deletes on purpose. The real gap is history, not code — that tree has
  15 commits, **no git remote**, its base `b4ff4d5` is absent from the prod
  clone, and it carries none of the 2026-10-11/12 MintServers commits that are
  live on prod. Reconcile before cutover or a straight deploy drops those fixes.

### Verify layout claims with measured geometry, not a screenshot

"It leaves most of the screen empty" is a number, not an opinion. Before
claiming a layout fix, measure it — `getBoundingClientRect()` on the content
wrapper, the grid, and each panel, at three viewports (1440×900, 1920×1080,
1280×800). Report: grid height vs viewport height, dead space below the grid,
whether sibling panels are equal height, and whether anything overflows or
shifts the document (`scrollHeight > innerHeight`). `tests/probe-layout.js`
does this; run it before and after. In this codebase a `max-width`-capped,
top-aligned wrapper is the usual cause of a large dead band, and the fix is:
wrapper `min-height: calc(100dvh - var(--nx-shell-h))` + `display: flex;
flex-direction: column`, grid `flex: 1 1 auto; min-height: 0`, and
`height: 100%; align-self: stretch` on each panel so they match.

**A panel that fills its row still leaves a gap if it is not `stretch`-ed.**
`justify-content: center` on a child of a stretched grid only centres it inside
the child's own height — setting `height: 100%` on the card but leaving the
grid's `align-items` alone produced a 405px card in a 795px row. Measure the
card and the grid together; equal panel heights is the assertion that catches
this.

### Fixture-server gaps make real regressions invisible

The preview server is a fixture, so a surface it does not answer renders empty
and its layout problems cannot be seen. When a probe reports an unexpectedly
empty list or `rowCount: 0`, **fix the fixture before drawing any conclusion
about the UI** — otherwise you verify a CSS rule against a DOM that never
rendered. Serve the endpoint the surface actually reads, then re-measure and
say plainly which layer you verified (rule vs rendered rows) when you report.

### No-database preview lane (use this before claiming a UI change works)

`server/app.js` serves `/vendor/fontsource/*`, `/vendor/socket.io/*` and the
SPA shell — a plain `python3 -m http.server` on `public/` 404s all of them and
makes the page look broken. Use `tests/preview-server.js` instead: same
allowlist, SPA fallback, and the app's own `/api` shapes (`/api/settings`,
`/api/minecraft/servers`, `/servers/status/recent`, `/api/themes`, feed,
donations) backed by a fixed in-memory four-world fixture.

```bash
export LD_LIBRARY_PATH="$HOME/.hermes/cache/scratch/vonix-chromium-libs/root/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
node tests/preview-server.js 4180      # http://127.0.0.1:4180
node tests/probe-nexus.js              # tokens, fonts, rotator state, /live, world detail
node tests/probe-nav.js                # SPA nav across the four shell destinations
node tests/shoot.js                    # screenshots to ~/.hermes/cache/scratch/vonix-shots
node tests/shoot-auth.js               # the four auth surfaces + their form hooks
```

Export `LD_LIBRARY_PATH` in the same command as the node run — Playwright's
Chromium aborts with `libnspr4.so: cannot open shared object file` without it.
Read the returned screenshots with `vision_analyze` when the owner is judging
the look: it catches what a DOM dump does not (a stray filled block behind a
status dot, a stamp rendered outside its column, orange inline links on a
periwinkle page).

Contract tests: `tests/nexus-brand-contract.test.js` (no canvas, no mist UI,
graphite/periwinkle tokens, Inter, four-item Nexus nav) and
`tests/network-stage-contract.test.js` (live model honesty, server documents,
rotator wiring/index stepping).

## Hard facts

- **Node** `>=22.22.2 <23` (engines). Use nvm; the box's default Node may be newer and unsupported.
- **Postgres is mandatory.** See the migration hazard below.
- Secrets live only in `/etc/venary.env` (root:root 600), loaded by systemd
  `EnvironmentFile=`. Never copy it between machines; never print values.
  The repo's own `AGENTS.md` is the authoritative secret policy.
- Live env uses **split** `DB_HOST/DB_PORT/DB_USER/DB_NAME/DB_PASSWORD`, not a single URL.
- First boot with no `data/config.json` serves a setup wizard; `POST /api/setup/complete` seeds the superadmin. Setup email must pass `isEmail` (needs a real TLD — `dev@localhost` is rejected).

## Postgres-only migrations — the install-blocking hazard

5 of 54 migrations use Postgres-only SQL and **cannot run on SQLite**:
`018_velt_mcp`, `019_velt_wiki_fts_and_ptero_mapping`, `020_vonix_su_integration`,
`040_discord_member_snapshots`, `057_pterodactyl_multi_panel` (JSONB, TIMESTAMPTZ,
BIGSERIAL, TEXT[], pgcrypto, GIN/to_tsvector, `::` casts, `DROP...CASCADE`,
`ALTER COLUMN ... SET DEFAULT`).

Measured: **Postgres 54/54, SQLite 49/54.** The SQLite dev path drifted silently —
it has never been able to boot the full app on a fresh DB. Do not promise SQLite
parity; treat Postgres as required.

## Fresh-install migration-runner bugs (fix in `server/db/index.js`)

These are invisible on the live server (migrated incrementally over months) but
fatal to a clean install. If a fresh install dies mid-migration, check for them:

1. **No idempotent-replay tolerance.** `schema.sql` already defines columns early
   migrations re-add via `ALTER TABLE ADD COLUMN` (001 re-adds `totp_secret`),
   so a fresh DB throws `duplicate column`. Fix: swallow already-exists errors.
2. **Postgres aborts the whole migration transaction** on any failed statement
   ("current transaction is aborted"). A tolerated error must be rolled back to a
   **SAVEPOINT** or every later statement/migration dies. Wrap each statement in
   `SAVEPOINT` / `ROLLBACK TO SAVEPOINT`. A probe that runs statements *outside*
   a tx will falsely pass — always probe through `tx()`.
3. **`DROP TABLE ... CASCADE` is PG-only.** Strip it for the SQLite adapter.

Detector: SQLSTATE 42701/42P07/42P06, or message contains `duplicate column` /
`already exists` / `duplicate key name`.

## Rootless local Postgres (no sudo, no Docker)

`npm i -D embedded-postgres` ships trimmed PG binaries (initdb, postgres, pg_ctl
only — **no psql/createdb**). Binaries land under
`node_modules/@embedded-postgres/linux-x64/native/`; the postinstall symlink step
may be skipped — run `node scripts/hydrate-symlinks.js` from that package.

```bash
PGBIN="$(pwd)/node_modules/@embedded-postgres/linux-x64/native/bin"
export LD_LIBRARY_PATH="$(pwd)/node_modules/@embedded-postgres/linux-x64/native/lib:$LD_LIBRARY_PATH"
"$PGBIN/initdb" -D ~/pgdata -U venary --auth=trust -E UTF8
"$PGBIN/postgres" -D ~/pgdata -p 5433 -k /tmp   # run in background
# create DB via node's pg client — there is no createdb binary
```

## Data migration (old server → new)

Live DB `venary_beta` on `webserver` (65.75.200.189): **1022 MB, 164 tables**,
but user data is tiny (186 users, 14 posts, 17 friendships, 12 donations,
5 mc_servers). Bulk = analytics: `mc_player_minutes` 510MB,
`discord_ticket_audit` 196MB, `velt_mc_items`/`velt_mc_recipes` 83+73MB
(**regenerable — skip**).

Two-tier: dump core tables data-only (`pg_dump --data-only --no-owner`), let the
app create schema on first boot, restore data into the migrated schema. Assets
(`data/ticket-attachments/` 140MB, `public/uploads/`, branding) move by rsync,
not SQL. `data/config.json` is **never** copied — recreate with fresh secrets
(new JWT secret invalidates all sessions, which is expected). Verify by exact
row-count read-back for the scoped tables, and compare database size/table
inventory separately. Do not use `pg_stat_user_tables.n_live_tup` as acceptance
because statistics can lag; run `count(*)` against both named databases. Matching
selected counts does not accept omitted analytics, attachments, or other tables.

## Fetching the private source without GitHub creds

Repos are private; anonymous `git clone` fails. The old server has an
authenticated clone — pull source over ssh/rsync from `/var/www/VenaryService`
with `--exclude node_modules --exclude .git --exclude 'data/config.json*'`.
**Always exclude `data/config.json`** — it holds live prod secrets.

## Docs shipped with the build

In-repo: `docs/DEPLOY-AIO.md`, `docs/DATA-MIGRATION.md`,
`docs/UX-REBRAND-PROPOSAL.md`, `docs/DEV-LOCAL.md`, `dev.sh`,
`deploy/venary.service`, `deploy/nginx/venary.network.conf`.

In this skill:
- `references/home-site-design-language.md` — the home site's route inventory and
  "Vonix Nexus" visual identity, for porting/redesigning the landing page.
- `references/vonix-unified-rebuild.md` — the `www-vonix-network` rebuild:
  workspace, owner-set design hierarchy, same-origin structure, live-layer
  routes, delegated-build workflow, test baseline.
- `references/nexus-ui-sweep.md` — where the old Venary look still hides
  (rail cards, `public/landing/` tokens, hardcoded palettes), the decorative
  motion to delete rather than re-theme, and the sweep order that works.
- `references/porting-static-frontends.md` — full recipe for folding a
  separately-built frontend into the service (asset namespacing, Vite base +
  router basename, route ordering, and the crawl-to-verify step).
- `references/discord-applications-and-channel-copy.md` — the `/apply` DM
  questionnaire as the runtime implements it, where each piece of applicant-facing
  copy is stored, and how to write/publish a "how to apply" channel post that
  matches reality.
- `references/discord-publishing-and-rules-channels.md` — writing/replacing a
  policy post (rules channel, help channel): reading every source, reconciling the
  published page against the live post, the post-first/delete-on-confirm sequence,
  and the revision-marker trick for the duplicate guard.

  Venary-bot depth lives on the server tree (see the owner notes below) — read it
  over ssh before touching a Discord subsystem.

## SPA router cross-site redirects (auth + minecraft)

`public/js/core/router.js` historically bounced users **off-host**:
`/login`,`/register`,`/forgot-password`,`/reset-password` → `vonix.network`, and
all `/minecraft/*` → `vonix.network/minecraft*`. These were correct when auth
then lived on the marketing site, and are the reason "Sign in" jumps away from
the social app.

The auth block is safe to delete because local routes + fragments already exist
(`auth-login`/`auth-register` in the route table; `public/pages/auth-login.html`,
`public/js/pages/auth-login.js`). Delete the redirect and the app serves them.

The `/minecraft/*` block was handled the same way once those surfaces were
ported into `public/landing/minecraft/`; if a future audit shows it re-added,
check whether the port regressed before removing it again.

Grep before editing: `grep -n 'vonix.network' public/js/core/router.js server/app.js`.
Legitimate cross-host links may remain (messenger, api, wiki) — do not blanket-remove.
When you do remove a redirect, the surface it pointed at must already be served
locally or you 404 it.

## Local dev preview

When the owner needs a visual preview before local Express/Postgres setup is ready, follow `references/local-preview-workflow.md`; label it static-only and verify its failed asset/API requests. Use the full local app workflow when interactive behavior or real data is needed.

### Ask before changing any account's password — dev DB included

When a demo/admin login is needed and the account already exists, **ask what
password to use or for permission to reset it** — do not silently UPDATE the
`password` column, even on a throwaway local DB. The user tracks their accounts
and reacts (correctly) to an unexplained credential change.

Safe path when a login is requested:
1. Inspect: `SELECT username, role FROM users` — the account may already exist
   with the wrong `role`, which is the actual blocker.
2. Promote role if that is what is missing (`UPDATE users SET role='superadmin'`)
   — a role change is reversible and is not a credential.
3. If a password truly must be set, say so and get a yes first. Note it is
   **dev-only** when you report it.

Distinguish the DBs explicitly when reporting: the local demo DB
(`venary_dev` on `127.0.0.1:5433`, created fresh, never restored from prod) vs
production (`venary_beta`, 186 users, untouched). State which one was modified.
Hashing scheme is bcrypt via `bcryptjs`; superadmin maps to the full permission
set (`PERMISSIONS.map(...)` in `server/services/admin-permissions.js`).

Run `./dev.sh` (nodemon: watches `server/` + `public/`, auto-reload, streams logs).
See `docs/DEV-LOCAL.md` for the rootless-Postgres steps and DB-reset recipe.

**The app refuses to bind non-loopback.** `server/services/startup-policy.js`
`resolveBindHost()` throws unless `VENARY_BIND_HOST` is `127.0.0.1` or `::1`.
This is a deliberate control — do NOT widen it to `0.0.0.0` to reach it from
Windows. Put access in front of loopback instead (mirrored WSL networking).

### WSL2 → Windows browser: use `127.0.0.1`, not `localhost`

With `networkingMode=mirrored` in `C:\Users\<user>\.wslconfig` (then
`wsl --shutdown`), Windows reaches WSL loopback ports. But the app listens on
IPv4 only, and Windows may resolve `localhost` to `::1` first →
`ERR_CONNECTION_REFUSED` while `127.0.0.1:3199` works. Verify from Windows with
`powershell.exe -Command "Invoke-WebRequest http://127.0.0.1:3199/health"`
before blaming the app. Also: the Postgres port (5433) is not HTTP — a browser
hitting it shows `ERR_EMPTY_RESPONSE` by design.

### Session cookie — host-bound, not hardcoded

The biggest sign-in bug in a unified deploy: `setSessionCookie` hardcoded
`Domain=.vonix.network` + `Secure`. On any other host (localhost, an IP) the
browser **silently refuses to store the cookie** — login returns 200 with a
token, but nothing is persisted, so the home gate and the admin SPA both see
"not logged in". Symptoms: "home + admin fail to use login correctly".

Fix (server/modules/auth/index.js): derive flags from the request —
- `Domain` set to the registrable parent (`.vonix.network`), not the bare host, only
  when the host is a real name under it; omit for `localhost`, IPs and single-label
  hosts so the cookie binds to the exact host. `Domain=<the same host>` shares nothing.
- `Secure` only when `req.secure` or `X-Forwarded-Proto: https`.
- keep `HttpOnly; SameSite=Lax`.
- thread `req` into `setSessionCookie(req,res,token)` / `clearSessionCookie(req,res)`.

Verify by inspecting the `Set-Cookie` header for three cases: bare IP (no
Domain/Secure), `Host: vonix.network` (Domain set), + `X-Forwarded-Proto:https`
(Secure added). Then confirm login→home shows the app, logout→home shows landing.

### Sharing that session with a sibling subdomain: the return leg and the transition

Widening `Domain` is only half of cross-subdomain sign-in. Two things bite after
it, both measured:

- **The post-login redirect rejects the destination and says nothing.**
  `public/js/auth.js`'s `nextUrl()` honours a `next` only when it starts with `/`
  and not `//` — correct against open redirects, but it means
  `?next=https://<sibling>/` is silently discarded and the visitor lands on
  `/messenger/` after a *successful* login. The symptom reads as "login is broken",
  so check the destination rule before touching the credentials. Fix with an
  exact-host allowlist, not a prefix or substring test:

  ```js
  const NEXT_HOSTS = ["mcp.vonix.network"];
  function nextUrl() {
    const next = new URLSearchParams(location.search).get("next");
    if (next && next.startsWith("/") && !next.startsWith("//")) return next;
    if (next) {
      try {
        const u = new URL(next);
        if (u.protocol === "https:" && !u.username && !u.password &&
            !u.port && NEXT_HOSTS.includes(u.hostname)) return u.toString();
      } catch (_) {}
    }
    return "/messenger/";
  }
  ```

  Re-run the guard's own cases after editing: `http://`, a port, userinfo
  (`https://mcp.example@evil.example/`), protocol-relative `//evil.example` and
  `javascript:` must all still fall back. A relative path must stay untouched.
- **Sessions issued before the widening do not follow it — migrate them on read.**
  The `Domain` attribute is fixed when the cookie is written, so an already-
  signed-in browser keeps a host-only cookie and never presents it to the
  subdomain. Telling the owner to "sign out and in once" is a workaround, not a
  fix, and the signed-in visitor cannot even reach the login form to do it: the
  page short-circuits them straight back to the destination. Re-issue the cookie
  from an authenticated **read** endpoint every signed-in page already calls
  (`GET /api/auth/me` is the natural one): re-state the same token with the
  shared `Domain`. It upgrades in place, is idempotent for a browser that already
  has the scoped copy, and must mint nothing for an unauthenticated call.
  ```rust
  // in the /me handler, only when a session was actually resolved
  if let Some(token) = cookie_of(&headers) {
      if let Some(d) = cookie_domain(&headers) {        // None for loopback/IP
          res.headers_mut().append(SET_COOKIE,
              session_cookie(&token, is_https(&headers), Some(&d)));
      }
  }
  ```
- **A browser can hold BOTH cookies and sends both.** After the upgrade there are
  two `vonix_session` entries — the stale host-only one and the new scoped one —
  and a parser that returns the *first* match lets the stale value shadow a live
  session, so every API call answers 401 while the visitor is genuinely signed in
  ("login works but the dashboard says signed out"). Collect **every** value and
  return the first that resolves; a header of only-unknown or only-expired values
  is still 401. Test both orderings, because Chrome's order is not guaranteed.
- When probing this without a password: insert a throwaway row into `sessions`
  with the shape the real login writes, present the cookie to both hosts, require
  the **same account id** from each, then delete the row. That proves the server
  legs; only a real sign-in proves the browser ones. To prove the *browser* leg
  without a password, drive headless Chrome over CDP: set only the host-only
  cookie, load the sibling, click through `/login?next=…`, then assert the second
  cookie exists with the parent domain and the page shows the signed-in state.

When the change is in a JS asset the binary embeds (`crates/web/web/*.js` served
by `include_str!` with a `?v=` content hash), rebuild and then assert the hash:
`curl /auth.js | sha256sum` prefix must equal `sha256sum crates/web/web/auth.js`,
and the login page must reference that same `?v=`. A deployed binary serving an
old bundle is the common failure and looks exactly like a code bug.

### Two traps that take the live admin/api offline

**Never `require()` a service module in the live tree as root.** Running
`node -e "require('./server/modules/admin/x')"` (a route-contract check, say) as
root pulls in `services/logger` → `file-stream-rotator`, which **creates today's
dated log files at import time**: `data/logs/{combined,error,security}-<date>.log`
land `root:root`. The service then runs as user `venary` and gets `EACCES` opening
`combined-<date>.log` → exits 1 → systemd retries → `Start request repeated too
quickly` → **the whole site is down**, with an error that looks unrelated to your
change. Recovery and prevention: `chown -R venary:venary
/var/www/VenaryService/data/logs`, restart, and run such checks as the service
user (`sudo -u venary node -e …`) if at all.

**Admin UI changes need a build, and the build needs `npm ci` first.**
`admin-mui/node_modules` is absent on the server and `dist` drifts behind `src`,
so editing a page alone changes nothing. Path, from `/var/www/VenaryService`:
`npm run admin:install` → `npm run admin:build` → `npm run admin:verify-prod`
(node must satisfy `>=22.22.2 <23`). `dist/` is served by `express.static`, so
**UI-only changes need no service restart** — only server-side JS does. Builds run
as root, so `dist/assets` ends up root-owned; that is how the live tree already
looks and is fine for a read-only static serve.

### Rotating `JWT_SECRET` can silently kill every OIDC login

`server/modules/auth/oidc/keys.js` wraps the RSA signing key with a KEK taken from
`Config('oidc.kek')`, else `OIDC_KEK`, else `sha256('oidc-kek-fallback:' + JWT_SECRET)`.
When the first two are unset, **rotating `JWT_SECRET` makes the stored key
undecryptable**: no boot error, no session change, just `Unsupported state or
unable to authenticate data` on the first request that touches the private key.

- `issueTokens()` decrypts before signing and signs **both** the access token and
the ID token, so one dead key stops **every** OIDC client on the host — not only
the one you were asked about. Read `/oauth/jwks` first: it is the cheapest probe of
the same material, and its 500 is unambiguous.
- The authorization code is marked `used_at` **before** the exchange signs, so a
retry answers `code already used`. Users are stuck and the second error names a
different problem from the first.
- Journal `grep -c` counts your own probes. Check first and last timestamps before
quoting a count as history, and do not infer user impact from an empty journal —
the path is only walked when somebody signs in.
- Adding a new app to this estate is **registering an `oauth_clients` row**
  (public client, PKCE, exact `redirect_uris`), not writing a second login. New
  `ten_…` tenant namespaces beside a site-account identity create two disjoint
  workspaces for the same person.
- **A first-party service on the same estate is not a new app**: it reuses the
  site session. A subdomain needs `Domain=.vonix.network` on the session cookie
  at issue time and reads `sessions` read-only (`expires_ts > now`), keyed by the
  site account id. Standing up an authorization-code flow for a dashboard in the
  same repo is a second login under another name, and the owner rejects it as such.
  The MCP dashboard is the worked example; its service map and probes are in the
  `vonix-mcp-live-data-integrity` skill.

Diagnosis, the offline candidate sweep (print filenames, never secrets), and
rotation order: `references/oidc-provider-key-recovery.md`.

### Privileged agent control from the admin (loopback HMAC pattern)

Venary is deliberately unprivileged: it cannot read `/etc/nyx.env`, cannot write
`/opt/nyx/etc/nyx.yaml`, has no sudo. When the admin UI must change another
service's settings or restart it, do NOT widen Venary (sudoers, group-readable
secrets). Run a small **root-owned service bound to 127.0.0.1** and sign every
request with an HMAC key shared out-of-band:

- unit `nyx-control.service`: root, `EnvironmentFile=/etc/nyx.env` +
  `/etc/nyx-control.env`, `ProtectSystem=full`, `ReadWritePaths=` the exact dirs
  it must write;
- `/opt/nyx/bin/nyx-control.py`: canonical
  `METHOD\nPATH\nsha256hex(body)\ntimestamp`, `X-Nyx-*` headers, ±60s replay
  window, constant-time compare (same scheme as the Velt MCP);
- key in `/etc/nyx-control.env` (0600 root) **and** `/etc/venary.env` for the
  proxy module — neither the browser nor the audit chain ever sees it;
- `server/modules/admin/nyx.js`: reads need `settings.read`, mutations need
  `settings.edit` + `requireSuperAdmin`, every mutation is audited, and secret
  VALUES pass through and are never logged or audited;
- mount in `server/app.js`: `app.use('/api/admin/nyx',
  require('./modules/admin/nyx'))` beside the discord/velt sub-routers (the
  generic `/api/admin` router has no `/nyx/*` route, so order is safe).

Write settings as **comment-preserving textual edits**, then re-parse with the
service's OWN loader and restore a backup if the file stops parsing — never
round-trip a heavily-commented YAML through a generic dumper.

Three traps measured on this pattern, all of which looked like "the panel is
half-working" rather than like a sandbox problem:

- **`ProtectSystem=full` silently makes `/etc` unwritable and ignores
  `ReadWritePaths=/etc`.** Writes die with `[Errno 30] Read-only file system`.
  A service with `full` can still write the paths it was given under `/opt/...`,
  so config writes succeed while every env/secret write 500s. Use
  **`ProtectSystem=strict`** plus `ReadWritePaths=` listing exactly the writable
  paths — measured writable where `full` was not. Confirm any sandbox shape in
  isolation before trusting it:
  `systemd-run --pipe -q --wait --property=ProtectSystem=… \
   --property=ReadWritePaths=… /bin/sh -c 'touch /etc/probe'`.
- **A control-plane code change needs the control service restarted.** The daemon
  validates requests against the settings schema it loaded at start, so a
  newly-added knob is rejected as `not editable` until `systemctl restart` — the
  deployed file being new is not enough.
- **Log the exception message and origin frame, not just its type.** A bare
  `OSError` in the audit chain and a bare 500 in the browser make an operator
  debug blind; `message` + `file:line in func` turns the same incident into a
  one-line diagnosis.

## The live Venary admin (admin.vonix.network) — tree map for panel work

Before editing any admin surface, pin the live tree rather than inferring it:

- **Frontend:** `/var/www/VenaryService/admin-mui` — Astro/Vite + MUI
  (DataGrid, React Query), pages in `src/pages/`, shared UI in
  `src/components/ui`. Live root is `admin-mui/dist`; the vhost is
  `/etc/nginx/sites-enabled/admin.vonix.network` (proxies `/api/` to
  `127.0.0.1:3199`).
- **Backend:** `/var/www/VenaryService/server/modules/<name>/index.js` — one
  module per domain (`admin`, `minecraft`, `pterodactyl`, `discord`, `tickets`, …).
- **Repo:** private `Vonix-Network/Venary2`, branch `canonical-live-20260825`.
  The working tree is routinely **dirty** (unrelated modified/untracked files,
  rollback dirs like `.dist-rollback-*`); preserve those, scope edits to the
  files you touch, and never `git add -A`.

Existing Minecraft/control-center surfaces already present (extend these, do not
re-create): `MinecraftServers.tsx` (DataGrid list — address/port, status pill,
player count), `MinecraftServerEditor.tsx`, `MinecraftDashboard.tsx`,
`MinecraftOps.tsx`, `MinecraftRamProtection.tsx`, `MinecraftScheduledActions.tsx`.
The `pterodactyl` backend module is the panel client (per-panel credentials, the
stock client API). A **new panel provider that has no usable client API key**
(for example a host reachable only via browser SSO) cannot be added by pointing
this module at a `ptlc_` key — decide explicitly between a collector that
ingests state into the DB/API (read-only, fragile) and a first-class sibling
module (more work, cleaner). Do not present a scrape lane as a supported panel
integration without saying which it is.

## Working with this owner (Vibegon / Pargon)

- **Never change a credential without asking first** — password, token, or key,
  even on a local dev DB. Ask which password to use, or trigger the app's own
  reset flow. (Learned by resetting the owner's local account password unasked.)
- **Treat a "replace this" request as authorize-the-new, never as
destroy-the-old.** When asked to redo an existing artifact that is someone's own
  work — a channel post, a rules message, a published page — build and publish the
  **replacement** first, then stop and list the exact ids that would be removed.
  Delete only on an explicit confirm. Invert the sequence and the only copy is
gone. This is doubly true for a channel other people may be reading when the
  removal lands.
- **When one aligned answer arrives, act on it — do not re-ask its siblings.** If
  a batched question set comes back with one option chosen and the rest blank
  (the owner answered the part he cared about), take that as a scope and run. Do
  not put the unanswered questions back in front of him. Ask a single crisp
  follow-up only when the unanswered item is a genuine fork you cannot infer, and
  otherwise state the assumption in the report. The owner answers fast and terse;
  a prompt chain is the failure mode, not a cancel.
- **Check the answer's BLAST RADIUS before asking an open-ended question.** The
  owner answers fast and terse; a loose menu invites a one-line reply that reads
  ambiguously against it. When he answers with a scope ("staff applications"), take
  it at face value and stop offering the wider one. When the reply is still
  ambiguous, ask exactly ONE crisp, closed question rather than re-offering the
  menu — a chain of clarifies is the failure, not a cancel. If a partial answer
  leaves a decision you cannot infer, proceed on the interpreted scope and state
  the assumption in the report instead of blocking on another prompt.
- **Local Hermes skills are NOT the Venary/Vonix knowledge base.** The platform's
  operating skills (Venary Discord bot, admin API, Minecraft ops, Vonix network)
  live on the SERVER at `/root/.hermes/skills/vonix/` — read them over ssh. The
  local skill library has no `vonix/` tree, so a `skills_list` local miss is not
  evidence the knowledge is absent: check the server tree before concluding
  anything about how a Vonix subsystem works.
- **This owner's own prose is exempt from the style rules he sets for others.**
  When asked to apply a copy standard (complete sentences, correct grammar and
  punctuation) to applicant- or member-facing text, do NOT silently rewrite his
  reported messages, stored intro/completion copy, or existing channel posts to
  match it. Restate the rule in the new copy and flag the legacy text as an
  optional follow-up. Rewriting his words unasked is a correction he did not ask
  for.
- **Test after every change; never assume.** The owner explicitly asks for this.
  Do not claim a route/endpoint works without curling it. Do not infer state
  (e.g. "you registered this account") from timestamps — verify or say unknown.
- **Stay on the named priority.** When the owner says "prioritise X", plumbing
  and bug-fixes must not consume the session while X goes untouched.
- **A reported defect is a work order, not a discussion.** When the owner points
  at something wrong — a screenshot, "these look weird", "this isn't the X
  login" — go fix it and add it to the running task list; do not ask whether he
  wants it fixed or stop at describing the cause. He has said so explicitly: a
  report means start it or add it to tasks. A wrong-looking thing described
  instead of repaired reads as stalling.
- **Report a multi-item task list as one list with honest per-item state**
  (done / open), and keep items on it across turns until they are done. He
  accumulates defects and expects you to hold them, not to rediscover them.
  **A new request landing mid-task is an ADDITION, not a replacement** — when he
  says "that's on top of other work," he means keep the in-flight item queued and
  add the new one; do not silently drop or reorder the earlier work. Record new
  asks durably (memory/task list) so they survive the session.
- **A correction about the TARGET is a scope correction, not a restart.** When he
  narrows a request ("on admin.vonix.network," "on the old server," "target the
  specific version"), fold the constraint into the plan you are already building —
  he is aiming you, not asking you to throw the work away. Confirm the narrowed
  target in one line and continue.
- **Use the exact tool and model the owner names** (a specific CLI, an exact
  model version, "headless"): don't silently substitute another agent, an older
  model, or an interactive run — pin the named version, run it the way he asked,
  and verify its output yourself.
- Report **verified vs assumed** separately, in plain terms.

## AIO stand-up on a fresh VPS — proven order and the traps

Worked end-to-end on 162.35.98.134 (Ubuntu 26.04, 1 vCPU / 1.6 GB). Order:

1. `nginx postgresql-18 postgresql-18-pgvector certbot
   python3-certbot-dns-cloudflare python3-certbot-nginx fail2ban rsync jq ufw`.
2. Node **v22.23.1** tarball into `/opt/node` (do NOT `apt install nodejs` —
   the distro major violates `engines: >=22.22.2 <23`). Symlink into
   `/usr/local/bin`. Verify `/opt/node/bin/node -v` **and** `command -v node`
   after the install command returns — a long `apt-get && curl && tar` chain
   keeps running after the tool call returns, so poll before concluding failure.
3. `adduser --system --group --home /var/www/VenaryService venary`, role + DB,
   then extensions **before** first boot: `CREATE EXTENSION vector, pg_trgm,
   pgcrypto`. Migration 018 aborts without them.
4. Ship the tree with a **secret-scrubbed** tarball (`--exclude data/config.json
   --exclude 'data/config.json.*' --exclude data/logs --exclude 'data/*.db*'
   --exclude data/ticket-attachments`), then scan the archive listing for
   `.env|config.json|.pem|.key|id_*` before sending.
5. `/etc/venary.env` root:root 600 with split `DB_*` + `JWT_SECRET`. Generate
   values on the target box; never print them. Set the role password in the
   same block so the two cannot drift.
6. Seed `data/config.json` as `{"setupComplete": true, "siteName": "..."}` —
   **omit the `database` key entirely**. `Config.getDatabaseConfig()` checks env
   first, but an explicit `connectionString` in config.json overrides it.
7. Boot, then verify the fresh-install path is what you think it is.

### Sealing-key operations must run with the SERVICE's secret environment

Rotating or generating an OIDC/AES key by `sudo -u venary node script.js` is a
trap: `sudo` drops the `EnvironmentFile` the unit loads. `keys.js` falls back to
`sha256('oidc-kek-fallback:' + JWT_SECRET)` and, with no JWT_SECRET either, to a
hardcoded dev secret — so the new key is sealed with a KEK the service can never
reproduce. The write succeeds, `getActiveKey()` in the same process succeeds
(it just used that KEK), and the failure only appears when the **service** tries
to read it: `Unsupported state or unable to authenticate data` at `decryptPem`,
which in a token path is an uncaught rejection that **crashes the process**.

Always pass the secret vars through explicitly and refuse to run without them:

```bash
set -a; . /etc/venary.env; set +a
exec sudo -u venary env DB_HOST="$DB_HOST" DB_PORT="$DB_PORT" DB_USER="$DB_USER" \
    DB_NAME="$DB_NAME" DB_PASSWORD="$DB_PASSWORD" \
    OIDC_KEK="${OIDC_KEK:-}" JWT_SECRET="${JWT_SECRET:-}" node script.js
```

Then prove it from the *service's* side, not the script's: call `getActiveKey()`
in a second process started the same way, or hit an endpoint that signs. A key
that decrypts only inside the process that created it is a trap.

Also: `Config.getDatabaseConfig()` returns a connection string with a literal
`***` password on this codebase, so `db.init(Config.getDatabaseConfig())` cannot
connect — compose the URL from the split `DB_*` vars yourself.

**Do not hand-retire AND call `rotateKey()` in the same run.** `rotateKey()` picks
whatever is *currently newest live* and retires that, so a manual `UPDATE … SET
retired_at` first, followed by `rotateKey()`, can retire the key you just minted
and leave the row you meant to replace still `LIVE` — everything keeps failing.
Let the helper own the rotation, or do all of it by hand; never both. After any
rotation, read the table back and assert **exactly one** row has
`retired_at IS NULL` and that its `kid` is the one that just signed.

**PKCE verifiers are 43–128 characters.** A shorter test verifier is rejected
before the hash comparison runs and reports `invalid_grant: PKCE verifier
mismatch`, which reads as a wrong challenge rather than a malformed verifier.
Generate 43+ chars from `[A-Za-z0-9-._~]` when probing the token endpoint.

### The `***` in a connection string is a redaction, not a bug

`server/config/index.js` composes `postgres://${dbUser}:***@...` — a literal
`***` sits in the source on **prod too**. Do not "fix" it and do not conclude
DB auth is broken from it. Prove the connection instead: the app holds live
connections to the DB, and `/health` flips to `{"status":"degraded"}` the
moment Postgres stops (verified by stopping PG with nothing public yet).

### Migration count vs table count

The runner splits each migration file on `;` and records one row per **file**.
Measured on a clean DB: **54 migration files → 54 rows**, and those produced
143 tables + 1 view (144 `information_schema.tables`). A table-count read
mid-boot returns a lower number — it is a partial read, not a growing schema.
Confirm idempotency the right way: capture the table list, restart twice, and
`diff` — identical means replay is safe.

### The asset-location redirect loop (fix this in the shipped conf)

`deploy/nginx/venary-aio-single-vhost.conf` gives `/admin/assets/` and
`/landing/_astro/` only `proxy_set_header Host`. nginx terminates TLS and
proxies over **plain HTTP**, so the app's production force-HTTPS middleware
sees a non-secure request and 301s the asset URL **to itself** — an infinite
loop on every admin and landing CSS/JS while the HTML itself returns 200.

Every location in that conf needs `X-Forwarded-Proto $scheme` (plus
`X-Real-IP`, optionally the `CF-*` headers). Confirm with a headerless curl:
`curl -sk -H 'Host: admin.vonix.network' https://127.0.0.1/admin/assets/<f>.js`
must return 200, not 301. Then crawl each surface's real refs and assert <400.

### Self-signed origin cert covers the stand-up window

Cloudflare-proxied hostnames resolve to the old box, so certbot's HTTP-01
cannot validate yet. Generate a self-signed cert with
`-addext "subjectAltName=DNS:<apex>,DNS:*.vonix.network"` into
`/etc/nginx/tls/`, point the ONE vhost at it, and use `server_name` with all
the hostnames plus `listen 443 ssl default_server` so a direct-IP hit works.
This tests every hostname locally (`curl -H 'Host: ...' https://127.0.0.1/`)
without touching DNS. Swap for a Cloudflare origin cert at cutover — Full
(strict) rejects self-signed.

### Small-box Postgres tuning

Ship `/etc/postgresql/18/main/conf.d/vonix-small.conf` rather than editing the
stock file: `shared_buffers 256MB`, `effective_cache_size 768MB`,
`max_connections 50`, `work_mem 4MB`, `maintenance_work_mem 64MB`,
`random_page_cost 1.1`. Measured steady state on 1.6 GB: app ~118 MB RSS,
PG ~241 MB, nginx ~21 MB.

### Verify each hostname against its own surface, not just a 200

All four aliases hitting one upstream means `/` returns 200 for every host.
That is not proof. Assert per-host content: the **guest** landing needs
`Accept: text/html` (without it the landing route falls through to the app
shell; `curl -H 'Host: vonix.network' https://127.0.0.1/` with no Accept header
returns the SPA, which reads as a routing bug and is not one), a session cookie
flips `/` to the app, `admin.` 301s `/` → `/admin`, and `api.` answers JSON on
`/api/settings`.

### Boot-order resilience is already good — test it, do not assume

With Postgres down at boot: service stays `active`, `/health` returns
`degraded` (200), and it self-heals when PG returns without a restart. Prove
it by stopping PG under the live app.

## Ported-bundle pitfalls (landing / admin)

Both were built as *separate origins* and carry baked-in host assumptions.
Symptoms are silent (CORS failures, 404s) and only appear in a real browser.

1. **CSP blocks Google Fonts.** The landing requests `fonts.googleapis.com`
   but the app's CSP is `style-src 'self'`, so the fonts silently fall back.
   Fix: swap those `<link>`s for the self-hosted `/vendor/fontsource/*` CSS the
   app already serves (families must be added to `vendorFontFamilies` in
   server/app.js — it is an explicit allowlist).
2. **Absolute API hosts.** The landing config baked `apiBase:"/api"`
   and derived `kt="/api"` *inside its own bundle*, then did
   `fetch(`${kt}${path}`)` where `path` ALREADY starts with `/api` →
   `/api/api/...`. Set the prefix to `""` (empty), NOT `/api`.
   `https://social.vonix.network` in the same const needs `""` too.
   Grep the bundle for `="/api/auth",<x>="/api"`; the const lives in
   `_astro/auth.*.js`.
3. **Do NOT hand-edit minified bundles structurally.** A regex that rewrote
   `fetch(`${rt}${a}`)` → `fetch(a)` broke hydration with
   `SyntaxError: Identifier 'U' has already been declared`. Edit **string
   literal values only**, keep variable names and structure identical, then
   `node --check` AND reload in a browser.
4. **Verify in a browser, always.** HTTP 200 on every endpoint is NOT proof —
   client-side routing and hydration fail independently of server responses.

## Browser testing setup (no root needed)

`npx playwright install chromium` needs system libs. Rootless workaround:

```bash
cd /tmp && apt-get download libnspr4 libnss3 libasound2t64
mkdir -p ~/local-libs && cd ~/local-libs
for p in /tmp/libn*.deb /tmp/libasound2*.deb; do dpkg-deb -x "$p" .; done
export LD_LIBRARY_PATH="$HOME/local-libs/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
```

Then run `node tests/e2e-admin.js` (15 real-browser steps: guest landing,
login+cookie, authenticated home, /admin dashboard, deep routes, refresh-stays-
signed-in, minecraft/donations/feed/profile). Reusable probes:
`tests/probe-login.js`, `tests/probe-design.js`, `tests/probe-fonts.js`.

## Theme system facts

Setting only the CSS file does nothing. The default is hardcoded in SIX spots
on the rebuilt tree and any one of them silently reverts you:
1. `public/index.html` `<html data-theme=...>`
2. `public/index.html` `<link id="theme-stylesheet">` href
3. the pre-paint inline script's `|| 'nexus'` fallback AND its `CHROME` map
4. `public/js/components/theme-picker.js` — `THEME_CHROME`, `DEFAULT_CHROME`,
   the fallback list, and the `STORAGE` default
5. `public/messenger.html` — its own pre-paint `data-theme` + stylesheet
6. `public/setup.html` + `public/js/pages/settings.js` — wizard theme and the
   `|| 'nexus'` display fallback

Prefer `patch` over `perl -pi` for these — a blanket regex corrupted a line into
`getItem('venary_theme') ? 'nexus'` (missing the `||`).

Themes are **auto-discovered** from `public/css/themes/*.css` (server module
`themes/index.js`), so a new theme file is picked up with no route change.
Interpreting a theme's *look*: the base `public/css/base/tokens.css` styles
every `a` with `--accent-2`, which on nexus is the warm signal colour — a
graphite/periwinkle page full of orange inline links means nobody overrode
`:root[data-theme='nexus'] a { color: var(--accent) }`.

## Design language — take tokens from the LIVE reference, never guess

The authoritative Vonix design is the **live `vonix.network` site (VONIX Nexus)**
and its export copy. For the `www-vonix-network` rebuild this is the product,
design, and content reference; Venary2 is an implementation/runtime baseline
only, and its old public UI is rejected as a design reference — replace, don't
preserve it (`references/vonix-unified-rebuild.md`).
Read its computed CSS vars (`--vn-*`) before writing any theme. Values as
measured off the live export — the app's nexus theme derives from these:

```
graphite   #0b0d11   surfaces #14181f / #1b2129 / #242b35
text       #f3f5f8 / #aab2bd
accent     #6e88e6 (periwinkle)   warm signal #d48970
branded violet gradient linear-gradient(135deg,#7c3aed,#a78bfa,#c084fc)
fonts: Inter (display AND body) / JetBrains Mono  — all already vendored
```

`--vn-accent-2` is violet, NOT the warm colour: the live site redefines its
`--vn-mode-*` ramp per colourway, and the values previously recorded here
(`#15181d`, `#1d2229`, `#7b90d4`) were the wrong mode. Re-read the live computed
vars rather than trusting a table — a wrong base token silently propagates
through every surface you build on it.

The app theme implementing this is `public/css/themes/nexus.css` (data-theme
`nexus`, the default). Nav is a top bar: `Worlds · Ranks · Social · Donations` —
**Social is a tab in that shell, not a separately-themed app.**

LESSON: when the owner names a design reference, use THAT reference. Do not
substitute a different site you happened to look at later (a tectonicagents.net
warm red-orange theme was built by mistake and had to be reverted).

## Branding / UX facts

- In the shipped Venary-era app the product name is **Venary**; `vonix.network`
  = marketing, `social.vonix.network` = app, `admin.vonix.network` = ops. The
  SPA shell's `<title>` and manifest used to say "Vonix Social" — fix whenever
  touching that tree. The `www-vonix-network` rebuild retires the Venary naming:
  brand is **Vonix** throughout (`references/vonix-unified-rebuild.md`).

## Unified single-vhost / single-service model

Target architecture: **one vhost, one service, one port**. All surfaces are
paths on the same origin — no host detection, no cross-subdomain redirects:

| Path | Serves |
|---|---|
| `/` | marketing landing (guests) or app feed (signed in, cookie present) |
| `/login /register /forgot-password /reset-password` | app auth (routed locally) |
| `/feed /profile /forum /messenger /donations /games …` | the social app |
| `/admin/*` | admin dashboard (MUI SPA) |
| `/api/*`, `/socket.io/` | JSON API + websockets |
| `/minecraft/*`, `/about`, `/donations`, `/status`, `/support`, `/social`, `/legal/*` | ported landing site |

### Ported static surfaces (landing + admin)

Both were separate projects with **root-absolute asset paths** that collide
with the app's own `/assets`. Port them by namespacing:

- Landing: copy home `dist/` → `public/landing/`; rewrite `/_astro/`→`/landing/_astro/`,
  `/assets/`→`/landing/assets/`, `/icons/`, `/data/`. Serve via explicit routes
  BEFORE the SPA catch-all `app.get('*')`.
- Admin: build with `VITE_BUILD_BASE=/admin/ VITE_ROUTER_BASE=/admin VITE_API_BASE=`
  (empty API base ⇒ same-origin `/api`). Vite `base` rewrites asset URLs; the
  React Router needs `basename={import.meta.env.VITE_ROUTER_BASE}`.

### Redirect bugs to check whenever consolidating

Host-based legacy-subdomain rewrites must be scoped to **page navigations only** — an unscoped rewrite
sends the SPA's same-origin `/api/*` calls to `/admin/api/*`, which the vhost answers with the SPA shell
(HTML where JSON is expected). That is the `admin.vonix.network` "broken on the new host" failure. It is
usually accompanied by a **second** fault: the vhost's `try_files … /index.html` also swallows the auth
path, so the SPA's `/login` href returns the admin shell and sign-in silently loops (401 → /login → SPA).
Both, plus the 500 you get if you naively proxy that path back to the app, are covered in
`references/admin-host-auth-path-routing.md`; the API-path guard is in
`references/host-redirect-api-path-guard.md`.

Cross-site hops baked into shipped code — grep for the domain and remove:
1. **SPA router** bounced `/login`,`/register` to `vonix.network` (old arch).
2. **Admin bundle** had `const MAIN_SITE = 'https://vonix.network'` used for
   sign-in/logout hrefs — set to `''` (same-origin, keeps the session cookie).
3. Minecraft/account paths redirected to the home site.
After removing, verify: guest `/` = landing, signed-in `/` = app, `/login` local,
admin sign-in stays on-origin. Note `__fixtures__` mock strings are cosmetic.

### Branding / contrast
- Brand is **config-driven**: `settings.siteName` overrides `document.title` and
  any `[data-role="brand"]` element at runtime (`public/js/core/app.js`). Changing
  markup alone is not enough — set it in `data/config.json` too. Defaults live in
  `server/config/defaults.js` (`siteName: 'Venary'`).
- **Contrast:** all 12 themes' `--text-muted`/`--text-3` were below WCAG AA
  (as low as 2.16:1). Fixed by brightening along each theme's own hue until
  >=4.5 on bg-1 and bg-3. Any new theme must pass this check; script pattern:
  convert hex->HSL, raise L in 0.005 steps, test contrast, emit hex.
- Empty states: use the shared `.empty-state` component in `tokens.css`
  (`__body/__icon/__title/__text/__actions`). Make copy **filter-aware** —
  a generic "No posts yet" misleads on scoped tabs (Friends/Popular).
- The feed's `toggleEmpty()` in `public/js/pages/feed.js` is where feed empty
  copy lives.

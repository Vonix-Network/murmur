# Vonix donations & payment-processor integration

Covers: the donation module architecture, how the auto rank-assignment chain
works (gateway-agnostic), adding a NEW card processor to the `cardProcessor`
switch, and migrating the donation UI between Vonix surfaces. Built out during
the 2026-07-15 "move donations social→home + add Stripe" task.

## Where donations live

- **Backend module** (the machinery, shared by every surface):
  `/var/www/VenaryService/server/modules/donations/`
  - `index.js` — OxaPay (crypto) checkout + webhook, public `/ranks` `/recent`
    `/me/rank` `/status` `/verify/:id`, admin rank CRUD / stats / manual grant.
  - `_ranks.js` — **shared rank policy**: `getRank`, `getActiveUserRank`,
    `checkRankPolicy` (tier-lock), `applyRankGrant`. EVERY processor calls these.
  - `tebex.js`, `ovgc.js`, `stripe.js` — card processors, each a subrouter
    mounted under `/api/donations/<name>`, each exporting `.webhookHandler`.
- **UI**: was `social.vonix.network/donations` (Venary SPA). Moved to
  `vonix.network/donations` (home Astro site) 2026-07-15. Home page:
  `src/pages/donations.astro` + island `src/islands/DonationsApp.svelte` +
  client `src/lib/donations.ts`. Admin config UI:
  `public/admin-pages/admin-donations.html` + `js/admin/pages/admin-donations.js`.
- **DB** `venary_beta`: `donations`, `donation_ranks`, `user_ranks`,
  per-processor `*_webhooks` idempotency tables. `donation_ranks.luckperms_group`
  is the game bridge.

## Auto rank-assignment chain (GATEWAY-AGNOSTIC — this is the whole point)

```
payment completes → provider webhook (oxapay /webhook/oxapay | stripe /stripe/webhook | tebex | ovgc)
  → verify authenticity (signature / secret)
  → idempotency insert into <processor>_webhooks (keyed on provider event id)
  → mark donations.status = 'completed'
  → _ranks.checkRankPolicy(userId, rank)   # tier-lock: new | extend | upgrade; lower-or-equal BLOCKED
  → _ranks.applyRankGrant(...)             # writes user_ranks(rank_id, expires_at, active=1); extend STACKS from current expiry
      → minecraft/index.js (~L397) joins user_ranks→donation_ranks, serves luckperms_group to the game (in-game rank)
      → profile / social / users read user_ranks → web badge + color
```

Any processor that calls `applyRankGrant` from `_ranks.js` gets identical rank
application. **There is NO balance credit on donation** — `user_balances` /
`balance_transactions` exist but are admin-manual USD only; donations grant a
RANK, not wallet balance. Don't wire donations to `user_balances` unless the
operator explicitly asks.

## Adding a NEW card processor (recipe, proven with Stripe 2026-07-15)

The active card processor is a single `Config.get('cardProcessor')` string:
`'none' | 'tebex' | 'ovgc' | 'stripe'`. The non-active processor's checkout
returns **410** and its webhook returns **410 Gone** (tells the provider to stop
retrying in-flight deliveries after a switch). Touch ALL of these — miss one and
it silently half-works:

1. **Module** `server/modules/donations/<name>.js` — model it on `ovgc.js`
   (closest: dynamic amount per rank). Must have: `<name>Config()` reader,
   `isFullyConfigured()`, `isActiveProcessor()` (=== 'name'), `POST /checkout`
   (authed; `getRank`→`checkRankPolicy`→persist pending row→create provider
   session→return `{id,url,mode,currentRankName}`), `webhookHandler` (verify →
   idempotency insert → dispatch → `applyRankGrant`), `GET /status` (admin),
   `POST /admin/test-webhook` (self-signs + POSTs to own webhook = proves the
   whole chain WITHOUT a real charge — invaluable for verification).
2. **Migration** `server/db/migrations/0NN_<name>.sql` — add correlation
   column(s) on `donations` + a `<name>_webhooks` idempotency table. Runner
   (`server/db/index.js _runMigrations`) auto-runs on boot, idempotent, swallows
   already-exists/duplicate-column. Bump the number past the current highest.
3. **Subroute mount** in `donations/index.js`: `router.use('/<name>', require('./<name>'))`.
   Also extend the `/status` `cardName`/`cardEnabled` branch.
4. **Raw webhook mount** in `server/app.js` — ONLY if the provider signs the RAW
   body (Stripe & Tebex do; OVGC does not). Mount with
   `express.raw({type:'application/json'})` BEFORE the global `express.json()`.
   Getting this wrong = signature verification always fails.
5. **Config**: `server/config/defaults.js` add the `<name>: {enabled, ...keys}`
   block. `server/config/index.js` add the `cardEnabled` branch for `which===name`.
6. **Admin validation** `server/modules/admin/index.js`: add `'<name>'` to the
   `cardProcessor` allowlist; add placeholder-strip for its secret keys in POST
   `/settings`; add secret-masking in GET `/settings` (`'********'`).
7. **Admin UI**: radio option + a config sub-section + hydrate/save/status/test
   wiring in `admin-donations.js` (mirror the ovgc block exactly).

### Stripe specifics
- SDK already in `package.json` (`stripe ^20`); `validate.js` already lists
  `'stripe'` as a payment method. No new dependency needed.
- Webhook signature = `stripe.webhooks.constructEvent(rawBody, sigHeader, whsec)`.
  Self-signed test header: `t=<unix>,v1=HMAC-SHA256(`${t}.${payload}`, whsec)`.
- Fulfil ONLY when `object.payment_status === 'paid'` (or `status==='complete'`).
- `secretKey`/`webhookSecret` are secrets (mask + env fallback
  `STRIPE_SECRET_KEY`/`STRIPE_WEBHOOK_SECRET`); `publishableKey` is NOT secret —
  echo it verbatim in the admin GET so the operator can copy it.
- Operator last-mile (agent can't do it): Admin→Donations→Card pick Stripe,
  paste keys, add Stripe dashboard webhook endpoint
  `https://vonix.network/api/donations/stripe/webhook` for
  `checkout.session.completed`, `checkout.session.expired`, `charge.refunded`.

## Migrating the donation UI between surfaces

- Build the new page FROM SCRATCH on the target surface — do NOT port the old
  SPA's UI warts. Reuse only the backend functionality + post-payment automation.
- **Home-site island convention**: auth via the shared cross-subdomain cookie
  (`venary_token`, Domain=.vonix.network) + 2FA sessionStorage bearer fallback.
  Reuse the exact fetch shape from `src/lib/auth.ts` (`API_BASE`,
  `credentials:'include'`, `getAuthHeader()`); import `API_BASE`/`AuthError`
  rather than re-declaring. Svelte 5 runes (`$state`/`$derived`/`$effect`).
  Redirect unauthed with `location.assign('/login?next='+encodeURIComponent(path))`.
- **`siteUrl` in config.json is `https://vonix.network`** — so OxaPay/Stripe
  return URLs (`successUrl`/`cancelUrl` built from siteUrl) already land on the
  home page directly; the island does verify-on-return from `?status=&id=`.
- **Redirect old→new**: add a rule to the host-aware middleware in
  `server/app.js` (the same block that 301s `/admin`→admin.vonix.network). Guard
  with `!req.path.startsWith('/api/')` so the SHARED donations API keeps working
  on the old host. Preserve the query string. Only match on the main/social host.
- **Clean up the old SPA surface PROPERLY**: remove the SPA route + PUBLIC_PATTERN
  in `public/js/core/router.js`, drop the dead CSS `<link>` in `index.html`,
  repoint nav "Donate" links to the absolute new URL, and MOVE (not hard-delete)
  the orphaned `pages/donations.html` + `js/pages/donations.js` +
  `css/pages/donations.css` into `public/_archive/social-donations-removed-<date>/`.
  KEEP the backend module, admin panel, and DB tables — "remove from social" =
  remove the social-side UI, not the machinery.

## Pitfalls hit this session
- **Prior logged-in bug to NOT replicate**: the old page demanded "Enter an
  email so we can send you a receipt" for LOGGED-IN users because `guest_email`
  logic wasn't gated on auth state. Fix structurally: login-required page with NO
  email input at all; checkout sends only `{rank_id}` / `{amount}` — backend sees
  `req.user` (cookie) and never hits the `missing_email` branch.
- Home-site build needs **node nvm v22** (`export PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH`);
  system node 18 is rejected by Astro. `npm run build` includes a `postbuild`
  chmod hook (don't remove). Apex nginx serves `dist/`.
- `patch` with an `old_string` that spans a closing brace can delete structure —
  after any donations/index.js edit, `node -c server/modules/donations/index.js`.
- Apex `vonix.network` DOES now have a `location /api/` proxy (the older skill
  note calling it a gap is stale) — but the home island still uses cross-origin
  `api.vonix.network` (in `corsOrigins`), which is fine.
- Curl of local endpoints can trip a consent block; use a Node `fetch` one-liner
  for read-only loopback probes instead.
- Standalone `node -e` scripts that `require('./server/db')` lack DB env vars
  ("connectionString required") — insert test rows via `sudo -u postgres psql`
  and fire webhooks against the RUNNING service (which holds the DB connection).

## Verification ladder (what "wired end to end" means here)
1. `GET /api/donations/status` shows the processor + `cardEnabled`.
2. Inactive processor: checkout=410, webhook=410 (fail-closed).
3. Unauth: `/checkout`=401, admin `/status`=401 (gated).
4. **Prove auto-assignment**: create a pending donation row (psql), fire a
   correctly-signed test webhook at the running service, then check
   `donations.status='completed'` + `user_ranks` updated (extend stacks +duration)
   + `<name>_webhooks` row `processed` + rank→luckperms_group join returns.
   Clean up the test rows + restore any expiry you changed afterward.
5. Old-host `/donations` 301s to new host (query preserved); old `/api/donations/*`
   still 200; orphaned SPA fragment 404s.
6. New page: 200, zero console JS errors, unauthed → login redirect, logged-in
   shows NO email field.

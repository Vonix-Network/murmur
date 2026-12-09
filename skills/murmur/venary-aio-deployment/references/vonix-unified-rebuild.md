# Vonix unified rebuild — `www-vonix-network`

Owner direction, in his own four lines: original Vonix Network home design +
Venary service backend + new styled social platform + the original server
rotator. It is one same-origin product on the **Vonix** brand, built locally for
the eventual new-server install.

Read `docs/UNIFIED-BUILD-STATE.md` inside the workspace first — it records what
the rebrand actually covers, the preview lane, and the outstanding gaps.

## Workspace

`~/migrate/projects/www-vonix-network` (local git repo):

- Seeded by rsync from the pulled Venary2 tree, excluding runtime/secret state:
  `.git/`, `node_modules/`, `.env*`, `data/`, uploads, logs, `.run/`,
  `.playwright-mcp/`. `.env.example` and `data/config.example.json` are copied
  back deliberately (templates only).
- `references/Vonix-Network-Home/` — the vonix.network site export (design and
  content reference). Do not edit it.
- `REBUILD-BRIEF.md` — owner direction and hard boundaries. Read first.
- `GROK-BUILD-PROMPT.md` — the build task written for the delegated coding CLI.
- Local-only: never merge into `/var/www` on the server, never push, never point
  it at production data or real secrets.

## Design-reference hierarchy (owner-set)

1. **Live `vonix.network` (VONIX Nexus)** and its export copy — brand, layout
   rhythm, tone, imagery, navigation, Minecraft presentation.
2. **Old Venary2 public UI — rejected.** Replace/rethink the layouts and theme;
   do not treat the existing screens as something to preserve.
3. **Venary2 backend** — implementation/runtime baseline only: auth, modules,
   admin, API, integrations.

## Same-origin structure in the rebuilt tree

- `/social` 302s to `/feed` — the old social bridge no longer leaves the origin.
- `public/js/core/server-routes.js` (`isServerDocument()`) full-navigates the
  marketing documents the Nexus site owns — `/minecraft*` (except
  `/minecraft/link`), `/about`, `/ai`, `/status`, `/support`, `/legal/*`,
  `/admin*`, `/wiki*` — while product routes stay client-side.
- Product routes for the live layer: `/live` (world directory), `/live/:world`,
  `/ranks`, `/account/link-minecraft` (alias `/minecraft/link`).
- `public/js/pages/live-model.js` — pure helpers for world/status data.
  Contract: honest states only — never fabricate players, viewers, streams, or
  counts; missing/invalid status rows render as unknown/unavailable unless the
  validation layer rejects the row outright, in which case the world is
  `unknown` rather than `offline`.
- Feed guest hero and shell nav moved to the Nexus editorial pattern
  (`public/css/vx/stage.css`, `public/js/components/worlds-ui.js`).
- **Shell nav is the home site's four**: `Worlds` → `/live`, `Ranks` →
  `/ranks`, `Social` → `/feed`, `Donations` → `/donations`. The old
  `Home · Live · Ranks · Worlds` set is gone; `Home` is the brand lockup, which
  points at `/` (`/` is `/feed` for a guest). The hidden `#main-nav` legacy
  sidebar and the mobile drawer keep the longer in-product list (Forum, Games,
  Donate, Messages…) — restyle the shell, leave those hooks alone.
- **The server rotator** (`renderWorldRotator()`, `worlds-ui.js`) is the
  featured-world plate: `WORLD / NN` stamp + `NN of TT`, oversized ghost number,
  presence pill, name, player line, address, Details / Copy address, arrows and
  dots, 9s auto-advance suppressed under `prefers-reduced-motion`. Mounted at
  `data-slot="live-rotator"` (`/live`) and `data-slot="feed-live-rotator"`
  (guest feed). It reads the same `/api/minecraft/servers` +
  `/servers/status/recent` data as the grid — the rotator is a presentation
  device, never a second source of counts.
- **Rotator wiring rules.** It is module-level state with an interval, so wire
  all three: `stopRotator()` from the SPA router's `render()` (otherwise the
  interval outlives the page and keeps painting into a detached host), from the
  feed's `mount()` (the `/` and `/feed` routes share one controller), and leave
  the auto-advance off under reduced motion. Append the plate's children to the
  right parent — the `WORLD / NN` stamp belongs to the copy column while the
  pill and ghost number belong to the media column.

## Delegated build

The owner directs the build to **Grok Build, model `grok-4.7`, headless**.
Invocation, auth, and resume flow: `grok-cli` skill. Working rules:

- Task lives in `GROK-BUILD-PROMPT.md`; inline it (`--single "$(<FILE)"`).
- Redirect the run to a scratch log
  (`~/.hermes/cache/scratch/grok-build-run*.log`).
- Runs can be killed mid-flight (turn interrupts, SIGTERM). The working tree is
  the durable artifact: inspect `git status`/`git diff` and re-run tests after
  every run; resume a killed session via `grok sessions list` then
  `--resume <id>`.
- Check for an in-flight run before starting another one.

## Test baseline

Record the baseline before attributing failures to a change. On the untouched
seed copy, the full suite was 277/287: the four browser-dependent probes
(`tests/e2e-admin.js`, `probe-design.js`, `probe-fonts.js`, `probe-login.js`)
need the rootless Chromium libraries (recipe in the umbrella SKILL.md, "Browser
testing setup"), and six pterodactyl/companion unit tests fail. Re-measure after
each phase.

The rebuild's own contract tests are
`tests/network-stage-contract.test.js` (live-model honesty, server-owned
routes, rotator wiring and index stepping) and `tests/nexus-brand-contract.test.js`
(no smoke canvas, no mist UI, graphite/periwinkle tokens, Inter, the four-item
shell nav, and the auth fragments' Nexus structure + form hooks). Both are
pure-node and fast — run them after every UI edit; they are the cheapest way to
catch a theme or hook regression before the browser pass.

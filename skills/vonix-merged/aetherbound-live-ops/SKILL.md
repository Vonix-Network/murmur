---
name: aetherbound-live-ops
description: Use when deploying or operating AetherBound live.
license: Proprietary
author: Venix Agent
version: 1.0.1
category: vonix
---

<!-- provenance: hermes-oro:vonix/aetherbound-live-ops sha256:2856f2cddd3eb8f8; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# AetherBound live operations

## When to Use

Load this skill when the request touches the AETHERBOUND game at
aetherbound.vonix.network — a deploy, a restart, a test-suite judgement, the
development-build notice, a data wipe, or an outage report from that host. It is not for
game design or balance work.

AETHERBOUND is the Vonix TCG (creature card battler). Live **development build** at
https://aetherbound.vonix.network. Source of truth is the repo (private
`Vonix-Network/aetherbound`); the authoritative runbook is `docs/DEPLOY_VPS.md` **in the
repo** — read it before changing the host, and keep it updated when the host changes.

## Host shape (verify live, do not trust this list blindly)

**Current state as of 2026-10-26: DOWN.** `aetherbound.service` is `failed` since
2026-10-22 06:37:50 UTC — it was stopped with SIGTERM and then SIGKILLed when
`stop-sigterm` timed out after 20s (unit `Result: timeout`, `NRestarts=0`,
`disabled` at boot). Nothing is listening on `:8810`, the vhost is gone from `/etc/nginx/sites-enabled/`, and
`https://aetherbound.vonix.network/` returns 404 through Cloudflare — a `systemctl start`
alone will not restore the public path. Treat any claim that AetherBound is live as
unverified until `systemctl is-active aetherbound`, a `:8810` listener, and the public
`/healthz` all pass. Three separate defects to investigate before restart: the stop path
hangs (SIGTERM not honoured within `TimeoutStopSec`), the unit is `disabled` so it will not
survive a reboot, and the proxy config must be reinstalled from the repo's `deploy/*.conf`
rather than assumed present.

| Piece | Value |
|---|---|
| Host | `ssh vonix` (162.35.98.134) |
| App tree | `/opt/aetherbound` (server, public, assets, data JSON, index.html, scripts) |
| Runtime | `/opt/node-v22.23.1/bin/node` — **Node 22+ required**, the store uses `node:sqlite` |
| Listen | `127.0.0.1:8810` only |
| Service | `aetherbound.service`, `User=aetherbound`, DB via `AETHER_DB` — currently `failed`, `disabled` |
| Database | `/var/lib/aetherbound/aetherbound.sqlite` (never deployed over) |
| Proxy | nginx `aetherbound.vonix.network` vhost — **absent** from `sites-enabled` while DOWN; wildcard `*.vonix.network` cert, Cloudflare in front |

HTTP and WebSocket share port 8810; nginx needs `Upgrade`/`Connection` headers and a long
`proxy_read_timeout`, otherwise matches drop mid-turn.

## Deploy

1. Sync from the dev checkout (resolve the real path on the host in use — never tar from a
   remembered Windows or WSL path): tar the runtime tree over
   ssh — `package.json server public index.html scripts assets data/creatures.json data/updates.json deploy`.
   Never include `data/*.sqlite*`.
2. `npm install --omit=dev` in `/opt/aetherbound` (only `ws` is needed).
3. `systemctl restart aetherbound`, then `curl /healthz`.
4. Gate through the public path, not just origin: `curl https://aetherbound.vonix.network/healthz`
   and a WebSocket open from outside (`wss://aetherbound.vonix.network`, expect a `hello` frame
   with `cards:134`).
5. Run the whole suite (below) and only then call it deployed.

## Test suite quirks

`for t in rules protocol accounts multiplayer hardening onboarding progression matchmaking recovery updates effects telemetry; do node server/test-$t.js; done`

- Tests read `index.html` and `scripts/validate_updates.py`. **Excluding them from a sync makes
  test-accounts and test-updates fail with ENOENT** — that is a deploy bug, not a game bug.
- `test-onboarding` / `test-updates` drive real Chromium. The host needs `playwright-core` in
  `/opt/aetherbound/node_modules`, a headless shell under `/root/.cache/ms-playwright/`, and
  `libatk1.0-0 libatk-bridge2.0-0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libatspi2.0-0`.
  Run with `HOME=/root` or the binary is not found. Missing libs show as `exitCode=127`.
- Never judge pass/fail with `grep -i fail`: `auth_failed` and `74 passed, 0 failed` both match.
  Use the process exit code plus `[0-9]+ FAILED`.

## Development-build notice (product requirement)

A blocking modal states the game is in development and that accounts, collections, decks,
ratings and match history can be wiped between updates without notice.

- Markup `#devNotice`, button `#devAck`, header pill `#devPill` in `public/multiplayer.html`.
- Acknowledged per browser: `localStorage['aether.devNotice.v1'] = Date.now()`; re-shown when
  the stamp is older than 24h. Self-contained inline script, no dependency on the client bundle.
- **It blocks every Playwright click on the lobby.** Browser smokes must acknowledge it first
  (`page.click('#devAck')`), and `waitForSelector('#devNotice', { state: 'hidden' })` — the
  default state is `visible`, so `'#devNotice.hidden'` never resolves.

## Wiping data

`systemctl stop aetherbound && rm -f /var/lib/aetherbound/aetherbound.sqlite* && systemctl start aetherbound`
— schema rebuilds on boot. Wipes are expected in development and the client says so; confirm
the users table is empty afterwards rather than assuming.

## Pitfalls

- The client is served from repo root, so `docs/DEPLOY_VPS.md` is reachable over HTTP; that is
  intended (it is the runbook), not an information leak.
- `systemctl is-active` plus `/healthz` proves the listener, not the user path. Verify the
  Cloudflare URL and a real browser session (register → practice match → turn advance).
- Commit deploy artifacts (`deploy/aetherbound.service`, `deploy/*.conf`) with the code so the
  host can be rebuilt; diff installed copies against the repo after any edit.
- `test-progression` had a day-dependent assertion (assumed the rotating third mission was
  always `prizes`). Derive the rotating slot from `missionsForDay()` instead of hardcoding it.

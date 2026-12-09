---
name: hermes-dashboard-development
description: Design, build, verify, and operate native Hermes web Dashboard extensions, including operator-console/Agentic-OS surfaces, without confusing them with desktop plugins or generic SaaS dashboards.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/hermes-dashboard-development sha256:7f0137b1354299e9; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: created_by -->
# Hermes Dashboard Development

## Trigger
Use for Hermes **web Dashboard** work: dashboard tabs, shell slots, themes, plugin APIs, operator surfaces, internal control planes, OroBoard-style project visualization, or an Agentic OS cockpit.

Do not use this for the native desktop SDK, Venary/customer SaaS, marketing pages, or Discord panels. Those are separate surfaces with separate style and security requirements.

## Product standard
Build a real operator feature, not a decorative control-room skin. Every card, badge, map, relationship line, pulse, alert, and action must have a live-data or explicit unavailable-state meaning. Never ship invented production telemetry, fake agents, placeholder jobs, mock infrastructure, or success-looking empty states.

### Live controls must be real

For agent configuration surfaces, distinguish a recommendation from an enforced pin. A model/reasoning selector is acceptable only when the selected values reach the authenticated runtime path and the server validates a closed vocabulary. If the runtime lacks a direct per-turn flag, use a locked, atomic, tenant-local overlay for the supported key and restore the original config in `finally`; never accept arbitrary Hermes keys or secrets from browser state. Runtime status, setup, provision, and restart controls must use live endpoints and show unavailable/forbidden states honestly. Passing UI tests or rendering a button is not evidence that the runtime consumed the setting.

For **OroBoard and Hermes Dashboard only**, the owner wants a professional sci-fi command deck:
- dark layered surfaces; restrained glass/depth; subtle grid and telemetry language;
- high-legibility typography, functional motion, precise status color, and accessible contrast;
- maps for real topology, beacons for real status, relation lines for real dependencies, and pulses only for real active work;
- composed, premium, information-dense UI—not a gaming HUD, neon wallpaper, or a generic force-directed graph.

This style is deliberately scoped to OroBoard/Hermes Dashboard. Do not apply it by default to other Vonix dashboards.

### Free-space / galaxy navigator (OroBoard)
When building or upgrading a 3D universe map for OroBoard (or similar operator topology):

1. **Owner feel > rigid metaphor.** Galaxies/planets language is fine; the real goal is piloting through 3D space with cartographic legibility. Prefer non-coplanar district shells, kind-based orbital rings, fog/parallax/size attenuation, selective glow, damped fly-to — not a flat disc or force-directed physics SoT.
2. **Design first when asked.** If owner wants the coolest visual, fire an **Opus 5 `design_brief`** (advisory_only) via `hermes-model-routing` design-brief lane; store scheme-pack; Oro/Grok implements. Opus author is disqualified from implement/accept on that lineage. Example pack: `/root/.hermes/cache/orchestration/design-briefs/oroboard-galaxy-navigator-p6b/v1/`.
3. **Deterministic layout only.** Positions = pure function of snapshot fields; identical snapshot → identical first frame. Local Three vendor only; IIFE zero-build; dispose WebGL on unmount/view switch.
4. **Fail-closed chrome stays in-universe.** Empty / unavailable / no_roots may restyle as void+starfield+HUD message, but **never invent nodes**. Closed-schema `validateSnapshot` rejects must surface as unavailable, not a half-rendered graph.
5. **Shared selection** with 2D/list/inspector; 3D is never the sole information channel. `prefers-reduced-motion` kills continuous animation and instant-cuts fly-to.
6. **Anti-patterns:** whole-scene bloom, Christmas-tree arc animation, labels for every node, auto-rotate fighting the user, color-only kind encoding, per-frame alloc of materials.

For the 3D navigator detail, the intended reference is unavailable in this installed skill tree. **STOP** before relying on it; preserve the deterministic layout, no-invented-nodes, closed-schema, and reduced-motion rules above.

## Native dashboard contract
1. Confirm the target is the web Dashboard, not `hermes desktop`.
2. Inspect the installed local contract and the authoritative online Dashboard extension documentation before writing assets.
3. Dashboard plugins live at `~/.hermes/plugins/<name>/dashboard/` with a manifest and prebuilt IIFE entry. They use `window.__HERMES_PLUGIN_SDK__` and register through `window.__HERMES_PLUGINS__.register(name, Component)`.
4. Treat plugin discovery, enablement, backend route mounting, and reload/restart behavior as separate states. A plugin on disk is not evidence it is enabled or serving.
5. Do not add a backend `plugin_api.py` merely because the UI needs data. First classify its data and effects; backend routes are a distinct security boundary.
6. For `hermes plugins enable <name>` to succeed, the plugin root also needs a discoverable agent-plugin marker (typically `plugin.yaml` at `~/.hermes/plugins/<name>/plugin.yaml`). A `dashboard/manifest.json` alone is enough for dashboard discovery scans, but the CLI enable path still reports “not installed or bundled” without the marker. After enable, restart `hermes-dashboard.service` so API routers (if any) mount; manifest-only tabs may appear after rescan, Python APIs do not.
7. **Serve the profile that has the plugin enabled.** A per-profile dashboard (`hermes -p <profile> dashboard --isolated`) makes `plugins.enabled` and route mounting agree; the default "machine dashboard" serves `default`, so a profile-local plugin lists as inactive and both its assets and its `/api/plugins/<name>/*` routes answer `404 Plugin not found`. Read `window.__HERMES_DASHBOARD_PROFILE__` from the served HTML when a plugin looks enabled but is not served.
8. **Dashboard port is a singleton, and its routers mount once.** Killing the launcher can leave the python server bound (the next launch reuses the old code), and `plugin_api.py` imports only at startup — kill the listening PID and restart before concluding a backend change did nothing.
9. **A plugin bundle must never wrap global `fetch`/`EventSource`.** Use scoped call-site helpers (`window.__appFetch`) so the shell's own API calls and streams keep working; EventSource cannot send the session token, so a token-gated stream needs a fetch/ReadableStream stand-in with the same surface.
10. **A dashboard tab is not always the delivery surface.** When the owner calls a tool "its own app", ship the same bundle twice from one `boot.js`: the tab, and a standalone window served as a plugin **asset** (`/dashboard-plugins/<name>/dist/app.html`, openable in Edge app mode with its own profile) plus a shortcut. Router routes cannot be that entry point — they sit behind the auth gate and a direct navigation has no token header. Host containers own the height: the ported stylesheet must use `height: 100%`, never `100vh`, or the page clips.
11. **A LAN/public bind needs a registered provider, and the bundled one is usually enough.** Hermes fails closed: a non-loopback bind with no `DashboardAuthProvider` refuses to start (`--insecure` is a deprecated no-op). For "open it on my phone" the bundled `basic` provider needs no custom code — set `dashboard.basic_auth.{username,password_hash,secret,session_ttl_seconds}` in the **serving profile's** `config.yaml` (`HERMES_DASHBOARD_BASIC_AUTH_*` env wins over config). **Hash the password with stdlib scrypt, not by importing the provider:** `plugins.dashboard_auth.basic` imports `httpx` from the Hermes venv, so `python -c "from plugins.dashboard_auth.basic import hash_password"` dies with `ModuleNotFoundError: No module named 'httpx'` under the system interpreter a user actually types. The on-disk format is fixed — `scrypt$16384$8$1$<salt_b64>$<dk_b64>` with `hashlib.scrypt(n=2**14, r=8, p=1, dklen=32)` over a 16-byte salt — so ~10 stdlib lines reproduce it; prove compatibility by feeding a hash you produced to the provider's own `_verify_password` (True for the right password, False for a wrong one) and by running the tool under `python -I` (no site-packages). Note the provider has **no self-service change-password screen**: ship a small `set-password` tool (hidden `getpass`, writes only the hash) that also **rotates `secret`**, or old cookies outlive the password change and the owner reports "it never asked me to change it". Prove the gate from the LAN address, not loopback: `/api/status` reports `auth_required:true, auth_providers:["basic"]`, the tab answers `302 → /login?next=…`, an unauthenticated plugin route answers `401`, and `POST /auth/password-login {username,password,provider:"basic"}` gives `401 Invalid credentials` for a wrong password and `200`+cookies for the right one. `POST /auth/login` answers `405` — wrong route, not a broken gate. Read the host address with `ipconfig`/`Get-NetIPAddress` instead of trusting a spoken IP, and reserve the lease. Launcher pitfall: the dashboard is `hermes.exe` re-execing python, so a `Win32_Process Name='python.exe'` filter misses the PID actually holding the port — match the command line and stop the tree, and launch detached so it outlives the shell.

## Theme surfaces (do not conflate)
- **Hermes skins** (`~/.hermes/skins/<name>.yaml` + `display.skin`) theme CLI, TUI, and desktop chrome only.
- **Web Dashboard SPA** styling is a separate frontend surface (built assets under `hermes_cli/web_dist`). A spacecraft-bridge / holographic-glass restyle of the SPA is UI work, not a skin file alone.
- Owner Agentic-OS visual mode (this skill) applies to OroBoard/Hermes Dashboard web surfaces; skins are complementary, not a substitute.

## Post-migration / new-host local origin restore
When the owner says “set up the dashboard the same on this server” after a host move, restore **local origin first**, then stop at tunnel credentials.

Risk split (do not collapse):
- **R2 (safe now):** build web UI, install `hermes-dashboard.service` on `127.0.0.1:9119`, enable dashboard plugins, install `cloudflared` **binary only**, local loopback probes.
- **R3/R4 (owner authority):** tunnel token/credentials file, named-tunnel config with secrets, DNS/Access changes, public cutover, non-loopback bind, API server enablement.

Canonical local unit shape:
```
ExecStart=.../venv/bin/hermes dashboard --host 127.0.0.1 --port 9119 --no-open --skip-build
```
Bind must stay loopback unless a real `DashboardAuthProvider` is configured.

Web dist after migration is often missing. Build from the installed package tree:
```
cd /usr/local/lib/hermes-agent && npm run install:web
cd web && npm run build   # populates hermes_cli/web_dist used by --skip-build
```
Ready signal: journal line `HERMES_DASHBOARD_READY port=9119` plus `ss` showing `127.0.0.1:9119`, plus `Host: 127.0.0.1` → **200**.

### Public tunnel Host rewrite (do not skip)
Dashboard rejects non-loopback `Host` headers (DNS-rebinding defense). Named-tunnel ingress **must** set:

```yaml
originRequest:
  httpHostHeader: 127.0.0.1
```

Without it: local 200, public **400 Invalid Host header**. With it + Access: public **302** to Cloudflare Access login is the healthy unauthenticated result.

Prove both sides before calling the edge healthy:
- local `Host: 127.0.0.1` → 200
- local `Host: hermes.vonix.network` → 400 (guard still armed)
- public `https://hermes.vonix.network/` → Access 302, body not `Invalid Host header`

### Multi-level hooks hostname
`hooks.hermes.vonix.network` is **not** covered by Universal SSL `*.vonix.network`. Prefer a single-level name (`hermes-hooks.vonix.network`) or ACM/Total TLS. Tunnel + DNS alone ≠ TLS-ready. API listen on `:8642` still needs owner pin (`API_SERVER_ENABLED` + key).

Full host cutover detail is unavailable in this installed tree; use current local-origin probes and the migration gates below. Never paste tunnel tokens into Discord; elevated ingress only.

## Operator-console feature map
Build in layers, beginning with real Hermes state:
1. **Mission Control:** active sessions/workers, task queues, blocks, candidate/evidence status, route visibility.
2. **OroBoard:** approved project-root atlas, safe metadata, service/artifact relationships, operator-only path actions where classified.
3. **Approvals:** actions awaiting a named owner, with risk, scope, rollback, and evidence—not an approve-everything button.
4. **Automations:** cron jobs, schedules, paused/failed runs, run history, and dry-run/activation distinction.
5. **Knowledge:** skills, decision records, runbooks, provenance, staleness, and search.
6. **Operations:** health, incidents, resource pressure, service state, and safe remediation links.
7. **Developer workspaces:** tightly scoped terminal/browser artifacts with explicit access boundaries; never embed unrestricted host access in a web page.

Prefer integrating existing Hermes facilities (sessions, Kanban, cron, skills, profiles, analytics) over reimplementing a second agent runtime.

## Data and security design
- Treat project paths, source metadata, service topology, task bodies, comments, and operator activity as protected metadata until classified.
- Credentials, secret values, private key material, and `.env` contents are never displayed, logged, cached, or sent to the UI—Cloudflare Access does not change that rule.
- Full canonical paths may be an operator-only R3 capability after approved-root containment, symlink safety, role gating, no raw-path logs, and separate acceptance. Default to aliases and safe relative representations.
- Expose a closed response schema. Reject unknown/malformed data and show an authentic unavailable/invalid state rather than rendering through it.
- No raw backend exception text in the UI. Keep error messages coarse and actionable.

## Delivery sequence
1. Create an R1/R2 presentation candidate using no real protected data; fixtures must be conspicuous, test-only, and excluded from dashboard assets.
2. Verify manifest/SDK contract, syntax, schema validation, deterministic UI tests, production-purity checks, scope, and disabled status.
3. For a protected backend, use the R3 classifier → independent implementer → independent verifier sequence. Do not let a UI worker build a filesystem collector.
4. After acceptance, obtain separate authority for local enablement.
5. Perform live browser QA at 1440, 768, and 390 CSS pixels: loading/unavailable/empty/error states, keyboard, reduced motion, forced colors, focus, touch targets, console, and overflow.
6. Public Cloudflare exposure is a separate R3/R4 decision with its own auth/data-flow review, rollback plan, and named effect authority.

## Common failures
- Building a generic graph because “universe” sounds visual. Use deterministic district/layout semantics tied to real project types.
- Enabling the plugin just to get screenshots. An unaccepted candidate stays disabled; use headless/render tests until enablement authority exists.
- Treating passing tests as acceptance or Cloudflare Access as authorization to reveal secrets.
- Using a custom backend API without recognizing dashboard plugin routes may have different auth exposure from core dashboard endpoints.
- Letting a UI model define sensitive collection scope or silently consume protected data.
- Calling the public dashboard “broken” from Access 302 alone, or “fixed” from local 200 alone — both miss the Host-rewrite failure mode (public 400 Invalid Host).
- Assuming `hooks.hermes.*` works because the single-level `hermes.*` cert and tunnel do — multi-level Universal SSL gap + missing `:8642` are independent blockers.
- Reporting a LAN bind as "done" because the port listens — check the gate (`auth_required`) and probe from the LAN address; a loopback-only listener behind a launcher that claimed success is the classic false pass.
- A PowerShell wrapper that reports "already listening" on the wrong interface: filter processes by command line (the dashboard is `hermes.exe` re-execing python), and remember `param()` must be the first executable statement in the script.

## Verification checklist
- [ ] Web Dashboard contract—not desktop SDK—was used.
- [ ] Plugin manifest, registration name, assets, and enablement state are verified.
- [ ] UI has honest unavailable/loading/empty/error states and no production fixtures.
- [ ] Data schema is closed and rejects unexpected fields/versions.
- [ ] Protected backend work has its own R3 pins, roles, and evidence.
- [ ] No secret value or protected content is rendered/logged.
- [ ] Browser QA covers desktop/tablet/mobile after authorized local enablement.
- [ ] Public exposure has separate effect authority.

## References
- The historical agentic feature-map reference is unavailable in this installed tree. **STOP** before relying on it; use current local-origin probes, build/read-back, and the migration gates above.
- `references/porting-standalone-app-into-dashboard-tab.md` — turn an existing app (own server, own vanilla UI, own `/api/*`) into a dashboard tab that keeps its exact look: UI reuse via a generator, scoped transport, SSE-over-fetch (CRLF included), deferred bootstrap, state migration, the standalone-window second surface, host-native profile/session/credential bridging, and the 4-step verification ladder.
- Tunnel/Access/hooks TLS: use the current `vonix-network` skill when this branch is selected. Do not resolve a cross-skill reference as a local file.

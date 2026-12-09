# Zeon HUD panes and test recipe

## Smoke harness

In-repo at `crates/zeon-server/assets/tests/` (jsdom installed, `node_modules/` gitignored): `zeon-smoke-galaxy.js` (14 PASS) and `zeon-smoke-panes.js` (30 PASS as of the app-frame round, zero page errors — re-count from the run, the suite grew with the app-frame checks). The console-pane gates (`zeon-provider-*.test.js`, `zeon-skill-library.test.js`) boot `zeon-console-host.html` instead, and `run-suite.sh` holds the authoritative `for module_gate in ...` list.

- ALWAYS run from `tests/` — the suites read `../zeon.html`, so cwd matters.
- Count results: `node zeon-smoke-galaxy.js 2>&1 | grep -c '^PASS'`.
- The owner-supplied smoke files are an ACCEPTANCE SPEC, not an import wholesale — the backend-connected build stays the base.
- jsdom needs stubs for canvas 2D context (Proxy returning no-ops), `matchMedia`, `ResizeObserver`, and a `fetch` stub that returns fresh payloads per call; panes suite asserts zero `pageerror` events.
- **Page errors FAIL the run**: route every captured `jsdomError`/`console.error` through a `failOnError` that sets `process.exitCode = 1` — a suite that collects errors while its PASS counts still print is a false green; the exit code is the acceptance gate, not the count.

## Inline script syntax check

`zeon.html` has 16 inline `<script>` blocks and no `script src`. Extract each with python (`re.findall(r'<script>(.*?)</script>', html, re.S)`), write to a temp file, `node --check` each; expect 0 fails. Grep marker verification happens against the SERVED root, not source.

## Pane inventory

25 distinct `data-pane` values (dedupe before counting — dock buttons and pane sections can both carry the attribute, so `grep -c` counts occurrences, not panes). Keyboard map: g/s/m/a/t/p/o/`,`/v/w/n/c/h/d/l/b/e/i/k/u/y/x/z + r = providers. Panes with dedicated subsystems: voice (`v`), providers (`r`, Presets/API keys/Custom endpoints sub-tabs wired via `data-prov-tab`), settings (`,`). Shared panes re-poll every 10s while open (SKIP set includes voice/config), sync-stamp shows `synced HH:MM:SS` or `stale`; never re-render under a focused input; scroll preserved.

## Frontend state invariants

- `settingsValues` is the client state object; every save `.then` writes (`settingsValues[key] = value`) or deletes (on clear) BEFORE re-rendering — otherwise the row reverts visually until a full reload.
- Switch rows: optimistic flip, revert on `.catch`, `settingsValues` updated on success.
- Tab wiring must be scoped by data attribute (`dataset.setTab`/`dataset.setPanel`) so a second tab strip cannot hijack settings listeners.
- Selection is intent, not index: node selection survives relayout by ID; clears honestly when the node disappears. Drag-vs-tap uses down-position (>5px) so orbit releases don't select.
- Live graph polling is 8s, signature-compared — unchanged payloads skip re-layout; failed reads mark `stale`.
- One galaxy, not two: dust (WebGL) + node (canvas) share camera `{yaw:0.62,pitch:-0.46,dist:3.05}`, sway ±0.14 rad, depth breath 0.06, multipliers 0.008, zoom clamps 1.25–7.5.

## App frame (current layout)

- okyai-style frame: gradient rounded topbar (`#tb-rails`/`#tb-sidebar` toggles), left `#app-sidebar` with `#app-new-chat` + grouped `[data-open]` nav items, collapsed via `body.sidebar-collapsed` (the telemetry rail then shows), hidden entirely under 1180px.
- PRESENT markers: `app-sidebar`, `tb-sidebar`, `app-new-chat`, `bubble-in`, `min(720px` (chat column), composer `border-radius: 24px`.
- ABSENT markers (deleted, must never return): `#pure-hint`, `body.pure`, `#tb-pure`, `#stt-toggle`.
- `wireAppSidebar` must live in the same IIFE as `wireMoreMenu` — `openPane`/`closeAllPanes` are scoped there; wiring it in `initFrame` is a ReferenceError.
- Visual verification of the LIVE console needs the real account password: anonymous browsers get the sign-in page and server-token login is rejected (`credentials_rejected`). For layout checks, screenshot the static asset over `file://` (same bytes the server embeds via `include_str!`); verify live behavior through the bearer-token API instead.

## Deploy/commit hygiene

- `include_str!` embedding: any `zeon.html` change requires `cargo build --release` (whole workspace or `-p zeon-cli` — the `zeon` bin lives there; `-p zeon-server` alone leaves a stale binary) + `bash ~/.zeon/deploy-zeon.sh`; then check the unit is not crash-looping. Confirm the binary embeds the new HTML first: `strings target/release/zeon | grep -c <marker>`.
- Export the exact served root response (`curl -sk -H "Authorization: Bearer $ZEON_SERVER_TOKEN" https://<bind>:18443/`) to `/home/vibegonex/Zeon-UI.html` and commit — the owner consumes the file and forwards it to other models.
- Pushing to GitHub from this host works (`github` → `Vonix-Network/zeon`). Confirm the fast-forward (`git merge-base --is-ancestor github/main HEAD`), scan the diff for credential-shaped strings, push `HEAD:main` and `HEAD:next-update`, then prove both refs moved with `git ls-remote`.

## Console-pane gate recipe (mounting `zeon-console-host.html` in jsdom)

A pane gate must boot the page that actually ships, resolve every `/ui/*` tag from the
assets directory so a missing tag is a failure rather than a silent skip, and drive the
console's own API. Copy an existing provider gate (`zeon-provider-manager.test.js`) for
the harness shell — it already pins jsdom via `ZEON_JSDOM_ROOT` then plain `require`.

- **Stub the routes the DEFAULT panel reads before your pane is ever opened.** The console
  opens its first panel on mount, so a bare `return json({})` fallback makes
  `drawOverview` throw (`Cannot read properties of undefined (reading 'api_key_present')`)
  and the run dies before your pane renders. Serve `/api/overview`, `/api/models`,
  `/api/tools`, `/api/approvals`, `/api/harness` with the shapes `service.rs` produces.
- **`Console` exposes `register/list/current/open/refresh/mount` — there is no `show`.**
  Open a pane with `window.ZeonConsole.open(id)`, then sleep ~350 ms before asserting.
- **Assert the registration list, not just the render**: `ZeonConsole.list().map(p => p.id)`
  proves the pane registered at all, which is the half of the wiring a render assertion
  silently misses when the pane is also the default.
- **`Console.register` refuses a duplicate id** (`[zeon] duplicate panel id`) and the panel
  never appears — so a new pane needs a NEW id, and a gate should assert both ids coexist.
- **A `page error` collector on boot is worth a check of its own**: `vc.on('jsdomError', …)`
  into an array, then assert it is empty. It is what catches a pane that throws during mount
  while another pane's assertions still print PASS.
- **Prove XSS safety with a fixture that would actually execute**: put
  `<script>window.__pwned = true;</script>` in the untrusted body, assert no `script`
  element appears inside the render target AND `window.__pwned !== true`. Then mutate the
  renderer from `textContent` to `innerHTML` and require that case to go RED.

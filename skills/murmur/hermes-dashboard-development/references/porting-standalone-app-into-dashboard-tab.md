# Porting a standalone web app into a dashboard tab

Use when an existing app (its own HTTP server, its own vanilla JS UI, its own `/api/*`) must become a
Hermes dashboard plugin that keeps the same look and behaviour — instead of being rewritten in React.
Deliverable: one plugin directory with `dashboard/manifest.json`, an IIFE entry, and
`dashboard/plugin_api.py`; the original app's process is retired.

## Architecture that works

- **Reuse the UI, don't port it.** Ship the original scripts and stylesheet inside
  `dashboard/dist/ui/`, and have the IIFE inject the original markup (generate it into `markup.js`
  from the app's `index.html` so there is one source of truth) and load the scripts in order after
  mount. Rewriting a working vanilla UI into SDK components costs days and loses behaviour.
- **Mechanical patches only, done by a generator, not by hand.** A `tools/sync-ui.py` that copies
  the assets and applies an explicit, assert-if-missing patch list is the right shape:
  1. boot hook: `window.addEventListener('load', boot)` → `boot()` (the SPA already fired `load`);
  2. transport call sites: `fetch(` → `__appFetch(`, `new EventSource(` → `new __appEventSource(`;
  3. asset paths (workers, model files) → `/dashboard-plugins/<name>/dist/ui/...`;
  4. CSS scoping: prefix every selector with a root class, drop `html, body` rules, rename generic
     keyframes (`pulse` → `<app>-pulse`), and make the root **container-relative**, never viewport-
     relative: the host owns the height, so emit `<root>, <root> #app { height: 100%; min-height: 0;
     max-height: 100% }` plus `min-height: 0` on the flex columns. An original `#app { height: 100vh }`
     left in place overflows the dashboard content area and clips the bottom of the page (a composer
     bar disappears off-screen while every other check still passes).
  Each patch asserts it matched, so an upstream UI change fails loudly instead of shipping a dead tab.
- **Never patch global `fetch`.** A global wrapper rewrites the shell's own `/api/...` calls and
  breaks every other tab. Namespace at the call sites instead and expose the scoped helper on
  `window` (`window.__appFetch`, `window.__appEventSource`). Verify after mount:
  `window.fetch.toString()` must not contain your wrapper.
- **SSE needs a fetch-based stand-in.** `EventSource` cannot attach a header, so a token-gated plugin
  route 401s. Implement a small class with the same surface (`onopen`/`onerror`/`onmessage`,
  `addEventListener`, `close`, `readyState`) over `fetch` + `ReadableStream`, parse `\n\n`-framed
  `data:` lines, and reconnect on a timer. **Strip `\r` from each decoded chunk before framing** — a
  CRLF stream never matches `\n\n` and the UI silently stays "disconnected" while HTTP is 200.
- **Backend routes mirror the original API, not its paths.** Mount one `APIRouter` and map the app's
  `/api/x` to `/x` under `/api/plugins/<name>/`; the UI's call-site shim does the prefixing. Engine
  failures become `503` with the real reason — never a silent empty payload.
- **Defer boot work to the first request.** Importing `plugin_api.py` must not scan the filesystem,
  open sockets, or start threads: routers mount at dashboard startup, inside a long-lived process.
  Do cache-load/graph-index/watcher-start behind an idempotent `_bootstrap()` called from a first
  route (the app's own boot sequence, moved).
- **Give the app's brain its own location.** A ported assistant that reads its own old transcripts
  will keep claiming it runs on the retired server. Emit a static `host_notice()` system message
  between the persona and the volatile state block: authoritative, stable (prefix cache intact), and
  explicitly outranking history.

## Serving and enablement gates (each one fails differently)

| Symptom | Cause |
|---|---|
| Tab missing / plugin `inactive` in `/api/dashboard/plugins/hub` | Not in the served profile's `plugins.enabled` |
| `404 Plugin not found` for assets **and** `/api/plugins/<name>/*` | A *machine* dashboard is serving `default`, not the isolated per-profile one |
| Assets 200 but API 404 | Dashboard started before `plugin_api.py` existed — routers mount at startup only |
| `hermes plugins doctor` warns tools not listed | Add `provides_tools:` to `plugin.yaml` |

Run a **per-profile** dashboard (`hermes -p <profile> dashboard --isolated`). The default CLI path
prints "Routing to the machine dashboard" and serves the default profile: the plugin then lists as
inactive and every route 404s even though the profile config enables it. Confirm scope with
`window.__HERMES_DASHBOARD_PROFILE__` in the served HTML, or `GET /api/dashboard/plugins?profile=<name>`.

A dashboard port is also a singleton: killing the launcher shell can leave the python server bound,
and the next launch silently reuses it with the old code. Kill the listening PID and re-check the
port before concluding a change had no effect.

## State migration

Copy the app's durable state (sessions/history, registries, logs, caches) into the plugin data dir;
never copy model blobs, venvs, or screenshots. Watch the cache-root contract: if the engine's
`DATA_DIR` **is** the app's `.cache`, children must be `DATA_DIR/sessions`, not `DATA_DIR/.cache/sessions`
— a ported module that appends `.cache` again reads an empty world and "loses" every session.
Write the migration as an idempotent, dry-run-first script that prints counts, and run it against both
the dev tree and the installed plugin (the destination often differs from the script's own location).

## Two surfaces from one bundle

Offer the app **outside** the dashboard chrome as well: owners who asked for a standalone tool rarely
accept it as a tab forever. One `dist/boot.js` (transport shim + mount function) serves both hosts.

- **Tab:** a small React IIFE loads `boot.js` and calls `mount(ref.current)` in a `height:100%` host.
- **Window:** a static `dist/app.html` under the plugin's `dashboard/dist/`, opened with
  `msedge --app=<url> --user-data-dir=<own profile> --window-size=1440,900`, launched by a `.cmd`
  that health-probes the plugin first and only starts the dashboard when it is not answering
  (a `.lnk` with `WindowStyle 7` keeps the console hidden).

**The standalone page must be a plugin *asset*, not a router route.** `/api/plugins/<name>/*` is
behind the dashboard auth gate, so a browser navigating to it has no session-token header and gets
401 — while `/dashboard-plugins/<name>/dist/*` serves directly (gated only by `plugins.enabled`) and
returns `text/html` fine. The page then adopts the session itself: fetch `/`, read the injected
`window.__HERMES_SESSION_TOKEN__` (loopback token mode) or rely on the same-origin cookie (gated
deployments), and surface a clear message if neither is available.

## Making the ported app host-native instead of an add-on

A port that only answers its own questions is an add-on. Two moves make it part of the host:

- **Run as its own profile.** Parameterise the engine's profile (`PROFILE_NAME`, env override) and
  unwrap a profile-scoped `HERMES_HOME` (`<root>/profiles/<name>` → `<root>`) before joining profile
  paths, or every lookup builds `<root>/profiles/<name>/profiles/<name>`. Then agents, research runs,
  skills, memory and keys all resolve there — prove it with a probe that reports the child's own
  profile, not by reading config.
- **Bridge the host's history — and make it the conversation, not a copy.** Read other profiles
  through a `set_hermes_home_override(...)` context with an explicit profile allowlist (400 otherwise;
  a missing session is 404, never an empty success), and label truncation
  (`count` / `totalInSession` / `truncated`) because host transcripts are mostly tool rows.

  Owners who ask for "the host's threads, not an add-on" mean the conversation *is* a host session:
  keep one active thread id in app state, append every turn with `append_message(session, role, text)`,
  read history back from the host, and let "continue this session" switch that pointer — copying text
  into a private store doubles history and loses provenance. Create the host session **lazily on the
  first turn** (mark it pending) and title it `<APP> · …`; sessions created on open leave untitled,
  empty rows that read to the owner as "there is no thread". Keep the app's own store as the fallback
  for when the host DB is unreachable, not the default.

  Read transcripts **uncapped** (`get_messages(sid)` with no limit); bound what reaches a model with
  its context window, not by discarding rows. Only when a real resume is impossible should you fall
  back to importing a bounded window into a new app conversation — and then say how many turns were
  carried over.
- **Resolve credentials profile-first.** The profile's own `.env` wins; an inherited process
  environment belongs to whatever profile started the dashboard and must only act as a labelled
  override. Cache parsed env keyed on file mtime so a rotated key takes effect without a restart.

## Verification ladder (all four, in order)

1. **Static:** `python -m py_compile` every module, `node --check` every bundle, JSON-parse the
   manifest, assert manifest `name` == the name passed to `__HERMES_PLUGINS__.register`.
2. **Route:** a script that reads the dashboard session token out of the served HTML, uses it only
   as `X-Hermes-Session-Token`, never prints it, and checks plugin listing + every asset + every
   route for 200 with a payload preview. Exit non-zero on any miss.
3. **Browser:** mount check, `#conn`/stream state `live`, live counts painted from the backend, and
   one real turn through the app's main action.
4. **Shell regression:** navigate to a core dashboard tab and confirm it still loads its own data —
   proof your transport shim did not hijack the SPA.

Report `PASS` only when 1–4 all hold; a green route table with an unrendered tab is not a port.

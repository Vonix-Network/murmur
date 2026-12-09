---
name: operational-ui-candidate-gates
description: Use for operational admin UI telemetry candidates.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/operational-ui-candidate-gates sha256:94182a475fa18a10; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Operational UI candidate gates

Use this skill for admin panels, operator consoles, dashboards, or telemetry displays whose source changes may become a live static artifact or activate a backend data-path correction. It is especially useful when an owner corrects an ambiguous label, misleading zero value, stale live bundle, or an apparently fixed UI that is not yet deployed.

This is a class-level candidate and release procedure. It does not replace MUI implementation guidance, information architecture, visual QA, candidate acceptance, or production publication skills; it connects them at the operational boundary.

## When to Use

Use this skill when an operational/admin UI changes telemetry meaning, labels, unavailable-state behavior, or the static artifact that serves the page, especially when a worker candidate must be independently accepted before a bounded live cutover. Also use it to capture an as-is operator UI baseline before a redesign.

## Core contract

- Treat owner corrections to meaning, wording, or displayed state as product requirements, not cosmetic suggestions.
- Define the displayed value from the data contract before choosing a component. A label such as `Remaining / Available GB` must identify both the remaining amount and the configured/available limit when both are shown.
- Real telemetry is authoritative in production. Development fixtures must be explicit, isolated, and absent from production bundles.
- Workers produce candidate code only. Hermes owns the pin, deterministic gates, independent verification, acceptance record, effect authority, deployment, and live read-back.
- Acceptance and activation are separate transactions. A passing build, HTTP 200, active service, or worker report never proves that the accepted artifact is live.
- Credentials, tokens, cookies, signed URLs, protected payloads, and raw secret-bearing configuration never enter briefs, logs, reports, source, or chat.
- **Reading a secret-bearing config file is the leak, not copying it into a report.** A libpq-style env file is `key=value` whitespace-separated (`host=… port=… password=…`), and `source`-ing it in a shell sets one bogus variable instead of the fields — which then tempts a "let me inspect what parsed" step that prints the value. Do not source it, and do not print parsed fields: read the file inside Python, split on whitespace, map to `PG*`/provider env vars, and print only the scheme and lengths (e.g. `scheme=host=… len=146`). Assume any credential already echoed into a transcript is exposed and needs rotation under separate owner authority.

## As-is review baseline

1. Pin the requested source and runnable build. Rebuild embedded assets if needed, but do not polish, rebrand, patch styles, or mix in an unmerged redesign. Record what is inherited and what already changed, using the pinned diff rather than labels in a screenshot.
2. Start the exact build on a fresh loopback port with disposable state, no real credentials or user data, and no live integrations. Capture real empty and unavailable states as they render; do not fill them to make the baseline look better. Keep the owner's display untouched.
3. Inventory actual routes, native entrypoints, and unique runtime tab IDs. Reconcile the capture list against that inventory, not a stale design count; identify missing or unreachable surfaces explicitly. For count discrepancies, compare member sets from the same build/profile's UI and authoritative endpoint before comparing to older deployments.
4. Capture the main views and requested settings panes at readable viewport sizes using `raw-cdp-ui-inspection` for web. Keep signed-out, unauthorized, and error states distinct from loaded data. For an ambiguous live banner versus transcript line, verify which is current status and which is retained history before calling the connection broken.
5. Deliver a verified ZIP of the original frames plus key frames inline in the review thread. Give one line per surface identifying it and whether it is inherited or changed; note the build, capture context, and any precise blockers. No styling or production activation belongs to a baseline-only request.

## Operator-console logging boundary

For an admin console that both executes control actions and consumes a live stream, trace and specify two distinct evidence products before editing:

- **Operational event history:** an append-only, bounded, redacted record of console lines, stream connection/error lifecycle, and action outcomes, exposed through a permission-gated read path.
- **Admin audit history:** the existing actor-attributed, hash-chained record of operator intent and control actions, including successful and failed command/power attempts with only bounded, redacted previews and target/status metadata.

Do not treat one log as a substitute for the other: the audit answers **who requested what**, while the operational history answers **what the shared server stream emitted**. Reconcile both paths by tracing the HTTP action routes, shared WebSocket/upstream stream lifecycle, current audit service, migration runner, read endpoint, and console UI history before implementation.

Use this sequence for operator-console logging candidates:

1. Inventory the existing audit schema/service, command and power routes, shared stream producer, in-memory buffer, socket events, and UI history loader.
2. Define a closed event vocabulary, retention/bounds, target identity, actor/source identity, and a single free-text sanitizer that handles console text as well as structured metadata.
3. Persist action success/failure and stream events at their authoritative boundaries; keep writes best-effort and non-blocking so a database/logging fault cannot stop the live console or mask the original control response.
4. Read persisted history before appending the live tail, preserve the current socket contract, and keep preview fixtures behind the explicit mock gate.
5. Add negative tests for secret-shaped free text, oversized lines/metadata, failed upstream actions, duplicate viewer connections, permission denial, and database-write failure.

### Operator-console pitfalls

- Do not present the in-memory console buffer as durable history — process restarts and reconnects erase it.
- Do not rely on JSON-key redaction alone for console output or command previews — secrets can occur inside free-form text, stack traces, or connection strings.
- Do not log only successful control actions — failed attempts are operationally significant, but logging must never replace the original error response.
- Do not persist one copy of each console line per viewer — write at the shared upstream stream boundary to avoid duplicate history as viewers connect.
- Do not treat a passing redaction test as evidence that redaction works — see the coverage and retention floor below.

### Redaction coverage and retention floor

A free-text sanitizer is only as strong as its pattern alternation. Keyword-anchored assignment
matching (`key[=:]\s*value`) binds the separator to the key and can capture only the first word of a
multi-word value, so `Authorization: Basic <base64>` persists the credential with only `Basic`
redacted. This is a **class** of defect, not one bug: the same anchor-the-literal flaw recurs one
level up at every enumeration boundary, so when a repair fixes the named inputs, re-test the general
rule the fix had to satisfy. Cover these independently of any preceding keyword:

- auth schemes after `Authorization:` / `Proxy-Authorization:` — `Bearer`, `Basic`, `Token`, `Digest`, plus the bare header value;
- standalone multi-segment (JWT-shaped) tokens and provider key prefixes anywhere in the text;
- `Cookie:` / `Set-Cookie:` values, which no assignment matcher reaches;
- credential-bearing connection strings and URLs.

Assert on the surviving output, not on the presence of a redaction marker: a string can contain
`[REDACTED]` and still leak the credential beside it.

Anchor on the **key**, not on a keyword you happen to enumerate. Matching a fixed set of secret
words leaks every compound spelling around them: `SOMETHING_SECRET=value` binds `secret` while the
value survives, so `STRIPE_SECRET_KEY`, `DB_PASSWORD`, `JWT_SECRET`, `AWS_SECRET_ACCESS_KEY`,
`PTERODACTYL_SETTINGS_KEK`, `webhook_secret`, `hmac_key`, and `private_key` are written in the
clear by a matcher that handles bare `secret=`. Treat any key whose name *contains* a secret
marker — `SECRET`, `PASSWORD`, `PASSWD`, `TOKEN`, `API_?KEY`, `KEK`, `PRIVATE_?KEY`, `ACCESS_?KEY`,
`HMAC`, `CREDENTIAL` — as a secret key across `KEY=value`, `KEY: value`, quoted, and JSON forms.
This matters most on the console path, where an environment dump or plugin config echo is a
routine occurrence and where the system's own protected configuration uses exactly these compound
spellings. Provider-shaped prefixes (`AKIA`/`ASIA`, `ghp_`/`gho_`/`ghs_`/`github_pat_`, `glpat-`,
`xox[baprs]-`) belong in the same pass rather than a follow-up.

Then bound it. An append-only operational log with no retention job, row cap, or age prune is an
availability defect, not a cost concern: one row per console line for every open stream grows until
it fills the volume hosting the database and its backups. Before adding a stream-persistence table,
confirm the host's free space on the *database* volume, confirm the writer stops when the last viewer
leaves (a shared upstream stream that only tears down on error keeps writing with nobody attached),
and put the pruning job in the same candidate as the table. Prefer reusing an existing retention
pattern from the repository over inventing one.

Verify redaction adversarially, never by test name. Construct each secret shape, run it through the
real sanitizer, and assert the credential substring is absent from the output. A negative assertion
that cannot execute (invalid regex literal, one-argument matcher, assertion inside a non-matching
branch) is inert: it reports as passing while the gap stays open. A fixture constant that is an
abbreviated placeholder rather than the real shape (a truncated ellipsis instead of a three-segment
token) exercises nothing.

See `references/operator-console-redaction-and-retention.md` for the coverage matrix, probe recipe,
and retention checklist, and `scripts/probe-free-text-redaction.js` for a runnable adversarial
probe — point it at any sanitizer module and it reports leaking and over-redacting shapes with
surviving-bytes output.

## Rebuilding an operator console against a sparse live API

When the owner rejects a console's panels and wants a rebuild with "visual" screens —
graphs, memory maps, agent activity — the binding constraint is not design skill, it is
**which endpoints actually return data**. Do this before briefing anyone:

1. **Probe every candidate endpoint and read its real shape**, not its name. Call each route
   and record whether it returns populated data, a designed empty state, or a **refusal with
   a reason**. `/api/agents` answering `"this build has no agent spawn/stop API … presenting
   them as a controllable fleet would be an invention"` is a refusal, not a data source.
2. **Write the panel/data-source table into the brief** — panel → endpoint → live / empty /
   refused. Require the worker to return the same table filled in. A panel whose endpoint
   refuses gets a frame that quotes the refusal verbatim and a layout ready to receive real
   data later; it never gets a fabricated chart. An agent-delegation diagram drawn over an
   executor-less build is the same class of lie as an invented benchmark.
3. **Some panels need a configured root to exist at all.** A workspace-graph route often
   returns an error until its root env var is set; enable it and re-probe rather than
   concluding the feature is absent. Graph-shaped routes commonly cap nodes and report
   `truncated`, so state the cap.
4. **Populate demo state through the real API, never by hand-writing data into the UI.**
   Drive the actual write path end to end and let the product's own machinery create the
   records. When a write queues an approval instead of applying, resolve the approval and
   then re-read the collection — the demo then demonstrates the gated flow itself, and every
   object in it is provably real. Record the exact sequence in a `DEMO-DATA.md` naming what
   was created and how, so a populated demo cannot be mistaken for organic usage.
5. **Read the resolve/decision vocabulary from the server, not from intuition.** A decision
   endpoint that accepts `once | deny` and rejects `approve` will *deny* on an unknown
   choice — correct fail-closed behaviour, and silent if you assume success. Verify the
   outcome field before reporting the flow as demonstrated.

### Check the event vocabulary before promising live visuals

When the owner wants windows that show the agent *working* — a chart it builds, a graph it
annotates, a table it fills — the constraint may not be the UI at all. Enumerate the server's
stream event types **first**. A vocabulary of `turn_started / text_delta / tool_call /
progress / approval_requested / turn_stopped / failed` cannot carry a visual: every window you
can build from it is a *receipt* of a tool call, never an instrument the agent authors. Building
the UI against that vocabulary produces exactly the complaint — "it feels like it's doing
things without visuals".

The fix is a protocol addition, not a frontend one: a `Render` event carrying a closed set of
visual kinds (chart / graph / table / diagram / progress_tree / image), a stable `panel_id` so
an update replaces a panel in place, and a `spec` that is **data, never markup**. Three
implementation notes that cost real time to discover:

- **The spec must be bounded data, never markup — and that means validating VALUES, not just
  keys.** A validator that refuses sink-shaped *keys* at any depth (`innerHTML`, `__proto__`,
  `<script`) while only type-checking *strings* is not a boundary. A table cell, node label,
  step label, or series name carrying `<img src=x onerror=alert(1)>` passes such a validator
  and reaches whichever client renders it. Either reject markup/subscript characters inside
  every accepted string, or state plainly in the protocol docs that clients MUST render all
  spec strings via `textContent` and prove it on the client. Never claim "no downstream
  renderer has to sanitise" unless string values are actually sanitised.
- **Do not name a field the same as the enum's serde tag.** An internally-tagged enum on
  `kind` cannot have a variant field called `kind`; rename it on the wire (`render_kind`).
- **Validate server-side against a closed per-kind schema**, and return a stable error CODE
  rather than a message that echoes the submitted text.
- **Verify the stated reason for a representation choice instead of citing a plausible
  mechanism.** Adding a variant can surface a derive bound you did not predict, and the
  first plausible explanation (`arbitrary_precision` breaks `Eq`, so the payload must be a
  string) may be wrong — the real error can be `Deserialize`, not `Eq`. Read the actual
  compiler error, check whether the pinned dependency version really has that property, and
  record the reason you *verified*. Byte-exact journal round-trip is a defensible reason for
  carrying compact JSON text; a guessed trait conflict is not.
- **Adding an enum variant is not done while `unconfigured()` stands in for a real binding.**
  A new tool registered as `Tool::unconfigured()` with no production bind site compiles,
  passes its own tests, and fails every real call with "not bound". Grep for the bind
  function and confirm it is called on the server's startup path before believing the
  feature exists outside tests.
- **Adding a variant breaks every exhaustive match, which is the point.** Fix the consumers
  the compiler names (`zeon-desktop` transcript/view, CLI SSE decoders, schema coverage
  tests) rather than adding `_ =>` wildcards — a wildcard silently drops the new event on
  the floor at each site.
- **Check the byte budgets multiply.** A per-spec cap on the tool side (256 KiB) that
  exceeds the runtime's per-event cap (64 KiB) makes some tool-valid panels unstreamable;
  JSON string escaping adds more. Pick the smaller number as the shared contract.
- **`replace` keyed through a map is not `replace` semantics.** Storing panels in a map by
  `panel_id` makes `replace: false` collapse duplicates into one, contradicting a wire
  contract that says false "adds another". And a replayed panel set only means something if
  the normal emission path writes the panel record — an event journal that stores
  `StreamEvent` while the replay layer reads `RenderRecorded` restores nothing.
- **"Skip the corrupt line" must survive the layer above it.** A journal that increments a
  malformed-line counter while its caller refuses to restore any session with a nonzero
  count is not skip-and-continue; it is count-then-fail. Trace the counter to the consumer
  before describing the behaviour.

A visual panel the agent cannot author is a mock; check the vocabulary before briefing a
rebuild.

### Panel density is a proxy metric, not a verdict

Measuring rendered `innerText` length per panel is a cheap way to find stub screens, and a
17× spread across identically-framed panels is a genuine defect. But the metric misleads in
three ways, and a worker is right to push back on it:

- **A legitimately empty screen is not a sparse panel.** An empty session transcript is an
  honest zero, not a design failure; the fix is a designed empty *state*, not padding.
- **Identical character counts across many panels usually mean the change never reached
  them.** If 13 of 17 panels are byte-identical to the baseline, the worker edited the shell
  and two gaps, not the product — read the count as a coverage check on the diff, not as a
  quality score.
- **Text length says nothing about whether a screen is an instrument.** A panel can be
  text-rich and still be a form; judge density by whether the header row carries a live
  metric and a state dot, not by character count.

Report the before/after table, then judge the screens yourself in a browser. A worker claim
of "verified" survives until you drive the page: unfilled header fields (`data —`,
`uptime —`) are invisible to a text-length check and to a passing build.

### Voice-first surfaces: agent-controlled windows and HUD layout

When the owner wants a console that feels like an *operating system* rather than an admin
panel — "the agent should open windows and show me the charts it makes" — the layout
contract and the data contract are separate deliverables and both need pinning.

Layout: a background instrument (an animated canvas, a presence visual) is `position:
fixed; inset: 0` filling `100vw × 100dvh` as the app's base layer; every other surface is a
translucent HUD pane above it with blur, a thin border, and an anchor origin. Non-negotiables
to verify in the browser, not the DOM:

- the base layer's canvas box equals `innerWidth × innerHeight` (no letterbox, no max-width);
- at rest there is no nav, sidebar, or tab strip — chrome counts as a defect against this spec;
- opening a pane causes **no route change** and the base layer keeps a non-zero visible area
  behind it (compute the uncovered fraction, do not eyeball it);
- panes retract to the base state rather than stacking into a page.

Accessibility as a product differentiator: when the owner uses one hand, **single-action
reachability is a gate, not a nicety.** Every pane needs one-action dismissal (Esc plus a
single close control), every gesture needs a single-key equivalent, and no function may be
reachable only by hover — a pointer-dependent affordance is undiscoverable for the operator
you are building for. Verify by driving real key events, and list the key map in the brief.

### A "reuse this" instruction must be an ID allowlist

A console rebuild that says it may keep one surface — "reuse the voice orb and voice mode" —
will keep the script and lose the feature. The engine file stays byte-identical, the canvas
renders, and the screen silently stops working because the *DOM it binds to* was rebuilt
without the elements.

Before dispatch, enumerate what survives:

1. **List the exact element IDs the reused engine binds.** Diff the old markup for ids and
   require every load-bearing one — `#btn-mic`, `#followup-toggle`, a `#menu-*` group, the
   orb canvas id — to exist after the rebuild. An id that is not named in the brief is not
   protected; the worker cannot guess which of thirty ids are structural and which are
   decoration.
2. **Require `cmp` proof that the ported files are byte-identical**, and require the worker
   to report the id list it preserved. A "port" that rewrites the file is a reimplementation.
3. **State the mechanism in the brief**, not just the prohibition: "the voice engine binds
   these ids at load; a screen that draws the canvas without them loads and does nothing."
4. **Diff the id set after return.** `comm -23` the old id list against the new one: any
   dropped interactive id is a regression even when the screen looks complete and the
   element count is plausible.

Distinguish *restyle* from *restructure* explicitly. If only visual treatment may change,
freeze the DOM and say so.

### Console assets bundled into the binary need a relink to preview

When the served assets are embedded in the executable (a common single-binary pattern),
editing the JS/CSS changes nothing at runtime until the binary is rebuilt. Checking the
running server then reports the old markup and looks like the edits were ignored. Grep the
old binary for a string you just changed — if it is still present, the tree was not relinked.

Sequence a console preview as: edit assets → rebuild the binary → start it on a fresh
loopback port against a **populated** data store → point the preview proxy at that port.
A preview proxy left pointing at the previous instance serves stale data and stale assets,
so read the upstream host out of the proxy config and confirm one response actually carries
the new build.

### A NEW embedded asset needs a route, and every other gate passes without one

Embedding assets inverts the usual static-serving contract: a directory handler serves
whatever is on disk, but `include_str!`/`embed.FS` serves only what is **explicitly
routed**. Adding `web/new-panel.js` and referencing it from the page therefore produces a
404 while the file exists, the build succeeds, the tests pass, `gen_asset_versions.py`
fingerprints it, the deploy reports success, and the page renders — because the markup
arrives and only the script does not. The feature is inert with no error in any log the
operator will look at.

- **Add the route in the same edit as the file.** `include_str!` without a `.route()` is a
  dangling reference by construction.
- **Gate it mechanically, not by remembering.** Run `scripts/check-asset-routes.py`, which
  parses every page for `src=`/`href=` references and requires a matching route (or a
  declared whole-directory prefix) — both directions, so a typo'd path is caught too. Put it
  beside the asset-hash generator in the deploy path; the hash generator *will* happily
  fingerprint a file that is unreachable.
- **Prove the gate can fail** by deleting the route and requiring exit 1 that names the
  exact asset, then restoring. A path-checker that has only ever been green is unexercised,
  and this is the one class where green is the default state of a broken build.

### A `hidden` element is in the served markup, so grepping its id proves nothing

An element that ships `hidden` and is revealed only by a successful authenticated fetch
is **present in the HTML on every page load, including for users who can never see it**.
Grepping the served bytes for its id therefore returns a confident match while the
feature is invisible, unauthorized, or broken — the check cannot distinguish "rendered"
from "present but withheld".

Measured shape: a new credential card was verified with
`curl -fsS <page> | grep -c 'mcpPteroCard'` returning `1`, which was reported as proof the
card exists. It proves only that the string reached the browser, and it would have
returned `1` even if the reveal path had thrown on its first line.

- **Prove the reveal, not the markup.** The acceptance question is "does an authorized
  operator see this surface": sign in with the required permission and confirm the
  element is no longer hidden and carries real values from its endpoint. Verify the
  *denial* side too — as an account without the permission, the element must stay hidden
  and no request should fire.
- **A JS-revealed surface needs the boot path exercised**, which is the same rule as the
  placeholder-forever section above: if the loader throws before `hidden = false`, every
  markup-level check still passes.
- **An empty list is not an empty card.** A reveal that renders zero rows because the
  endpoint returned an empty array looks identical to a reveal that never ran. Give the
  empty case its own visible state (`No <things> configured`) so the two are
distinguishable on screen, not just in the network tab.

### Durable transcripts with no client pointer read as data loss

"My conversations don't come back" is almost never a missing backend. Check the store
before you build anything: if the sessions list and a transcript-by-id route both answer
with real content, the data was never lost — the client simply had nowhere to reach it.

Two independent gaps produce the same complaint, and fixing one is not fixing the other:

1. **No persisted active session.** The shell mints a session id, uses it for the turn,
   then forgets it. Every reload opens a blank conversation beside a full transcript on
   disk. Persist the active id client-side (`localStorage`) and restore it on load.
2. **No announcement when a session is created.** A new id that only exists in memory is
   never adopted by whatever lists or restores sessions. Emit a client event
   (`turn-complete` with the session id) from the send path so the manager makes it
   active and lists it. Without this, a conversation started by talking to the agent
   never appears in the session list at all.

Then build the manager: list, search, resume, rename, pin, clear, new. Read the mutate
routes' request shapes from the server rather than guessing field names.

**Filter the transcript you render.** A stored transcript is not a conversation: tool
output dominates it — full page text, base64 image blobs, raw shell stdout — so a
22-message session can hold six actual messages. Render only user and agent roles, skip
`tool` and `system`, and strip the injected memory-recall preamble from user turns
(it is context the app added, not something the operator said). Say how many messages
you restored *after* filtering, and note separately that the stored transcript is mostly
tool traffic — it also means every turn re-sends that payload to the model.

Resuming restores the visible conversation, not the agent's prompt cache. State that
rather than implying the model remembers.

### Wire every backend surface, then group the launcher

"Make sure all backend features are wired into the HUD" is a coverage task with a
countable answer, not a design task. Do it in this order:

1. **Enumerate the route table from source** — walk the router match arms with
   `search_files` and count by prefix (`voice 10, devices 9, memory 8, session 6, …`).
   That total is the deliverable count, and it is the number to report.
2. **Probe every endpoint and classify the response**: populated · designed empty ·
   deliberate refusal · genuinely absent (404). A refusal rendered in the backend's own
   words is the honest pane; an invented chart over it is not. A 404 means the route is
   not on this build — remove the poll rather than shipping a console error every
   interval.
3. **Give every pane one shared anatomy** — `head → toolbar → section cards → labelled
   kv rows → segmented meters` — and drive them from a single `renderPane` registry, not
   sixteen bespoke renderers. One file owns the data shape of every delegated surface.
   Generators beat hand-written markup: emit the pane sections from the same table that
   the router uses, so a pane cannot exist without its body or its key.
4. **Bind a key per surface and route through one owner map.** Keep a `PANE_OWNER`
   lookup so the shell knows which panes it renders itself and which delegate. Verify by
   opening every pane and measuring body children and text length — a pane that opens
   with an empty body is a wiring miss, not a data miss.

**Twenty-plus panes do not become twenty-plus dock buttons.** Keep the six or seven
high-frequency surfaces in the dock and put the rest behind one grouped `More` menu,
grouped by what the operator is reaching for (Speech / Model / Runtime / Agents /
Devices). A wall of identical chips is a toolbar, and a toolbar that long is
unreadable at a glance — which defeats the HUD.

**A search/filter field must swallow bare-letter shortcuts.** A keydown handler that
only treats `type="text"` inputs as "typing" will fire panel shortcuts while the
operator types `s` into a `type="search"` box. Treat any focused input, textarea,
select, or contentEditable as typing.

### A single-file export is a snapshot, and must say so

When the owner wants to hand the UI to another agent for editing, the usable form is one
self-contained HTML file: inline every script and stylesheet in load order, capture each
`/api/*` response into an `application/json` block, and patch the shell's fetch layer to
resolve from that block. Verify it opens from `file://` with **zero** external references
(`querySelectorAll('script[src], link[href]').length === 0`).

- **Label it visibly.** A banner stating the artifact is a static snapshot, when it was
  captured, and what does not work (streaming, voice input). A static page that answers
  from cached data and looks live is a lie by layout, and it is how fabricated screenshots
  happen later.
- **Escape `</script>` inside inlined JS** before embedding, or the first occurrence
  closes the tag and silently truncates the file.
- **Regenerate rather than hand-edit.** Ship the generator alongside the output so the
  snapshot can be re-captured, and tell the owner plainly that edits made to the export
  do not flow back to the real source — port good changes deliberately.

### A hand-appended module after the boot call is silently dead code

When a console grows by appending feature blocks to one flat script, the boot
invocation ends up in the MIDDLE of the file. Function declarations hoist, but
module-scope `const`/`let` do not, so every module defined below the boot call is
still uninitialised when boot runs.

Measured: `boot()` sat at line 825 of a 2,285-line `admin.js`. The first call into
an appended module threw, the exception was swallowed by the template, and the
dashboard displayed its **loading placeholder forever** — `Checking services…` and
em-dash values — while every underlying endpoint returned correct data.

- **Boot must be the last statement in the file.** Put a comment saying why, or the
  next append reintroduces the bug.
- **A page stuck on its loading placeholder is a JS boot failure, not a data
  failure.** Before debugging the API, call each loader manually from the console;
  if they all succeed, the problem is ordering/definition, not the backend.
- **Verify the page as a whole, not the panels individually.** Each panel can be
  proven by calling its renderer directly while the page itself never boots. The
  acceptance check is "the placeholder is gone and a real value is on screen",
  measured in a browser after normal load.

### A shared KPI/stat renderer must not re-format pre-formatted strings

A generic `kpiRow(host, [[label, value], …])` that runs every value through a
number formatter breaks the moment one caller passes `"$25.00"` or `"4/4"`:
`Number("$25.00")` is `NaN`, and the panel renders `NaN` where real money should be.

- Format only when `typeof value === "number"`; pass strings through unchanged.
- The rule generalises: **a shared display helper must have one input contract.**
  If callers pass both raw numbers and formatted strings, the helper is the wrong
  shape — either normalise at the call site or widen the helper with an explicit
  type check, and say which in the signature.

## Visual coherence and "it looks broken" triage

When the owner says one surface is right and the rest is wrong, the cause is usually two
design systems in one document. Extract the reference surface's computed tokens from the
DOM (`background-color`, `border`, `border-radius`, `box-shadow`, label `font-size` /
`font-weight` / `letter-spacing` / `text-transform`), write them down as the token set, and
diff every other surface against it. "Clean and professional" is not a spec; `1px solid
#e6e9ee`, `14px radius`, `box-shadow: none` is. Changing `:root` alone leaves every colour
and radius literal outside it behind — migrate those too.

Three failure shapes account for most "the chart/page is broken" reports against code that
is actually correct:

- **A theme rule on a class that appears in no template does nothing.** Confirm the
  selector exists in the markup (`grep -o 'class="[^"]*"' <template>`) before believing a
  stylesheet change applies. A class-coverage gate passes while a vendored base sheet
  loaded earlier still wins — coverage proves nothing about which sheet wins, so verify
  load order in the served HTML.
- **A class drawn by JS with no CSS rule renders invisible.** A renderer emitting
  `{ class: "line" }` / `{ class: "area" }` with no matching selector gets SVG's default
  `stroke: none`, so the series is invisible and the card reads as an empty chart.
  Enumerate every class a renderer assigns and give each explicit `fill`/`stroke`.
- **A viewport screenshot can make a working chart look blank.** Before reporting an empty
  chart, probe the DOM: count the shapes, compare the mount's rect to `innerHeight`, and
  check `getTotalLength()`. Non-zero geometry means it renders and the capture is wrong.
  Two reviewers disagreeing about one image is evidence the capture is bad.

**Two different numbers on one screen are not necessarily a bug.** A live ping and the
newest recorded bucket legitimately differ; label the *measurement* (`LIVE NOW` vs
`Current Load`) rather than forcing the values to agree.

For the full defect checklist — axis ceilings, duplicate tick labels, annotation collision
layout, legend naming, grid orphan tiles, the sub-10px floor, and the per-tab audit that
actually switches panes — see `references/chart-and-console-visual-polish.md`.

## Display semantics and fail-closed values

Before editing an operational metric:

1. Identify each source field and its semantic meaning: usage, configured limit, remaining capacity, availability, threshold, or status.
2. Decide whether the UI needs one value or a paired value. If a remaining value is meaningful only relative to a configured limit, render both explicitly instead of using a generic `Remaining` heading.
3. Reject `null`, `undefined`, whitespace-only strings, non-finite numbers, negative values, and malformed units before formatting. Render `Unavailable` or the product's explicit unavailable state.
4. Never depend on implicit JavaScript conversion. `Number(null)` and `Number('')` become zero and can turn missing telemetry into a false healthy value.
5. Keep unit conversion centralized and obvious. For binary memory, use a named GB divisor and a stable precision; do not mix bytes, MB, and GB under one unlabeled column.
6. Add regression tests for missing, blank, invalid, negative, and valid paired values. Assert both the semantic label and the fail-closed output.

### Freshness is part of the value, not decoration

A metric is `(value, observed_at)`. Rendering the value without its age turns a
feed that died hours ago into a confident live reading, and this is the failure
owner-reporting surfaces as "the numbers don't match" rather than "the feed is
down" — because the UI asserts liveness the data does not support.

- **Never label a reading `live`/`current` off a time series' last point.** A
  series endpoint's final bucket is the last *recorded* sample, which may be
  minutes or hours behind wall clock. Derive age from the max sample timestamp and
  compare it to now.
- **Carry `observed_at` in the API payload**, not inferred client-side from a
  truncated axis. A chart whose x-axis stops early still draws a normal-looking
  last point; nothing on screen reveals the gap unless the server sends it.
- **Degrade the badge, not just the number.** Past a staleness threshold, swap the
  affirmative indicator (e.g. `LIVE`, emerald) for a neutral one (`STALE`, amber)
  and relabel the KPI (`Last recorded` + a mono `HH:MM · N h ago` sub-label).
- **Do not recompute history when the tail is stale.** Peak/mean/p95 over the
  window remain correct for that window; only the "now" claim is wrong. Fix the
  claim, leave the statistics alone.
- **Verify both states before shipping**: a stale fixture must flip the badge and
  relabel the KPI, and fresh data must show the live state. One screenshot of one
  state proves nothing about the branch you did not exercise.

Related honesty rule for a first paint: a server list that has not loaded yet is
not a healthy fleet. An empty collection must render as `No <things> configured`
— never `All 0 things online`, which is a health claim assembled from absence.

### A verified fix the owner still cannot see is an asset-identity problem

When the owner reports the *same* wrong number after you have verified a deploy,
the next question is what the browser actually loaded — not what the logic does.
A content change at a stable URL is invisible to every cache in front of it, and
re-reading your own source will keep telling you the fix is present.

- **Colliding `Cache-Control` headers resolve to the permissive one.** Two values
  — `public, max-age=600` from the asset handler plus `no-cache, must-revalidate`
  added by a middleware layer — do not combine into the safe directive. The CDN
  honours `max-age` and serves the previous bundle for minutes after a deploy.
  Emit exactly one directive per response, and give auth-gated shell HTML
  `no-store`.
- **Fingerprint the URL rather than trusting revalidation.** `?v=<content-hash>`
  on every JS/CSS reference turns a changed file into a changed URL, which no
  cache can conflate. The hash must be generated from the file at build time — a
  hand-maintained version table drifts on the first file nobody remembered.
- **A generator that globs one directory silently omits nested assets.** A `*.js`
  glob at the web root misses `web/telemetry/component.js`, so the file you edited
  most is the one left unversioned. Walk subdirectories.
- **A rewriter keyed on HTML attributes misses script-assigned URLs.** Only
  `href="/x"` / `src="/x"` get rewritten; `el.src = "/x.js"` inside a mount script
  does not, so a dynamically injected script keeps a bare, unversioned URL.
  Rewrite bare quoted absolute paths too.
- **Confirm against the served bytes, at both layers.** `curl -s <asset-url> |
  grep -c '<string you just added>'` against the edge copy *and* the origin copy.
  A 200 with the right content type proves nothing about which build answered.

### A control surface must read the row that enforcement reads

The writer/reader divergence above is usually diagnosed as a *data* bug. Its worst form is a
*control* bug, because the operator is told their decision took effect.

A toggle panel that renders row A while the request path enforces row B produces a state where
the switch is visibly **off** and the behaviour is still **on**, with nothing on screen or in any
log explaining the disagreement. Measured shape: a "dry-run" switch wrote `connections.dry_run`
while authentication read `bots.dry_run`, so an operator who turned dry-run off three times was
refused three times by a genuine, correct, stale check — and correctly reported the feature as
broken.

Rules that generalise to any settings/controls surface:

- **Render from the enforcement source.** If two rows describe the same setting, the console must
  read the one the request path reads. Reading the legacy/compat row is how the split starts —
  the UI is then describing an intention the system never consulted.
- **Write every row that can be read.** A `set_controls` that updates only one of two stores is a
  silent partial write; update both in one call so they cannot drift again on the next edit.
- **Repair the stores that already diverged, on open.** A one-time reconciliation at startup, over
  `WHERE a.col <> b.col`, converts existing broken tenants. Choose the value the *operator last
  set on the dashboard* — the row they were looking at when they decided — and never silently adopt
  the more permissive value from a row they never saw.
- **Audit the reconciliation.** A repair that widens write access must leave a record naming both
  prior values (`console(dry_run=0,…) bot(dry_run=1,…)`), not only a log line. "It fixed itself"
  is not an acceptable answer to "why is delete allowed now".
- **Test the pair, not the setter.** Assert that after `set_controls`, *both* the enforcement
  reader and the console reader return the new value — and that reopening a deliberately diverged
  store reconciles it while a consistent store is left untouched.

Beware the safe-looking default when the two disagree: a settings read that falls back to the
permissive value on ambiguity is worse than a refusal. Fail closed, and surface the disagreement
as an unavailable/needs-attention state rather than guessing.

### Before calling a data feed dead, check that writer and reader share a store

"The recorder is dead" is a conclusion, not an observation. A pipeline that has
stopped producing user-visible data has two very different causes, and they look
identical from the chart:

1. nothing is writing, or
2. something is writing perfectly, to a **different store than the reader reads**.

Cause 2 is the common one during a migration, and it is recoverable rather than
lost. Establish which it is before you report an outage: query the newest row in
the writer's target and the reader's target separately, and compare them to now.
A feed with rows seconds old that the chart calls stale is a mis-pointed
connection string, and telling the owner their recorder died is a false alarm they
will rightly reject.

When the two stores diverge, the fix is a **merge plus ownership**, not a
re-point: copy the missing span into the reader's store and give the new process
responsibility for writing it. Otherwise the next deploy re-creates the gap.

### Gap-fill with null, and keep the axis on the bucket grid

An absence of samples and a measured zero are different facts, and a time-series
chart is where they get confused:

- **Emit `null` for a bucket with no sample; never `0`.** Zero asserts "nobody was
  online", which is both false and reassuring during a recording gap. `null` draws
  as absent, which is the truth.
- **Do not clamp a filled-in series to the extent of the data.** Span the requested
  window so missing time is visible instead of silently shortened away.
- **Start the axis on a multiple of the bucket width.** Epoch-anchored bucketing
  (`date_bin`) lands on absolute boundaries; starting your fill loop at the first
data point instead makes every later key miss and real hours render as absent.
- **A merged/backfilled row set must key on the table's real unique constraint.**
  Copying on an invented hash id will collide on `(entity, minute, member)` and
  abort mid-load. Read the actual constraint and use it, so the copy is idempotent
  and re-runnable.

See `references/time-series-telemetry-paths.md` for bucket-menu bounds by point
count, the idempotent merge recipe, and the fold/verify queries.

## Candidate and successor discipline

Pin the exact target repository, base identity, candidate ID, changed-path allowlist, inherited invariants, source hashes, build inputs, artifact manifest, forbidden effects, verifier route, and rollback path.

If any acceptance-relevant source, test, fixture, build output, label, or scope changes after pinning:

- create a successor pin rather than editing the accepted candidate in place;
- regenerate source and artifact manifests from the successor;
- rerun affected deterministic gates;
- obtain a fresh independent read-only review of the exact successor;
- keep the prior evidence attached as lineage history, not as evidence for the successor.

A worker's self-reported completion is not a candidate manifest. Recompute hashes locally and reconcile changed paths against the actual worktree.

## Isolated build and live-dist boundary

Never build or package a candidate directly into a live ignored `dist` directory. Before any possible activation:

1. Read the live release identity and preserve a mode/ownership-aware rollback copy.
2. Stage the current source plus only the accepted changes in a clean temporary directory outside the live document root.
3. Build into a fresh isolated output directory with mocks disabled and the target lockfile/dependency versions.
4. Generate an artifact manifest excluding the manifest file itself; record each path, byte count, and SHA-256.
5. Compare the staged manifest to the accepted artifact manifest and, before publication, compare it to the active directory after exchange.
6. Keep failed or alternate build outputs outside the live tree. Do not delete them without a separate cleanup decision.

If a worker has already touched the live ignored build output, treat that as an activation-boundary incident: preserve the pre-worker release, rebuild cleanly, and require exact artifact reconciliation before publication.

## Deterministic parent gates

Run the smallest complete set for the candidate, normally:

- focused regression tests for the changed page/data path;
- full project tests when the backend or shared contract changed;
- TypeScript/typecheck and source lint;
- `git diff --check`;
- changed-path and forbidden-effect scans;
- credential/secret scan with sanitized output;
- clean isolated production build;
- static bundle assertions for required labels, unavailable markers, route markers, and absence of development-only data;
- exact source and artifact manifests.

Record real command outcomes and evidence paths. Do not weaken a gate because the correction looks small; a small post-review correction still creates a material successor when it changes the pinned candidate.

## Client-only hydration and service-worker cache closure

For a route whose data depends on a URL/query identifier, trace that identifier through the actual client boundary before editing. When the page mounts a client-only island, resolve the route identifier inside the island during its mount lifecycle and validate it before the first detail/history/API call; do not depend on a separate deferred page script assigning a global, because script ordering can make normal reloads race hydration.

Add a focused regression test that asserts the island performs the direct URL lookup before its data calls and that the page no longer assigns the identifier through a late global. Keep the route parameter source local to the component unless the framework guarantees a serialized prop boundary.

When a service worker cache-first path can retain a changed bundle under the same public asset URL, bump the cache generation in the same candidate and verify the source worker, generated worker, and public worker/asset hashes. A shell HTTP 200 or hard-refresh success is not proof that ordinary reloads use the new bundle; keep browser reload-loop verification separate and report it unavailable when no browser harness is present.

## Independent acceptance

Use one independent read-only verifier by default for material operational UI candidates. Give it:

- the exact candidate and artifact digests;
- the canonical source paths and allowed scope;
- the prescribed digest/canonicalization formulas;
- the required UI/data semantics and negative cases;
- the parent gate record;
- the exact live pre-deploy/rollback identity;
- explicit read-only and no-write constraints.

A verifier packet must define how every digest is computed. Do not make the verifier infer JSON canonicalization, tuple/list encoding, delimiter rules, or manifest self-exclusion. If the packet is ambiguous, repair the packet and issue a fresh verifier run; do not interpret a stalled or partial run as acceptance.

Read the durable structured verdict after process completion. If stdout is buffered or the transcript is partial, the verdict file, its hash, and the verifier process completion are authoritative artifacts; interim reasoning is not a verdict. Accept only when the final disposition is explicit, every required check passes for the exact candidate, blockers are empty, and no verifier mutation occurred.

Record Hermes acceptance separately from effect authority. Acceptance never authorizes deployment, restart, public cutover, credential changes, database work, Pterodactyl controls, or Minecraft operations.

## Narrow activation and live read-back

After exact acceptance and separate named effect authority:

1. Deploy only the accepted artifact and any explicitly listed runtime source needed for the data path.
2. Use atomic same-filesystem replacement where possible; retain the prior release and source rollback copies.
3. Restart only the named supervised service if activation requires it. Never manually launch or kill the service.
4. Verify service state, fresh PID/start time, exit status, restart count, readiness/listener, and application startup markers.
5. Fetch each changed public route and the fingerprinted asset over normal TLS. Verify status, content type, route bytes/markers, and exact public asset hash against the active local asset when the edge is byte-stable.
6. Compare the active deployed manifest to the accepted staged manifest.
7. Verify the actual user path, not just the shell: semantic label, unavailable marker, representative data-path marker, and relevant route reachability.
8. Keep visual/browser QA separate. If browser QA is unavailable, report that limitation and rely only on the evidence that was actually completed.

Existing nginx warnings, deprecation notices, or unrelated failed units must be reported as residuals, not silently repaired during a bounded UI activation.

## Scope boundaries for operator surfaces

A telemetry-label correction must not expand into power, console, file, restart, migration, fleet, credential, or unrelated control-plane operations. Preserve existing server counts, routing, actions, linked-panel reporting, authentication boundaries, and data ownership unless the candidate explicitly and separately changes them.

For Minecraft/Pterodactyl admin panels, UI deployment does not authorize Pterodactyl API calls or Minecraft server operations. A public route returning 200 proves only shell reachability; it does not prove authenticated control behavior or live panel linkage.

## A capability gate must name a capability that EXISTS

An admin UI that hides navigation by permission is one string away from deleting the
feature. The whole failure is silent by construction: nothing 500s, nothing logs, the page
renders correctly, and the operator reports a tab that "disappeared" against a build that
looks fine.

Measured shape: a sidebar hid any tab whose key the account lacked —

```js
const need = TAB_PERMISSION[t.dataset.tab];
if (need && !can(need)) t.closest(".sidebar-menu-item, li")?.setAttribute("hidden", "");
```

— and the map said `servers: "minecraft.servers.read"` while the backend catalogue defined
only `minecraft.servers.crud` and `minecraft.players.edit`. No `.read` existed, so `can()`
was false for **every** account including superadmin, and the row was hidden with no error
on the page, in the console, or in the log. A second tab (`supporters: "billing.read"`) had
the same defect against a catalogue whose donation permission is `donations.read`.

- **Diff the frontend's capability map against the backend's catalogue, mechanically.** Both
  sides are enumerable text; a regex pass over the two finds this in seconds and reading the
  code finds it never. Run `scripts/check-nav-permissions.py` and require zero undefined keys.
- **Put that check in the deploy path, not in a review checklist.** The defect is invisible to
  every gate that exercises the app (`cargo build`, `/healthz` 200, browser smoke on a seeded
  superadmin) because a superadmin usually *has* everything — this bug survives precisely
  because the account used for testing bypasses it. A gate that cannot run green on the broken
  build is worth more than any amount of tab-counting.
- **Verify the deploy actually carried the change.** Assets embedded in the binary mean the
  served markup only changes after a relink; grep the newly built artifact for the corrected key
  and the old one, then confirm the installed file's hash.
- **Treat "the feature vanished" as a gating question before a data question.** Confirm the
  pane's markup, its JS loader and its API route all still exist; if they do, the thing that
  removed it from the screen is a conditional render, not a missing implementation.

## Pitfalls

- Generic `Remaining` labels hide whether the value is remaining capacity, available capacity, or a threshold.
- `Number(null)`, `Number('')`, and similar coercions produce misleading zero telemetry.
- **A silent `catch` in a loader is a placeholder generator.** `try { ...; render(x) } catch (_) {}` leaves whatever the HTML shipped on screen forever when any step throws, so a loader bug is indistinguishable from a slow network. Split fetch from render, and on failure write a real unavailable state (`Could not reach the X (reason)`) rather than returning quietly.
- **Authored sample values baked into markup survive every load failure.** Numbers written into the HTML by a design file (`27 current`, `+17.4%`, `us-east-prod-04`) render before any JS runs and stay up when the fetch dies. Initial markup should carry neutral placeholders that only the real loader replaces.
- **An imported chart carries its sample in the code, not only in the markup.** Fixed axis maxima and tick arrays (`yMax = 21`, `[0,5,11,16,21]`), annotation pins at hardcoded bucket indices, per-lane scale constants, and invented denominators (`/ 80 slots`) are all transcriptions of someone else's dataset. They clip real peaks invisibly and label real points with values that never occurred. Derive every axis bound from the loaded data, place annotations by scanning the series for the actual extremum, and take capacity from a live source or render nothing.
- **Do not identify a whole chart by its first series.** `series[0]` is whatever the API ordered first, and a legitimately idle server there reads as a broken chart. Aggregate across series before concluding anything, and name the series you inspected.
- **Never `git checkout -- <file>` to undo a bad edit to a file holding uncommitted work.** It reverts to HEAD and discards every uncommitted change in that file, including the ones you were keeping. Repair the edit in place, or commit/stash first.
- **`pkill -f <pattern>` can kill your own shell** when the pattern text appears in the command line you just typed. Resolve the PID from the listener (`ss -ltnp | grep :PORT`) and `kill` that instead.
- **A token-only theme override leaves hardcoded literals behind.** Before promising a new palette from a token block, grep the stylesheet for colour literals *outside* `:root`: those selectors keep the old identity and the result is a half-themed surface. Either author a full stylesheet or migrate the literals into tokens first.
- Reusing an original pin after a later label/test/backend correction invalidates the review chain.
- Building in the canonical live `dist` makes source and artifact identity ambiguous and can activate worker output accidentally.
- Treating a worker's build log or a service-active state as proof of live user-path correctness.
- Inferring verifier acceptance from a partial transcript, stderr exploration, or a process that has not emitted a durable structured verdict.
- Letting a verifier guess digest formulas or search broadly for a matching hash; repair the packet instead.
- Deploying a combined UI redesign when only the narrower telemetry correction was accepted.
- Reporting a route's HTTP 200 as proof that the authenticated dashboard rendered real data.
- **Treating "reuse the orb / keep the voice panel" as satisfied by copying the engine file.**
  A rebuild that ports the script but drops the ids it binds loads the engine and silently
  does nothing. Enumerate the required element ids in the brief and diff the id set on
  return.
- **Previewing a console whose assets are compiled into the binary without relinking.** With
  embedded assets, editing the CSS/JS changes nothing until the executable is rebuilt, and
  the old build looks like the edits were ignored.
- **Leaving the preview proxy pointed at the previous instance.** Stale upstream means the
  owner reviews stale data and stale markup against a populated-looking demo; confirm the
  proxy's upstream host and check that one response carries the new build before presenting
  the URL.
- **Grepping the served HTML for a `hidden` element's id as proof a feature exists.** The
  element is in the markup on every load whether or not it can ever be revealed; exercise
  the authenticated reveal and the unauthorized denial instead.

**A vision reviewer's finding is a hypothesis. Measure before you fix or report it.**
A vision pass on a screenshot is genuinely useful for composition, hierarchy and "this reads as
assembled rather than designed" — judgements no DOM query produces. It is unreliable for
geometry: it reads a **scroll container** as a layout defect ("the pager overlaps the last
row") and a **proportional bar** as broken when the smallest value is legitimately near-zero.

- **Refute or confirm with a measurement before acting.** For overlap, compare the two
bounding rects (`Math.round(a.bottom - b.bottom)`) *and* read `scrollHeight` vs
`clientHeight` plus `getComputedStyle(el).overflowY`. A list with `scrollHeight 1633`,
`clientHeight 620`, `overflowY: auto` and `overlapPx: 0` is a scroll container working
correctly; the partially visible row is the fold, not a bug.
- **A near-invisible smallest bar is data, not styling** when the top value is thousands and
the bottom is single digits. Give the fill a minimum width so the row is perceivable, but do
not "fix" the scale.
- **A CSS `opacity` on a track container also fades its children.** `opacity` is not
inherited-but-additive: a `.bar-track { opacity: 0.12 }` renders its `.bar-fill` at 12% of
full strength as well, so every bar looks empty while the markup and widths are correct. Put
the low-alpha intent on `background`/`stroke` (`rgba(...)`) instead of on `opacity`.
- **Report the refutation, not just the fix.** Saying "the reviewer flagged X, measurement
shows X is correct behaviour" is the evidence that the gate works; silently dropping it
looks like the finding was never checked.

### Console errors on a proxied host are often the EDGE, not the app

A strict CSP (`script-src 'self'`) plus a CDN/proxy in front of the origin produces a
characteristic error pair on an otherwise-working page: an inline-script violation and a
blocked analytics script on a host you never referenced. That is the edge **injecting** into
the HTML, not your page.

- **Diff origin bytes against public bytes** before changing anything. Fetch the page through
the public host and through a loopback `--resolve` to the origin; a body that gains a
`<script>` block only on the public side is injected at the edge.
- **Count your own inline scripts at the origin.** Zero there and one in the browser means
the extra one is not yours. Assert `document.querySelectorAll('script').filter(s => !s.src).length`
against the origin-served page, not the proxied one.
- **Do not fix it with `'unsafe-inline'`.** On a page holding API keys that trades a console
line for the whole CSP. Name the zone-side toggles to the owner instead (bot-fight/JS
detections, Rocket Loader, web analytics) and say plainly that they are cosmetic.
- **Do not allow the injected inline script by hash.** It embeds a per-request token, so no
stable hash exists; a hash-based allowance silently fails on the next request.
- **Re-run the console check in a FRESH browser target.** Console entries persist across
navigations in one tab, so a second run inherits the first run's errors and reports failures
from pages you are no longer looking at. Open a new target per gate run.

### Every list that can grow needs a pager, and the page must report its own totals

A catalog of 200+ records and an unbounded audit log rendered in full is both a performance
defect and a lie by omission — the reader cannot tell more rows exist. Page **server-side**
with `limit`/`offset` clamped to a sane maximum, and return `matched`, `offset`, `count`,
`has_more` (and a `total`) so the client can label the page honestly.

- **Filter before the slice.** A search that filters the page already downloaded silently
searches 25 of 222 records. Filter, then paginate, then return `matched`.
- **Read the paging fields off the object that actually carries them.** A renderer handed
  `acc.usage` when the totals live on `acc` reads `undefined`, falls back to the visible row
  count, and reports "page 1 of 1" over thousands of rows. Verify by calling the endpoint and
  comparing its body to the rendered label — when the API is right and the label is wrong,
  the bug is the plumbing, not the query.
- **Reset to page 1 when a filter changes**, or the user is stranded on page 5 of a 2-page
  result set.
- **Label the visible window, not the maximum.** `offset + count` is "showing 50 of 222";
  `pages * limit` is the same number on every page and reads as a wrong total.
- **Prove paging by clicking, not by poking internals.** A closure-scoped `state` is not
  reachable from an injected probe; drive the real Next/Prev controls and assert the first
  row changes and the label advances.

## Reporting contract

Report concisely in this order:

```text
STATUS=PASS|BLOCKED|REJECTED|LOCAL_ONLY
CANDIDATE=<id, path, digest>
ACCEPTANCE=<Hermes record and independent verifier evidence>
DEPLOYMENT=<not performed or exact bounded effect>
LIVE_EVIDENCE=<routes, assets, service, manifest, user-path checks>
ROLLBACK=<retained paths and tested/restorable target>
BLOCKERS=<none or exact blocker>
OWNER_ACTIONS=<none or separately authorized effects>
```

Write the report in the language the owner is writing in, and stay in it. Do not
narrate steps in another language mid-task.

**Language drift is a live failure under mixed-model routing, not a one-off slip.** A
model swapped in mid-session can start answering in a language the owner never used,
and re-stating the goal does not fix it. Treat the owner's language as a standing
constraint of the task: when a reply is about to be sent, check its language against
their prompts, and if a routed model keeps drifting, say so plainly and continue in
their language rather than apologising in the wrong one. A workload in English that is
reported in another language is a defect even when every technical claim is correct,
and the owner will read it as the work itself being wrong. State separately — and only
when true — whether the drift reached any artifact: source, markup, or rendered page.
Confirm that by scanning the rendered text and the diff for the drifted script's code
range rather than asserting it from memory.

Never call a candidate deployed because its source or build exists. Never call a full UI redesign accepted because a narrower telemetry successor was independently accepted.

## References

- Canvas/WebGL scene layering, one-loop frame ownership, capability detection, and spawn
  effects: `layered-canvas-animation`.
- Measuring canvas paint, frame rate, and motion over raw CDP:
  `raw-cdp-ui-inspection`.
- Operator-console redaction coverage matrix, adversarial probe recipe, inert-assertion checks, and retention checklist: `references/operator-console-redaction-and-retention.md`.
- `scripts/check-nav-permissions.py` — runnable gate: diffs a frontend nav/permission map against the backend catalogue and exits non-zero on any undefined key. Put it in the deploy path.
- `scripts/check-asset-routes.py` — runnable gate for EMITTED assets (`include_str!`/`embed.FS`): parses page `src=`/`href=` references and requires a registered route for each, both directions. The build, the tests, the hash generator and the deploy all pass while a new asset 404s; this is the gate that catches it.
- RAM/telemetry label correction, exact successor review, isolated build, and public hashed-asset read-back: `references/ram-telemetry-live-cutover.md`.
- Time-series telemetry paths, bucket menus, and cross-store merge:
  `references/time-series-telemetry-paths.md`.
- Chart/console visual polish — token extraction, JS-class render bugs, blank-chart
  triage, annotation collision layout, and the per-tab surface audit:
  `references/chart-and-console-visual-polish.md`.
- Pair with `mui-development` for MUI APIs and component implementation.
- Pair with `professional-dashboard-designer` or `design-sensitive-ui-candidate-work` for information architecture and visual QA.
- Pair with `candidate-acceptance-verification` and `production-change-verification` for broader candidate/effect boundaries.

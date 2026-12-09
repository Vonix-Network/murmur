---
name: zeon-console-ops
description: Use when operating or developing the Zeon HUD console.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/zeon-console-ops sha256:064e47b46c5bd86a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Zeon console operations

## When to Use

Use when the owner names Zeon, the Mission Control HUD, its console service, zeon.html, Zeon settings/voice/providers panes, or the Zeon build/deploy/test loop.

Zeon is the agent Mission Control HUD + console (Rust `zeon-server`, HTTPS on LAN). Discover the current repository, service, bind address, served assets, and token source from live state. `/` and `/hud` are separate surfaces: inspect the actual route and embedded asset before editing or building; do not assume one HTML file serves both.

**Do not assume the LAN IP.** It is DHCP-assigned and changes when the host moves between Wi-Fi and Ethernet. Read it live before any bind/probe work: `ip -j -4 address show` and take the `enp*`/`wlp*` global-scope `addr_info[].local` matching the unit's `ZEON_BIND` — the host can hold a wired and a wireless address at the same time, so "the host IP" is ambiguous. A stale IP in the unit is the single most common cause of the service failing to start with `Cannot assign requested address (os error 99)` — see the bind pitfall below.

## Never infer a UI from CSS or source — render it and measure it

**This is a hard rule, not advice.** Reading the stylesheet and reasoning about what
it must look like produced four confident wrong conclusions in one pass. The owner
had to stop the work and say so: "never infer from CSS or code when you have a way
to get UI preview".

- **Render, then measure.** `scripts/measure-rendered-ui.py <file-or-url> --hash '#providers' --width 1440`
drives headless Chrome over CDP and prints each element's box and the computed
properties that decide layout. See `references/ui-measurement-and-review.md`.
- **`MISSING` and NOT VISIBLE are different bugs.** `MISSING` means the selector is
absent — usually the page never mounted (a CSP refusal, a thrown script). NOT
VISIBLE means it mounted and the element is genuinely hidden. Never conflate them,
and check `typeof window.ZeonApi` before reading any geometry.
- **Measure at 1440 / 1024 / 900.** 900 is the console's own breakpoint; that is
where a single-column rule proves itself.
- **A screenshot alone is not a measurement.** File size and pixel count say the
page drew something. Only geometry says whether the box is the right size.
- **Report box sizes, not adjectives.** `grid 958px, three 310x28 fields per row at
1440; 798px single column at 900` is evidence; "looks better" is not, and the owner
will not accept it.
- **Prove the fix against the DEPLOYED surface, not just the source bundle.** The
bundle measures the source tree; after deploying, repeat the measurement against
the live URL with the bearer header. Equal numbers prove the build shipped the CSS
you fixed; a mismatch means the deployed binary predates the commit.
- **Capture the deep link on a COLD load, not only the view you navigated to.** The
happy path passes while the entry path fails: a view that populates its data when you
arrive from another tab renders correctly, and the same hash opened directly on a fresh
page renders empty because the fetch that fills it is triggered by the *other* view. Screenshot
both, in separate fresh tabs, and assert the element count on each. Reporting a fix from the
navigated-to view alone is how a broken rail link ships as done.
- **Screenshot your own claim before reporting it.** Rendering the surface you just fixed is
  the only check that catches a fix that is deployed, syntactically clean, and still wrong —
  and it is cheap once the CDP harness exists. Two defects in one session were found this
  way after the code review had already passed them.

Three layout defect classes recur because they are invisible in the stylesheet —
probe for all three on any new pane (detail in the reference): a row-shaped flex
basis (`flex: 1 1 14rem`) leaking into a column parent and becoming a HEIGHT; a
class that out-ranks `[hidden]` (`[hidden] { display: none !important; }` fixes the
whole class); and a grid declared against the viewport instead of the container it
actually lives in.

### A page that redirects to /login makes an authenticated probe look like a dead app

`GET /` answers **302 to `/login`** with no owner cookie, so a CDP harness that plants the
bearer in `localStorage` and then navigates loads `auth.css` + `auth.js` and a bare 401 — no
composer, no session, no API calls. That reads exactly like "the page never booted" and sends
you debugging a script fault that does not exist.

- **A browser cannot send a bearer on a navigation.** Authenticate the way a person does:
  `Network.setCookie` the owner `venix_session` *before* the first `Page.navigate`, then plant
  the token too so the page's own `fetch` calls carry it. Two credentials, two layers.
- **`curl` with the header proving 200 does not prove a browser sees the page.** Compare all
  three: header (`200`), no credential (`302`), cookie (`200`).
- **Read the storage store the app actually uses.** Session identity is `sessionStorage`
  key `zeon.console.session`, not `localStorage`; a probe reading the wrong store reports
  `null` and a working resume looks broken.
- **Match the value setter to the element type.** An `<input>` needs
  `HTMLInputElement.prototype`'s `value` setter, a `<textarea>` needs
  `HTMLTextAreaElement`'s. The wrong one writes nothing, the send handler correctly
  returns early on an empty string, and the result is a zero-network-request "it is broken"
  while the app was fine.
- **A click on a control that changes identity mid-state is not that control.** During a turn
  the Send button becomes Stop, so clicking `#ms-send` mid-turn correctly *stops* the turn
  rather than sending. Read the control list (`document.querySelectorAll` over the send/stop
  ids) before asserting a second send was refused.

## Owner UI standards (apply to every HUD change)

- **One collapsible per turn, holding everything it did.** The owner's shape is: message, then a single disclosure with all the tools inside, then the summary. A live turn and a finished turn must render the SAME element — if the live view shows one `Working · N tools` block and the replay produces one `<details>` per recorded thought/work block, the transcript visibly changes shape the moment the record arrives. Merge on replay rather than emitting per-block disclosures. Two things a merge silently loses and must preserve: the block-level `failed` mark, and a thought that carries only `events` with no prose (requiring `text` drops the fact that the agent thought before acting).
- **Streamed reasoning needs a reading rhythm, not a burst.** A fast model emits a whole reasoning block at once, which is unreadable. Give a live thinking block a blinking caret and an eased scroll to its own bottom, and fade each arriving chunk in; drop the caret when the block stops streaming. Honour `prefers-reduced-motion` and keep the text fully present either way, so nothing depends on the animation having run.
- Every pane/surface needs a VISIBLE launcher: a dock button and/or a More-menu entry. A hotkey alone is invisible to the owner — "i dont see in web ui?" means the entry point was keyboard-only. New panes get `PANE_KEYS` mapping AND dock/menu entry in the same change.
- Settings rows are real controls, not refresh-dependent buttons: `Switch` rows are track+thumb toggles (`setbtn switch` with `.track`/`.sw-label`) that flip optimistically and revert only on save failure; selects and text rows must also write the saved value into the client state object so the next render shows it without a page reload.
- When the owner asks to remove a control (e.g. the STT quick-toggle), delete the markup; JS references may stay if they are null-guarded — guards make them inert, removing markup removes the button.
- A subsystem that has its own panel (voice/STT/TTS, providers) must NOT also expose toggles in the generic settings renderer. Schema groups for those surfaces stay out of the generic renderer or are removed.
- Never echo credential values to the client: settings/credentials APIs return names + present state only.
- Controls are NOT per-pane: every textbox, dropdown, search field and textarea shares ONE unified dark treatment (rounded ~8px, accent border, focus ring via `box-shadow`). Delete legacy per-pane control overrides instead of restyling them — the unified block (`set-panels`/`set-grid`/`set-row`/`env-row`) is the only styling source.
- Panels need breathing room, not density: panel padding ~16/18px, grid gaps ~12px, card padding 12–14px with radius 12. The owner rejects jammed layouts ("very jammed") — when a pane grows more rows, grow the spacing, not the cramming.
- Focus inside an open pane is TYPING INTENT, not command intent: bare-letter pane hotkeys must not fire while `e.target.closest('.hud.open')` (dock + Ctrl+K still switch panes), and `openPane` must focus the pane's first `input/select/textarea` or the pane itself (`tabIndex = -1` on pane sections), never a stale element outside the pane. Without this, typing in a panel cascades into pane toggles and steals focus to the agent composer.
- **Keep the two routes distinct; `/hud` is the interactive assistant mode.** Owner requests for panel navigation, guided content, focus/highlighting, supported settings changes, quick provider/model switching, terminal tools and on-demand memory/session lookup target HUD—not dashboard-only implementations. Preserve original HUD visual design, transparent navigation and voice/orb behavior; keep dashboard chrome on `/`. Necessary explicitly requested HUD behavior changes supersede the historical byte-identical constraint: pin a successor digest and prove visual nonregression rather than excluding functionality to preserve old bytes.
- **Implement all supported HUD interactions, not a Providers special case.** Derive semantic targets from actual panels/tabs/routes. Deliver registered typed actions to the authenticated originating UI audience, acknowledge execution, support user interruption and reject foreign/stale targets. Never substitute shell/curl, arbitrary JavaScript, new OS windows or requests for pasted bearer tokens. Settings/model tools must apply the requested scope, update HUD state and read back effective next-turn routing; ordinary authorized changes should not add needless confirmation. Real terminal tools need cwd/output/exit status, cancellation and tracked background jobs while retaining sensitive-effect safeguards.
- **Build the whole office suite, not just Sheets.** Inspect GenOffice and the relevant ArtCraft apps as source references, then implement an original, optimized web suite spanning Docs, Sheets, Slides, Notes and IDE. Preserve real persistence and format workflows; a styled toolbar or isolated spreadsheet is not suite completion.
- **Treat desktop and web creative apps as separate deliverables.** Evaluate a licensed PhotoCraft-based native desktop fork for Linux and Windows while building the photo editor's WebUI from scratch; share verified Rust engine or formats only where practical. Neither an embedded desktop window nor a mockup satisfies the web requirement.
- **Render agent Markdown safely, in its own file.** The agent is instructed to answer in Markdown, so the transcript must render it — a renderer that only knows headings, bullets and blank lines turns a stock table into one paragraph of pipes and leaves `**bold**` literal. Ship it as a standalone pure DOM builder (`zeon-markdown.js`, UMD, no console knowledge) so it is testable against a fragment without a page. Cover pipe tables with column alignment, ragged rows padded to the header width, and a wide table scrolling inside its own wrapper rather than the transcript; fenced code with the language recorded and blank lines preserved; headings capped below the page's own level; lists, blockquotes, rules; inline bold/italic/code/links; and consecutive lines joined into ONE paragraph.
  - **Nothing reaches an `innerHTML` sink.** Build every node and set every string as text. A model's answer is untrusted — it can quote a page or a file — so a renderer that parses it as markup turns a quoting bug into an XSS. Assert the negatives: `<img src=x onerror=...>` renders as visible text with **zero** elements created, and a `javascript:`/`data:` link renders as its label with **no anchor**.
  - **An unparsed block is shown verbatim, never dropped.** A table that fails to render must look wrong, not look empty. An unclosed fence runs to the end as code rather than dumping the remaining lines as prose.
  - **A renderer that failed to load must degrade to plain prose, never a blank message.** Guard the delegation with `typeof` and keep the old line renderer as the fallback.
  - **Loading a UMD asset under jsdom: use `require`, not `window.eval` and not a `<script>` element.** `window.eval` does not give the wrapper the page's global (`this` is not the window, so the global is never set and the test asserts against nothing), and a script element never executes without jsdom's `runScripts`. The module export is the same function the page global receives.
  - **Every new `UiAsset` arm needs `csp: CSP_STRICT`.** The struct is exhaustive, so a missing field is a compile error — but the natural copy of an existing JS arm is easy to truncate. Build immediately after adding an arm.
- **Every surface that prints model output must LOAD the renderer — a renderer wired into one surface is not wired into the other.** The console imports `zeon-markdown.js` and renders tables, lists and headings; `/hud` paints `body.textContent = draft.text` in both its `say()` and its streaming `hudDelta()`, so on the surface the owner actually speaks to every table, price list and heading arrives as one undifferentiated block. That reads as "no rendering" and gets reported as a new bug each time, because the renderer's existence in the tree looks like proof it applies. Check `grep -c ZeonMarkdown <surface>.html` per surface: zero means that page has no renderer regardless of how correct the module is.
  - **Swap the paint, not the append.** A streaming path must append into the mounted markdown container rather than re-rendering the whole block per frame, or the fix reintroduces the layout cost the renderer was optimised to avoid.
  - **The USER bubble stays plain text.** Rendering an operator's own `**` into bold misrepresents what they typed; only assistant output takes the markdown path.
  - **A per-surface stylesheet needs the block rules too.** `zeon-markdown.js` emits `.md-table`, `.md-list`, `.md-p` and friends; those rules live in the console's CSS, so a different page's stylesheet must gain them scoped to its own bubble class or the markup renders unstyled.
- **Verify rendered output and injection negatives in the real UI**, not only in the jsdom suite.
- **Make voice conversational.** Voice mode must produce audible replies with an out-of-box personality and expressive delivery where supported. Distinguish TTS/provider capabilities from prompting, expose failures, and test real playback and interruption rather than treating returned text or a synthetic tone as proof of speech.
- **Push, do not poll, for anything the server already knows changed.** The HUD's perceived lag is a poll inventory, not a rendering problem: session identity is re-derived by `setInterval(followSession, 2000)`, `/api/approvals` is fetched by **two** independent pollers (5s and 15s), open panes re-run every `EVERY = 10000`, and toggles re-read every 1s. Audit the interval inventory (`grep -n 'setInterval\|setTimeout' hud.html`) before optimising CSS, delete duplicate pollers, and move state-style updates onto the existing authenticated per-session SSE channel. Keep one poller per resource at worst; coalesce bursts into one render frame; drop/merge stale intermediate state events but never token deltas.
- **Animation hides latency; it must never fake or delay state.** A configurable message entrance (fade / pop-from-centre / slide / none) is a presentation option, persisted and applied live — but the entrance must never gate the state commit, block input, or let a failed action read as a success animation. Honour `prefers-reduced-motion` and an explicit `none`. Animate the message container once; token appends must stay cheap or "smooth" becomes stutter. HUD-only unless the owner asks for `/`.
- **A policy-management pane must be proven to agree with its own enforcement engine.** For a Jail Manager, the dry-run path tester has to return the same allow/deny verdict as the real tools on the same inputs, by calling the actual resolver — a manager that disagrees with enforcement is worse than none. Reuse the existing settings service and its validation (no parallel write path), never widen the policy to simplify the UI, and treat broad-root widening (`/`, a home directory) as a distinct confirmed action that is logged.

## Reference parity and token-efficient context

- **Use Hermes Agent Desktop source for Hermes-style provider UX.** Inspect its actual model picker, provider settings, custom-endpoint editor, stores, backend calls and tests before designing; CLI resemblance or generic settings fields do not establish Desktop parity. Separate the quick searchable provider/model selector from Accounts, API keys, Custom endpoints and Local management. Trace discovery, validation, persistence and effective activation; expose unsupported protocols or sign-in flows honestly. Check licensing before copying implementation.
- **Implement demand-driven memory and session recall.** Keep deliberately approved compact identity/safety guidance distinct from retrieved history. Do not prepend automatic recalled-memory blocks to every user message; use authorized, bounded memory lookup and session-search/targeted-transcript tools with pagination, provenance and deduplication. Treat retrieved text as untrusted tool data, never a new user instruction. Trace all buffered, streaming and SDK entrypoints, then capture synthetic provider requests to verify normal turns omit recall blocks, explicit lookup stays bounded, foreign-session access fails, and retained results are not duplicated. Measure request bytes/tokens before claiming savings; source changes alone do not prove optimization.
- **Distinguish UI-action capability from conversational description.** For requests such as opening a provider menu, trace the registered action through the session-bound browser consumer and verify the visible panel opens. A model saying it has no interface is not proof the UI is absent; changing memory framing alone does not establish action wiring. **But the model is sometimes right, and the two failures look identical from the transcript.** A model that says "I have no tool that opens UI panels" is either describing a missing tool or correctly reporting an unreachable one — so settle it by reading the tool list the model was actually given, not by trusting either side: `POST /v1/chat/turn` with "list every tool name you can call" and read the assistant reply. If the tool IS listed, the defect is in its arguments/validator; if it is NOT, check the four layers below. Do not "fix" the model's framing when the tool is genuinely broken, and do not build the tool when it is already there.

## Independent-verifier briefs need a stop-condition

A falsification brief with N claims and no cap produces an unbounded lane. `verify-tts78` ran **53.5 min / 142 tool
calls / 10.0M tokens** on a 7-claim brief and was still shopping for a 3rd/4th defect after already holding enough to
reject — **no verdict artifact existed for 53 of its 53.5 minutes**. That is a dispatch defect, not a verifier defect.
Every verifier brief must carry: (1) an explicit probe-scope cap, (2) "write the verdict artifact BEFORE further
exploration", (3) permission to stop at the first conclusive falsification. Also hand the verifier the base-parity
results the parent already established, so it does not re-derive them (this lane re-ran clippy base-parity ~30 min
after it was already known).

Conversely: a verifier that IS progressing monotonically is not looping. Distinguish the two by **command
uniqueness** (134/142 distinct here), by **new falsification modes per build** (9 modes / 8 builds), and by checking
the candidate tree stayed clean (`files_edited_by_reviewer=NONE`, 0 dirty). Repeated-LOOKING probe invocations that
each add a scenario are progress; the same command re-run unchanged is a loop.

A one-shot CLI lane has **no steer channel** — the parent cannot tell it to wrap up mid-run; the only levers are wait
or kill-and-lose-the-verdict. Another reason to cap in the brief.

## Mutation controls must mutate the layer the claim names

A mutation that disables the *seam* proves nothing about a claim phrased at the *route* level. Disabling the native
seam made claim 5's "no request was sent" assert hold — read as passing — but the route still reached the **legacy**
engine and returned 200 audio. The independent verifier caught what the parent's own control missed. Mutate at the
exact layer the claim names, and treat "assertion passed under mutation" as a signal to re-read the assertion, not as
proof.

## Serving a console asset is a THREE-place contract — audit it with a census

A pane that exists on disk is not a feature. Three separate places must agree, and a
missing one fails silently: the panel simply never registers and nothing errors.

1. **`include_str!` const** in `service.rs` (`pub const ZEON_<NAME>: &str = ...`);
2. **`"/ui/<file>" => UiAsset { body: ui::<CONST>, content_type, csp: CSP_STRICT }`** arm;
3. **a `<script src="/ui/<file>">` tag** on the page that hosts it (`zeon-console-host.html`
   for `/console`; `zeon.html` for the dashboard).

Audit the whole surface with one census rather than spot-checking — compare four sets:
files on disk, keys in the `/ui/` map, `include_str!` consts, and names referenced by any
HTML/JS. Dead weight = on disk but not served; a broken arm = served but absent on disk;
orphan const = declared but never referenced in the map. Measured on a healthy tree this
returns **served == on-disk and zero in every other bucket**, which is the assertion to
repeat after any asset change.

- **Never delete an unserved asset as "dead weight" on the strength of the census alone.**
  The census proves it is unreferenced; it does not prove it is unwanted. An unreferenced
  pane is usually a lane candidate that shipped and was never wired — check whether it is a
  real feature (its API clients, its CSS classes, its panel id) and wire it. Deleting it is
  an owner decision, not an audit side effect: the owner's standing instruction is that
  everything is properly wired, not that surplus code is pruned.
- **A pane id must be unique or `Console.register` refuses it** (`[zeon] duplicate panel id`,
  logged, panel never appears). Two panes covering the same subject are legitimate — a
  proposals manager and a library browser both concern skills — so give the newcomer its own
  id and label rather than replacing the incumbent.
- **A gate for a newly wired asset belongs in `run-suite.sh`.** That runner already records
  the rule ("A gate not in the gate is not a gate"); a test file sitting outside its
  `for module_gate in ...` loop only runs when someone remembers.

## "Properly wired" is the owner's standing standard — audit for these four shapes

The owner's instruction is that **everything is properly wired**, and that a file in
the tree is not a feature. Four distinct wiring failures shipped in one codebase;
check every one before reporting a surface as complete.

1. **A module file with no `mod` declaration is never compiled.** `provider_catalog.rs`
   sat in `src/` with a working async HTTP probe, referenced by nothing, because
   `lib.rs` never declared it — so the compiler had never seen it, and it had drifted
   into code that could not compile (a blocking client builder against the async
   reqwest features, an `.await`-less `.send()`). Symptom: `cannot find <module> in
   the crate root` the first time you try to call it. Rule: a new `src/<x>.rs` needs
   its `mod`/`pub mod` in `lib.rs` in the same change, and "the code exists" is never
   evidence it runs.
2. **Two implementations of one rule will disagree, and the loser fails at the
   second half of a flow.** The credential-name shape (`UPPER_SNAKE`) had **four**
   copies; two forbade digits, so `G0I_API_KEY` saved fine through
   `POST /api/providers/endpoints` and then failed at the settings write that
   "Use" performs. Grep for the predicate (`is_ascii_uppercase`) across the crate
   before trusting any validation, and collapse copies onto one `pub(crate)`
   function. Any *test* that re-states the rule is a fifth copy waiting to disagree.
3. **One home per setting.** `voice` and `workspace` were simultaneously rail icons
   and groups inside Settings, so the same key had two surfaces that could disagree
   about what was saved. The information architecture is a desktop application's:
   **one Settings destination with a section nav**, each section rendering only its
   own schema group, and a page is a durable place. Map the retired top-level
   hashes into their section (`#providers` → Setup/Providers) so bookmarks and
   `render_panel` events keep working — and add the section names to `panelViews()`
   so an agent naming one navigates instead of being told the surface is gone.
4. **An asset, a route, or a panel that nothing reaches.** Covered by the
   three-place contract above and the route-table rule below. The same shape appears at
   crate granularity: `crates/zeon-plugins` could discover manifests, validate them and gate
   capabilities, but `zeon-server` never called any of it and did not even list the crate as a
   dependency — so a plugin placed on disk was invisible and "installed but nothing happened"
   was the only possible outcome. Before calling a subsystem wired, check that the consuming
   crate declares the dependency and actually calls the entry point; a well-built library with
   no caller is shape 1 wearing a bigger hat.
5. **A nav target missing from the view map silently renders a DIFFERENT view.** The
   dispatcher is `return VIEWS[hash] ? hash : 'chat'`, so a hash absent from `VIEWS` does not
   404 or blank — it paints the conversation. With the nav link, the `<section
   data-ms-view="X">` and the `ensureX()` loader all present and correct, the tab looks
   implemented and is one map entry short. This is the worst failure shape in this file
   because it looks like the app working, and it gets reported as "the feature never showed
   up" rather than as a routing bug.
   - **Gate it by cross-checking four lists no type system connects:** nav links
     (`[data-ms-nav]`), view sections (`[data-ms-view]`), the `VIEWS` keys, and the
     `SETTINGS_SECTIONS` ids. Assert **both directions** — a nav link with no surface, and a
     section no nav can reach — so dead links and dead markup are both caught. A settings
     section legitimately routes to `settings`, so accept either membership.
   - **Do not remove the `'chat'` fallback to fix this.** It is correct for genuine garbage
     hashes; the gate is what makes a missing key visible. Removing it turns every typo into
     a blank page.
   - **Matching a hash back to a discovered name must compare against the reported list, not
     split on a separator.** Plugin and pane ids both contain hyphens (`ace-stock` +
     `stock-inventory`), so splitting on the first hyphen reads plugin `ace`, pane
     `stock-inventory`. Compare the whole composed string against what the server reported.
   - **A loader that returns silently when its host element is absent hides a routing bug.**
     `if (!host) return;` is how a missing target became "the tab loads chat"; report to the
     console instead, because a malformed page is worth saying out loud.

When you find one of these, wire it — do **not** delete it as surplus. An
unreferenced pane is usually a lane candidate that shipped and was never wired.

### Three mechanisms look identical from outside; one probe does not catch all

"It exists but never runs" is three different defects. Naming the mechanism is what
tells you which probe to run, and an audit built on the wrong one stays green on the
broken code:

| Mechanism | How it looks | Probe |
|---|---|---|
| registered but never **bound** | a null-object/sentinel registration (`Tool::unconfigured()`) that IS a call site, so every call refuses | assert the sentinel is not reachable from an open session, not that a caller exists |
| exported but never **called** | `root.ZeonX = {...}` published from an IIFE that nothing reads | `grep -c 'window\.ZeonX\.'` — zero means no consumer |
| defined but never **fired** | an enum + runner + timeout with no emitter | `grep -rn 'HookEvent::' --include=*.rs crates/ \| grep -v <the defining file>` |

- **A test caller satisfies a naive call-site grep and is the one that misleads most.**
  `ClarifyTool::scoped` was called only from tests while production registered the
  unbound variant; a struct field, a test that exercises it and a comment describing
  it are none of them a production call path.
- **Count exports before trusting a module.** This console publishes from many IIFEs, so
  an assigned global with zero readers paints a capability that does not exist. When a
  test is the only consumer, the test is asserting a capability the product lacks —
  decide and say which, rather than leaving it.

### A capability that can never fire must be refused, not quietly accepted

When the mechanism above proves a capability cannot run in this runtime, **delete the
implementation and make the manifest refuse it with a stated reason** — do not leave the
name advertised. Declaring `hooks` had a full runner and four events and zero emitters,
so plugin authors could promise a hook that would never execute; the honest fix removes
the module and returns
`declares \`hooks\`, but this runtime does not emit hook events: nothing in the turn loop
calls a hook runner, so a plugin that declared one would load and never run`.

- Keep the capability **name** in the vocabulary so a future implementation has
  something to re-enable, and refuse it at parse time rather than silently dropping it.
- The same shape applies to `tools` without an `mcp_server`: refuse with the runtime's
  actual constraint named. Never invent an ABI to keep a manifest valid.
- Prove the refusal with a unit test named for it (`the_hooks_capability_alone_is_refused`),
  not by grepping the message.

## The canonical tree is NOT the deployed tree — verify which source built the binary

- **Never answer a UI question by grepping `/home/vibegonex/DEV/zeon`.** On 2026-11-03 the live `/` was the integrated office-suite dashboard (`zeon-main.html` + `zeon-main-shell.js`), while `DEV/zeon` `main` (`4c40312`) contains **no `zeon-main*` asset at all** — `git log --all -- crates/zeon-server/assets/zeon-main.html` is empty, and its `zeon.html` is the 461KB Mission Control page. Grepping the canonical tree produced a confident wrong answer ("the / dashboard has no streaming control").
- **Identify the source by blob digest against commits, not by finding a similar file on disk.** Fetch the served route, extract its `script[src]` list, fetch each `/ui/<asset>`, and `sha256sum` it — then, in the candidate repo, compare against `git show <commit>:<asset path> | sha256sum` for each recent commit. The commit whose blobs match **every** served asset is the tree that built the binary (2026-11-04: served `zeon-sheets.js` / `zeon-slides.js` / `zeon-notes.js` / `zeon-main-shell.js` matched commit `1df86a6` exactly, so the deployed binary was `1df86a6`, NOT the integration repo's head `c99f44a` three commits later). `find`-ing a file with a matching digest can match a stale sibling whose other assets differ — commit-level blob comparison is the test that settles it.
- **An old binary can serve assets that its own newer commits added routes for — cross-check the route table.** Served `/ui/zeon-docs.js` returned **404** while the source at head had a `"/ui/zeon-docs.js" => UiAsset {...}` arm, and `grep -c -a 'zeon-docs.js' target/release/zeon` returned **0**. Assets are `include_str!` (embedded at compile time, no runtime asset dir), so a missing arm in the binary plus a 404 proves the head was never built. Commit dates then confirm it: base `1df86a6` 18:57 → binary mtime 20:01:44 → the three suite commits 21:07–21:40. **Always compare binary mtime to commit times and grep the binary for the route arm before claiming which revision is live.**
- **The running binary can embed assets from a tree no longer on the watched list.** Confirm with `grep -cF '<asset name>' target/release/zeon` (the `include_str!` asset names appear verbatim in the binary) plus `stat -c %y target/release/zeon` vs the last commit date. A binary newer than every commit means uncommitted candidate work is live.
- **A served route's byte size is a tell**: served `/` was 22,198 bytes against a 461,662-byte `zeon.html` — two different products. Do not reconcile them; identify them.
- **Asset hashing beats marker grepping** for existence questions (`ms-voice-tts-stream` present in the served root). Then prove *rendering and state* in a real browser — a served marker is source presence, not a control on screen.

## Cross-`<script>`-block scope bugs are this console's recurring defect class

The console pages are one HTML file made of many separate `<script>` blocks, most wrapped in
an IIFE. A function defined inside one block is **not** visible in another. Three live bugs of
exactly this shape shipped: a reply path calling `hudCloseDraft()` from a block ~7,000 lines
before its definition (threw on every landed reply, and because the throw sat before `say()`
the answer bubble was never created and nothing spoke), and a nav rail toggle calling
`one('.ms-shell')` where `one` lived in a different IIFE (dead on every click).

- **The tell:** an identifier used inside a block whose enclosing IIFE never defines it and no
  global publishes it. Audit by enumerating block boundaries (`grep -n '^<script\|^</script>'`),
  then for each block the IIFE open/close, then trim each block to an extract and `node --check`
  it — a bare `ReferenceError` at runtime is invisible to a whole-file syntax check.
- **The fix shape:** publish from inside the defining IIFE (`window.hudCloseDraft = hudCloseDraft`)
  and call it behind a `typeof` guard, so the caller still works if the bridge is absent. Never
  copy the function into the second block; one owner of the state or the two copies drift.
- **A bare call to a function in another block is the defect itself**, so the durable gate is a
  grep for the bare form (`^\s*hudCloseDraft\(\);\s*$`) plus an assertion that the global is
  reachable — not a behavioural test that happens not to exercise the path.
- **A comment claiming a path "needs a live transport" is usually a gap, not a constraint.**
  The suite that should have caught the reply-path bug carried exactly that note and asserted the
  draft's *shape* instead, so it passed while every reply was being swallowed. Drive the bridge's
  own exposed entry point (`window.ZeonOrb.send`) rather than accepting the stated limitation.

## A detached turn must be observable without waiting on it

Chat turns run detached from the request that started them so closing a tab does not kill the
work. Two things must then be true, and one defect broke both at once.

**Never hold a reader-shared lock across the provider await.** `run_on_slot` took the session's
`messages` mutex and held it across `runner.run_turn(...)`, whose future contains every provider
round-trip. `/api/session/transcript` — the request a browser makes on refresh — awaited the
same mutex, so a refresh blocked for the whole remaining turn, and a slow provider made the
session look unrecoverable rather than slow. Structure it snapshot, run unlocked, commit:

```rust
let mut transcript = { let held = slot.messages.lock().await; held.clone() };
bound_transcript(&mut transcript);
let outcome = runner.run_turn(&mut transcript, message).await;      // no lock held
{ let mut held = slot.messages.lock().await; *held = transcript; }  // commit
outcome
```

A turn is the only writer to a session's transcript, so the read-modify-write cannot race
another turn, and a reader sees the transcript before or after it, never half-applied. Note the
crate already carried this rule on a sibling field — `meta` is documented "never held across an
await: metadata reads must not queue behind a provider call" — while the field beside it did
exactly that. A comment on one field does not constrain its neighbour; audit every lock in the
struct against that sentence.

**A refreshed page cannot join what the server never announces.** The console attaches an
`EventSource` per session, but nothing told a freshly-loaded page that a turn was already in
flight, so `openSession` painted a snapshot and left the composer idle: the operator reasonably
concluded the turn had stopped. Publish the fact and act on it:

- a per-session `AtomicBool`, set on turn start and cleared by a **drop guard**, not a statement
after the await — a panicking turn would otherwise leave the session reporting "working"
forever, the mirror image of the bug being fixed;
- the flag rides on the transcript response (`turn_running`), so the read the browser already
makes carries it at no extra cost;
- the console then sets `busy`, keeps the composer locked, attaches the stream, and says it
joined rather than showing a photograph of the conversation.

Use an atomic for the flag for the same reason as the lock rule: it must never queue behind the
turn it describes.

Measure the fix mid-turn, not after it. Three consecutive transcript reads against a session
with a turn in flight returned `4.6 / 4.4 / 6.4 ms, all 200, all turn_running:true`, where before
they returned only once the turn ended. A post-turn timing proves nothing about the deadlock.

**A refusal the client does not recognise reads as being ignored.** A second
`POST /v1/chat/turn` while one is running is refused `409 {"code":"turn_in_progress", ...}`.
That server behaviour is deliberate and correct — a visible refusal beats an invisible queue
that turns "the agent ignored me" into a bug report. Two things then break it downstream:

- **There is no steering primitive at all.** No route, no per-session inbox, no
  between-iteration input check in the turn loop — so a mid-work message can only ever be
  *refused*, never influence the running turn. When asked why a mid-work message does not
  steer, grep the turn loop for a between-iteration input check first: the **absence** is the
  finding, and the fix is a per-session inbox drained at step boundaries, not a retry path.
- **A client that treats any non-accepted turn as "streaming unavailable" converts the 409
  into silence.** Falling through to the blocking path when a turn is already running fails
  too, so the optimistic user bubble stays on screen with nothing explaining it — which is
  precisely the "agent ignored me" outcome the 409 was designed to prevent.

**Trace the client's failure branch before calling the server's refusal reasonable.** The
question is never "does the server refuse clearly" but "does the UI surface that refusal".
And an honesty fix is a legitimate stopping point on its own: making the surface say "a turn is
running; stop it or wait" is small, safe, and strictly better than silence, and it can ship
before the steer primitive exists.

## The session stream has THREE auth layers, and a bearer fails at the second

"The chat does not stream" is not one bug. A token-authenticated console failed at a
*different layer* from the one the code review kept fixing, because three independent checks
stand in front of the same route and each returns a different status.

```
GET /api/sessions/stream?session_id=…
  Authorization: Bearer <owner>   → 401 (device-only guard) then 403 (no grant)
  Cookie: venix_session=…         → 200, stream held open
  no credential at all            → 401
```

- **Layer 1 — the guard admitted only paired devices.** The route arm calls
  `transport_remote::authenticate`, which resolves through the `DeviceRegistry`. An owner
  secret is not a device, so it 401s no matter how correct it is.
- **Layer 2 — the handler demands a per-session grant.** Even once authenticated, the handler
  runs `devices.authorize_session(...)` and answers
  `403 {"code":"device_session_grant_required"}`. That check is *correct for a device* and
  wrong for the owner — a console never holds a grant for its own session.
- **Layer 3 — `EventSource` cannot send `Authorization` at all.** So even a fixed server does
  not help a client that authenticates by header: the browser API has no header parameter.

**Fix the identity, not the header.** The route must distinguish **owner** from **device** —
both arrive as `Authorization: Bearer` and they are not the same principal. An owner credential
(matched against `AuthMode::Required`) skips the grant check; a paired device still needs it,
because that is what stops a device following a session it was never given. Test **both
directions**: owner bearer streams, device bearer without a grant still 403s.

On the client, move to `fetch` + `ReadableStream` when a bearer is present and keep
`EventSource` as the cookie-auth fallback — `fetch` can send headers, `EventSource` cannot.

**Proving a stream is the trap in this class.** A held-open stream produces no HTTP status
line, so the naive check reports a false failure:

```sh
timeout 5 curl -s --cacert cert.pem -H "Authorization: Bearer $T" \
  "https://<host>:18443/api/sessions/stream?session_id=$SID" -o /dev/null -w '%{http_code}\n'
# 200 + held  -> streaming works (curl exit 124)
# 401 / 403   -> the layer above failed
```

`curl exit 124` **is success** (connected and held open); a bare `--max-time` can exit 28 instead
because the SSE keepalive is longer than the probe window and the body is still empty — read the
exit code and the response headers (`content-type: text/event-stream`) rather than a status line
alone. Then prove it in the product: send a turn and watch `text_delta` frames paint into
the DOM **before** the turn ends, since a post-turn transcript read proves content, never delivery.

**A second owner credential exists so one can be revoked without rotating the other.**
`ZEON_AUTH_EXTRA_TOKENS` is a colon-separated list accepted beside the primary
`ZEON_AUTH_TOKEN_ENV`. With one shared secret, withdrawing an agent's access meant rotating it
and signing the owner out too. Constant-time on every entry, and the loop must not short-circuit
on a match; skip empty entries so a trailing separator never admits an empty bearer.

### The trap runs in BOTH directions: some routes refuse the cookie and want the bearer

Do not conclude a route is broken — or a feature has no data — from one credential shape.
Measured: `curl -H "Cookie: venix_session=…" /api/graph` returned
`401 {"error":"unauthorized"}`, which reads exactly like a dead endpoint or an empty workspace;
the same route with `-H "Authorization: Bearer $T"` returned 200 with 2000 nodes / 1999 edges.
The cookie authenticates the *page* (it is what makes `GET /` return 200 instead of a redirect to
`/login`); the bearer authenticates the *API* on guarded routes.

So when probing, try both before drawing a conclusion, and say which one answered:

```bash
C="Cookie: venix_session=$(cat /tmp/cookie.txt)"; T=$(cat /tmp/tev-token.txt)
for h in "Authorization: Bearer $T" "Cookie: ${C#Cookie: }"; do
  printf '%-28s ' "${h%%:*}"
  curl -sk -H "$h" https://<host>:18443/api/<route> -o /dev/null -w '%{http_code}\n'
done
```

Corollary for probes INSIDE the page: `window.ZeonApi.authHeaders({})` is what the console's own
fetches send, so a browser-side probe must use it too
(`fetch(url, {headers: ZeonApi.authHeaders({})})`). A bare `fetch(url)` in the page is the
cookie path — and reporting its 401 as "the data is missing" is the same wrong conclusion one
layer in.

**Never report a visualization as empty from one probe.** The graph pane's own note said
`2000 nodes · 1999 edges`, the API returned them with a bearer, and a cookie-only probe said
`401` — three readings, one product. Confirm the count from the surface itself (the note text,
the rendered node count) before concluding a data-backed view has nothing in it.

## The agent's own system prompt is an embedded asset, and "the file exists" is not coverage

The agent's identity and operating rules are `crates/zeon-server/assets/SOUL.md` and
`SOUL-VOICE.md`, embedded with `include_str!` (`ui::SOUL`, `SYSTEM_PROMPT`) exactly like the
console sheets. So the same deploy rule applies: a prompt edit needs a rebuild and the served
proof, and a `SOUL.md` that exists proves nothing about what it says.

When the owner says a prompt update "was supposed to happen but never did", grep the file for the
required content before defending or re-planning it:

```bash
grep -icE '<the exact guidance asked for>' crates/zeon-server/assets/SOUL.md   # 0 = it never landed
```

A zero there is the whole finding. A prompt file with 200 lines of good operating rules and
none of the requested section passed every earlier review because nobody grepped for the
specific content; "the prompt is comprehensive" is an impression, not a check.

Prove the edit reaches the model in two steps, because either alone is insufficient:

- **Structurally** — read the live system message back from a session transcript and assert each
  new marker is present, plus its length:
  ```bash
  curl -sk -H "Authorization: Bearer $T" "https://<host>:18443/api/session/transcript?id=$SID" \
    | python3 -c 'import sys,json;c=[m["content"] for m in json.load(sys.stdin)["messages"] if m["role"]=="system"][0];print(len(c));print("PRESENT" if "<marker>" in c else "MISSING")'
  ```
- **Behaviourally** — ask a fresh session a question the new rules govern and read the reply for
  the named tells. A prompt that is embedded but not obeyed is a different defect from one that
  never shipped, and only the reply distinguishes them.

### Reconciling a prompt candidate that arrived from outside the tree

A forwarded system-prompt draft looks authoritative and is not until each layer is checked against the live runtime:

- **Every tool name against `crates/zeon-tools/src/catalog.rs`**, one grep per name. Real-sounding tools are only real if the registry has them.
- **Assembly claims against `service.rs` (`system_prompt_with_skills`).** SOUL is the cache anchor, the memory guide is appended, and the skills index is built dynamically from the library on disk and appended LAST so a library change invalidates only the tail. A draft that bakes a skills snapshot or `<memory>{{MEMORY_ENTRIES}}</memory>` into the base file inverts both invariants: no substitution mechanism exists (grep the tree; zero hits is the whole finding), and memory is lookup-driven by design — the store is reachable only through the `memory` tool's verbs.
- **Listed skills against the library on disk and `.archive/`.** A static snapshot is stale on arrival: one that lists removed skills while omitting whole live categories came from a different machine. The dynamic index already serves this role, so reconciling the snapshot is not the task.
- **The filename.** The asset is `assets/SOUL.md` (`ui::SOUL`, `include_str!`); a draft headed `SYSTEM.md` is a rename needing a code change for zero benefit.

Merge only what the live file lacks: grep it for each proposed section, and drop items the appended `MEMORY.md` guide already covers — duplication bloats every turn. Write additions in the file's own prose form under its own style rules, and grep the WHOLE file for the patterns it bans: a charter that violates its own style rules teaches the model they do not bind. Commit only the charter file even when other lanes' work sits uncommitted in the tree (see the worktree rule in the deploy section). Editing the charter file is consent-gated at the tool layer: the write is refused until the owner explicitly allows it, and an approval prompt that times out is a no, not a denial — retry only after explicit consent arrives.

Style guidance written into SOUL is itself subject to it: write the section without the patterns
it bans (no em dashes, no rule-of-three padding), or the prompt contradicts itself in the file
the model reads.

## TTS streaming

`references/voice-tts-path.md`: measured TTFA table, sentence pipelining, the bearer-only auth trap.

## Deploy, then close the loop: deployed hash == main == working tree

A deploy is not finished when the service restarts. Three things drift apart and
the owner will catch it: the running binary, the committed tree, and the remote.

- **Deploy from a committed commit, not from a dirty tree.** Commit first, then
  build, so the deployed artifact has a real pin. A binary built from uncommitted
  work cannot be described by a hash anyone can check out.
- **When the tree carries unrelated uncommitted lane work, build from a detached worktree of your commit.** Commit your change, `git worktree add --detach <scratch>/zeon-<topic> HEAD`, and build there: a worktree build can never ship a sibling's uncommitted edits, and a fresh worktree has no previous binary, so a missing artifact is an honest failure instead of an old binary masquerading as a fresh one. Cost: a full rebuild (fresh `target/`).
- **The owner expects `main` to carry what was deployed.** After a deploy, push
  `HEAD:main` and `HEAD:next-update` and read the refs back. If fixes landed after
the last deploy, the deployed binary and `main` disagree — rebuild and redeploy
  rather than leaving the CSS fixes only in git (`max github needs updates too after
  deploy`). Close every report with the three values side by side: commit, deployed
  `sha256(/proc/<MainPID>/exe)`, and remote `main`.
- **Proof of the running binary is `/proc/<MainPID>/exe`, nothing else.**
  `sha256sum` it and compare to the built artifact. `systemctl is-active` and a
  `NRestarts=0` tell you something is running, not that it is what you built.
- **A matching binary hash never proves a change is ABSENT, and commit times never
  prove it either.** Assets go in through `include_str!`, so what matters is whether
  the file was on disk *when the build ran* — a commit can land after the build and
  still be in the served binary. Reporting "not deployed" from a hash match, or from
  "the process started before the commit", is wrong twice over. For any asset change
  the only decisive test is served-vs-disk content:
  `curl -sk -H "Authorization: Bearer $T" https://<host>:18443/ui/<asset> | sha256sum`
  against `sha256sum crates/zeon-server/assets/<asset>`. Equal hashes mean the live
  binary carries that exact file. Prove a *fix* is live by grepping the served asset
  for the fixed construct and for the absence of the old one, not by reasoning about
  build order.
- **Keep the previous binary as a named rollback before installing.**
  `cp -a ~/.zeon/bin/zeon ~/.zeon/bin/zeon.rollback-<old-sha16>`, then record the
  one-line recovery in the deploy report so the owner can revert without asking.
- **Treat `~/.zeon/deploy-zeon.sh`'s output as nothing until proven.** Its install target and checks drift: it copies to `/usr/local/bin/zeon` while the unit's `ExecStart` runs `~/.zeon/bin/zeon`, its bearer variable is malformed (an invalid shell name expands to literal text), and its curl checks assert no status, so the script can print `ALL_DONE` over 401s. Do the stop/backup/copy/start by hand against the path `systemctl cat zeon-console` names, keep the named rollback, and prove `/proc/<MainPID>/exe` by hash — never by the script's final banner. (If the script is ever fixed, re-verify this bullet.)
- **Verify the fix, not just the route.** After deploying a CSS or JS change, fetch
  the served asset and assert the specific change is present
  (`/ui/zeon-main.css` containing `[hidden] { display: none !important }`), then
  measure the live page. A 200 on `/` proves the service is up, not that it shipped.

## Build → deploy → verify loop

1. Inspect the route dispatch and its current embedded assets first; edit the requested surface only. Preserve the separately served HUD and its self-contained asset contract when changing the dashboard.
2. Syntax-check every inline script: extract `<script>(.*?)</script>` blocks with python and run `node --check` on each (16 scripts, expect 0 fails).
3. Run the jsdom smoke suites FROM `crates/zeon-server/assets/tests/`: `node zeon-smoke-galaxy.js` and `node zeon-smoke-panes.js` — they read `../zeon.html`, so cwd matters. Count `^PASS` lines (galaxy 14, panes 33 — the panes count grows as assertions are added; a drop below the previous run's count is a failure). **A fresh git worktree has no `node_modules`, so every suite dies with `Cannot find module '…/node_modules/jsdom'` — point `ZEON_JSDOM_ROOT` at a tree that has it installed rather than installing per worktree:** `export ZEON_JSDOM_ROOT=/path/to/tree/with/node_modules/crates/zeon-server/assets/tests`. Read that error as a harness-path problem, never as a suite regression.
4. `export PATH="$HOME/.cargo/bin:$PATH"`; `CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 cargo build --release` (whole workspace) — **the `zeon` bin belongs to `zeon-cli`, not `zeon-server`**: `cargo build --release -p zeon-server` compiles only the embedded-asset lib and leaves the deployed binary STALE. Before deploying, confirm the binary actually embeds the new HTML: `strings target/release/zeon | grep -c <marker>` (0 = rebuild with `-p zeon-cli`). Then `bash ~/.zeon/deploy-zeon.sh`.
5. Verify the LIVE served root, not the source: curl the root with the bearer token, grep the served HTML for the new ids/classes. Use `grep -F` when the marker contains quotes/parens/dots — a regex `grep -c` can return 0 on a marker that IS present (e.g. `closest('.hud.open')`). For dynamically-created DOM ids (`graph-sel`, `cmdk`) grep the JS assignment (`selBox.id = 'graph-sel'`) instead — the id never appears literally. The served-root byte size is a stale-binary tell too: the app-frame root is ~415–447KB; a root stuck at the old size after an edit usually means the old binary is still serving. Strongest check: `sha256sum` the served root vs the source asset — they must match exactly (the binary embeds the asset via `include_str!`).
9. Visual/behavioral spot-check of the DEPLOYED surface: headless Chrome over CDP, authenticated with the bearer header (see `references/authd-headless-chrome-cdp.md`). The token query param and the bot-token login form do NOT authenticate the HTML root — only the `Authorization: Bearer` header does; screenshots + DOM probes + console-error capture are the proof, not process status.
6. Check `systemctl status zeon-console` right after deploy — the live unit is the SYSTEM-level one (`/proc/<pid>/cgroup` reads `/system.slice/zeon-console.service`); a same-named user unit also exists and is a stale decoy whose `systemctl --user show` reports `MainPID=0` while the service runs fine. A saved setting can trip a startup gate and crash-loop the unit while the root still answers from an old process.
7. `cargo test --release -p zeon-server --lib` after backend changes (742+ tests; readiness assertions assert `{state, detail, credential:{present,...}}` shapes).
7b. After provider/route changes verify `/api/overview` `route` agrees with `/api/settings` `effective` (provider/model/base_url/api_key_env) — a disagreement means the live route is stale — then prove the route with one real `POST /v1/chat/completions` (model from the live route, `max_tokens` ~16; expect 200. A 502 whose body names a key env means the live route still points at a gateway without that key).
8. Push to GitHub (`github` remote → `Vonix-Network/zeon`); the remote accepts pushes from this host. Confirm the fast-forward first (`git merge-base --is-ancestor github/main HEAD`), scan the diff for credential-shaped strings before pushing (a `Bearer <token>` hit inside a `SecretShaped` test fixture is a fake the detector is supposed to refuse, not a leak — read the surrounding test before acting), then push `HEAD:main` and `HEAD:next-update` and read the remote back with `git ls-remote` to prove both refs moved. Also export the exact served root response as `/home/vibegonex/Zeon-UI.html` and commit it — the owner consumes the file and forwards it to other models.

## Reasoning is a separate wire field — probe the provider before doubting the parser

When the owner asks whether the thinking block is capturing thinking, test the provider
directly rather than reading our own code twice:

```sh
curl -sN -X POST "$BASE/chat/completions" -H "Authorization: Bearer $KEY" \
  -H 'content-type: application/json' \
  -d '{"model":"<m>","stream":true,"messages":[{"role":"user","content":"Reply with exactly: PING"}]}'
```

A reasoning model emits `delta.reasoning_content` (also seen: `delta.reasoning`,
`delta.thinking`) and `delta.content` as **separate fields**. Both being parsed is the
normal case, not a bug.

- **A scratchpad that resembles the answer is the model thinking ABOUT the answer.** Two
tables in one message is the model working the table out and then writing it. Before
reporting a duplication bug, read the transcript: if the assistant message contains the
content **once**, the second copy is reasoning, not a second render.
- **A truncated thought is real reasoning cut by a buffer, not evidence the channel is
broken.** Reproduce with a one-word answer and compare lengths before concluding anything.
- **A capped scratchpad must say it was capped.** Silently keeping the first N KiB makes a
long thought look complete, so an operator comparing block against answer cannot tell it
was cut. Append an explicit truncation marker.
- **Give the block its own size and state** (`thinking · N characters`, and `(collapsed)`
when finished) so it cannot be mistaken for a second copy of the reply.

**Delivery is a separate defect from parsing — measure the FRAMES, not the text.** A correct
parser can still deliver a scratchpad as one lump, and "thinking does not come through
optimally" is that symptom, not a parsing bug. Two independent causes, both confirmed on a
live session:

- **A byte floor on the flush makes short reasoning all-or-nothing.** The forwarder
  accumulated into a buffer and only emitted once it crossed `if buffer.len() < 64 { continue; }`.
  Measured: a turn that reasoned produced **one** `reasoning_delta` frame, 52 bytes, at
  `t+1.963s` — after the model had finished. The whole scratchpad arrived in a single jump
  because it never reached the threshold, and even long reasoning would arrive in 64-byte
  clumps rather than token by token. Flush on a **time budget** (~40 ms) or size, whichever
  comes first.
- **A full text-node replacement per frame defeats any animation built for the same feature.**
  `contentBody.textContent = last.reasoning` re-lays-out the entire block on every delta, so a
  caret and eased scroll added for smoothness are cancelled by the cost of repainting. Append
  to a trailing text node (`textContent +=`) instead, so layout cost tracks new text.

Prove it by opening the SSE stream **before** the turn and recording `(timestamp, kind, len)`
per frame: **one** reasoning frame for a turn that visibly reasoned means batching is eating
the stream; **zero** frames means nothing is emitted at all; many small frames with large
inter-frame gaps means the provider is slow rather than the forwarder. A post-turn read of the
stored scratchpad proves content, never delivery — the record is written by the same loop that
buffers the frames.

## Plugin surface: three failure modes that all look like "plugins don't work"

See `references/plugin-surface.md` for the manifest schema, the capability enum and grants
format, why plugin **tools** cannot ship in-process, and the verification commands.

The short form, because each mode reports something that reads like a missing feature:

1. **No root.** Discovery falls back to `$ZEON_HARNESS_ROOT/plugin` — and on this deployment
the harness root is the *skills* directory, so the fallback resolves to a path that does not
exist. `/api/plugins` then returns `roots: []` and the panel correctly says no root is
configured. Set `ZEON_PLUGIN_ROOTS`.
2. **No grant.** A plugin declaring a capability the deployment has not granted is refused
**with a reason** — correct fail-closed behaviour, but it means presence is not visibility.
`ZEON_PLUGIN_GRANTS=name=cap,cap` names them.
3. **Skills not reachable.** A plugin can declare `skills`, load cleanly, report `ready`, and
contribute **nothing**, because the agent's skill library reads `ZEON_HARNESS_ROOTS` and
never looks inside plugin directories. The plugin's `skills/` directory must be on that list
for the capability to mean what it says. **The test of the fix is the skill appearing in
`/api/skills/library` with its description intact** — `state: ready` alone proves nothing.

**A plugin cannot ship an in-process tool.** This runtime proxies plugin tools to an MCP
server and has no in-process tool ABI, so a manifest naming `tools` without `mcp_server` is
`invalid`. Deliver a bundled capability as a **skill** that calls a shipped script;
granting `tools` would promise something undeliverable.

**A systemd drop-in without a `[Service]` header is silently ignored.** `systemctl cat`
shows it in the file list and it appears under `DropInPaths`, yet `Environment=` never
reaches the process. Confirm what actually landed by reading the live process, not the unit:
`sudo tr '\0' '\n' < /proc/<MainPID>/environ | grep ZEON_`.

## Hard pitfalls

- **A build that exceeds the tool timeout leaves the PREVIOUS artifact and looks finished.** A release build of this workspace can run past a foreground timeout; the command returns without producing anything, and `target/release/zeon` still holds the last successful binary with an older mtime. Nothing about the return reads as failure, so the next step installs code that predates the commit you just verified. Before installing, compare the artifact to the commit rather than to the build's apparent success: `ls -la --time-style=+%Y-%m-%d_%H:%M target/release/zeon` against `git log -1 --format='%h %cd' --date=format:'%Y-%m-%d_%H:%M'`. An artifact older than HEAD means the gate passed on the tree and the binary predates it — rebuild in the background with completion notification, then re-hash before installing. This is the mirror of the wrong-package pitfall: there the artifact was never built, here it was built from older source, and both present as a green deploy.
- **A delegated agent changing a protected surface is a decision for the owner, not a bug to quietly revert.** When another agent owns the work, it will often edit files the brief called untouchable because the feature had nowhere else to live. Diff those paths explicitly and read the **deleted** lines before deciding: `git diff --numstat <base>..HEAD -- <path>` plus `git diff <base>..HEAD -- <path> | grep -E '^-' | grep -vE '^---'`. A `+518 −23` on `/hud` that kept the orb but replaced the settings nav is a legitimate product question — an env manager has to live somewhere — and reverting it silently would destroy working code. Report the diff, name the two options, and let the owner choose. The tell that this needs escalation rather than a fix: the surface still runs, the gates are green, and only a constraint the brief stated (not a test) is violated.
- **A delegated lane will deploy to the live binary path even when its brief says not to.** A perf lane told `Do NOT deploy` copied its own `target/release/zeon` over `~/.zeon/bin/zeon`, the service took the shutdown signal, drained, and stopped — the console was down with no owner action and no error the owner could attribute. "Do not deploy" in a brief is not a control; it is a request. Enforcement is structural: keep lanes in trees that cannot reach the live path, and treat any lane whose tree is adjacent to `~/.zeon/bin` as able to. Recovery is fast if a rollback exists: list `~/.zeon/bin/zeon.rollback-*`, restore the newest known-good, `systemctl start`, then prove `active` + `api=200` + the `/proc/<pid>/exe` hash. Keep a rollback copy before every install for exactly this.
- **Probe the scheme the unit configures, not the one you assumed.** `zeon-console` serves **HTTPS** on 18443, so a `curl http://…:18443` probe returns `000` for every route and reads exactly like a dead service. Before diagnosing a deploy as failed, confirm the listener exists (`ss -lntp | grep 18443`) and that the unit is `active` with `NRestarts=0` — a healthy listener plus all-`000` probes means the probe is wrong, not the service. Use `curl -sk https://…` and report that the `-k` was needed (see the TLS SAN pitfall: `-k` verifies nothing about the certificate).
- **A verify-then-act `&&` chain halts at the first `grep -c` that returns zero — including a marker that merely wraps across a line break.** grep is line-based, so a phrase split across two lines matches nothing and the chain stops before the action; the halt reads like a failed check when the text is present. Pick markers that live inside one line, and when a chain halts, read which gate failed instead of assuming the step ran.
- **A wrong-package build exits 0 through a pipe, so a build step can "pass" having produced nothing.** `cargo build -p zeon-server --bin zeon` reports `error: no bin target named 'zeon'` while the `| tail -4` / `grep` that follows is what `$?` actually reads — the pipeline is green and no artifact exists. Never take a build's status from a piped command (see the exit-status-after-a-pipe rule in `verification-before-claiming-done`); verify by **artifact** instead: `ls -l` + `sha256sum target/release/zeon`, then after install compare `sha256sum /proc/<MainPID>/exe` to that hash. The `/proc/<pid>/exe` comparison is the only proof the deployed binary is the one you built.
- **The LAN bind address lives in THREE files plus the certificate, and they drift separately.** `Environment=ZEON_BIND=` in the SYSTEM unit (`/etc/systemd/system/zeon-console.service`; a stale user-unit copy under `~/.config/systemd/user/` also exists and is a decoy), `bind:` in `~/.zeon/config.yaml`, and the health/probe URL inside `~/.zeon/deploy-zeon.sh`. Precedence is env > yaml > loopback default, so **editing only `config.yaml` changes nothing** while the unit still exports `ZEON_BIND` — all three must move together. When the host's IP changes (Wi-Fi↔Ethernet is enough), the unit keeps the old address and the server dies on startup with `Cannot assign requested address (os error 99)` under `Restart=on-failure`, producing a tight restart loop that looks like a crash. Read `NRestarts` to size the damage — a four-digit count means it has been looping for a long time and the last "deploy" never served. Fix: back up all three with hashes, write the address actually present in `ip -4 addr`, `daemon-reload`, `reset-failed`, start once, then verify `active` + `NRestarts=0` + a listener on the new address + one authenticated request. Never fall back silently to `0.0.0.0`, which widens LAN exposure beyond the owner's intent.
- **The TLS SAN is a fourth, separate fix that a bind change does not solve.** The certificate names whatever IP existed when it was issued. After an IP change the service *binds and serves*, but HTTPS fails certificate validation at the new address — so the bind fix alone does not restore a usable surface, and saying "deployed and verified" while `curl -k` did the verification overstates it. Check the SAN (`openssl x509 -noout -text`) and compare it to `ZEON_BIND`. **A cert bypass is how a real TLS fault stays invisible for months:** every screenshot harness needing `--ignore-certificate-errors` is the symptom, not the workaround.
  - **Find why the SAN is wrong before regenerating.** `install.sh` already derives `IP:${BIND%%:*}`; a *manual* recipe in the docs that hardcodes a literal address is the usual source, and whoever produced the live pair worked from it. Fix the recipe in the same change (`<bind-address>`, with the failure written beside it) or the drift reproduces.
  - **Generate, verify, then install.** `openssl req -x509 ... -addext "subjectAltName=IP:<bind>,DNS:localhost"`, then `openssl verify -CAfile cert.pem -verify_ip <ip> cert.pem` BEFORE swapping. Afterwards prove it with a *validating* client: `curl --cacert cert.pem` with no `-k`, expecting 200. Back up the old pair by timestamp.
  - **The pair must be owned by the SERVICE USER, not root.** A root-owned `0600` cert under a unit that runs `User=<user>` crash-loops with `cannot read ...: Permission denied (os error 13)`, which reads like a missing file. Check `systemctl show <unit> -p User` and match ownership to it.
- **A crash-looping unit hides a stale binary.** Because the service never comes up, the served root keeps answering from whatever process last held the port (or not at all), and a build/deploy can appear fine while nothing shipped. Always read `systemctl show zeon-console -p NRestarts -p MainPID -p ExecMainStatus` (system scope — see the decoy note in the deploy loop) before and after a deploy; `NRestarts=0` with a new `MainPID` and a listener on the expected address is the pass condition.
- **Headless Chrome dies on a long `TMPDIR` before it ever loads the page.** Chrome puts its process-singleton socket at `$TMPDIR/com.google.Chrome.<rand>/SingletonSocket`, capped at **104 bytes** by the unix-socket address limit. A candidate tree under a deep scratch path overflows it and Chrome aborts with `FATAL:… Socket path too long` or `chrome singleton path would be N bytes (limit 104)`. Give the browser a short `TMPDIR` (e.g. `/tmp/zeon-<pid>`) rather than shortening the repo path, and pre-compute the length in the harness so the failure is a clear message instead of an abort.
- **A test harness that drains a child's stdout before killing its process group hangs forever.** `xvfb`→`chrome` grandchildren keep the pipe open after the direct child exits, so `read_to_string` never sees EOF. Kill the process group first (or read with a bounded deadline) and close inherited descriptors; do not raise the timeout, which only lengthens the hang.
- **A deploy that "succeeded" may never have run: check the deploy exit code, not the build's.** `~/.zeon/deploy-zeon.sh` lost its execute bit once (mode `-rw-rw-r--`), so `~/.zeon/deploy-zeon.sh` printed `Permission denied` while the chained `&& echo DEPLOY_DONE`-style reporting still looked like a finished pipeline. The build was fresh, the served hash was stale, and nothing had shipped. Guard: invoke it as `bash ~/.zeon/deploy-zeon.sh` (immune to the bit), assert `DEPLOY_RC=0` explicitly, and confirm the served root's `sha256sum` equals `crates/zeon-server/assets/zeon.html` before claiming anything is live. A served-vs-asset hash mismatch IS the failure.
- **Never `pgrep -f` for your own build/deploy in a wait loop.** The loop's own command line contains the pattern, so `pgrep -cf 'cargo build --release'` counts the waiter itself (and the Hermes wrapper shell) and the loop never reports idle. Wait on the tracked process via `process_manage`/`notify_on_complete`, or match a pattern that cannot appear in your own text (e.g. `pgrep -x cargo`). **The same trap kills a KILL loop**: `pgrep -f '<model-or-binary-name>'` run from a command whose own text names that model matches the shell executing it, and the following `kill` terminates your own session (`exit -15`), which reads as a mysterious command failure. Resolve pids in one call, then kill by explicit numeric pid in a separate call.
- **`computer_use=true` in `~/.zeon/settings.conf` crash-loops startup** on hosts without Xvfb: the capability gate fails closed and the unit restarts forever. Fix: `sudo apt-get install -y xvfb xdotool xauth imagemagick` (makes the capability genuinely work, so an owner-enabling the toggle stays enabled) or `sed -i '/^computer_use=true$/d'` with a `.bak-<epoch>` copy. Never leave the UI toggle in a state the host cannot run.
- **Voice has two config systems.** The voice-runtime store (`/api/voice/providers` readiness, `/api/voice/providers/settings`) and the legacy `VoiceConfig::from_env` path used by `/api/voice/speak` (gated by the `voice_engine` setting, `VOICE_ENGINE_TOKENS`). Enabling TTS in the panel alone still leaves speak → `503 voice_not_configured`; also `POST /api/settings {key: voice_engine, value: elevenlabs}` — `Settings::set` applies it to the LIVE process env (`std::env::set_var`), so speak succeeds immediately without a restart. Verify speak with the RESPONSE BYTES: expect `200 audio/mpeg` ~40–52KB and `file` = MPEG layer III. A 503 JSON body means the engine path, not the key, is the problem.
- **The connect greeting speaks once, from one engine.** `beginSpeaking` must await the shared voice-status load before choosing browser TTS vs server TTS, and identical text inside ~8s must be deduped — the greeting arrived twice (once per engine) because the status was not loaded when the connect event fired.
- **A streaming flag is not streamed audio — trace the capability all the way to the client before answering.** `DirectionSettings.stream` (serde default `true`, so old saved configs keep the flag set) only swaps the provider endpoint to ElevenLabs `/v1/text-to-speech/{voice_id}/stream`; it buys earlier upstream TTFB, not incremental playback. Everything downstream is still fully buffered: `manager.rs synthesize()` collects the entire body into `SynthesisResult { audio: Bytes }`, `/api/voice/speak` returns `ResponseBody::buffered(...)` with no chunked/`text/event-stream` send, and the client does `r.blob()` → `new Audio(URL.createObjectURL(blob))`, so nothing is audible until synthesis ends. When asked whether a capability streams, walk the whole chain — backend field → request builder → transport → response body → client playback — and report which segments exist and which are missing. A URL/frame builder with no live caller is not a feature: `stream_input_url()` and `StreamInputFrames` (the incremental WebSocket protocol) exist with passing tests but have zero call sites and no WS client dependency. Also surface-scoped: the Streaming switch is TTS-only on the `/hud` voice pane (STT has no streaming concept, so its row is hidden), and the `/` dashboard DOES expose the same switch as `#ms-voice-tts-stream` on its `#voice` pane (verified in headless Chrome: `value='true'`, class `ms-field-switch is-on`) — never assert a control is absent on either surface without probing the rendered DOM.
- **The live provider route is a startup snapshot unless refreshed.** `AppInner` builds `runtime`/`provider`/`provider_route` once at startup; `~/.zeon/config.yaml`'s `providers:` block (`provider: g0i`) is the fallback when `ZEON_PROVIDER` is unsaved. `/api/settings` `effective` shows the SAVED route, `/api/overview` `route` shows the LIVE one — if they disagree, the console brain still calls the old gateway (e.g. g0i 502 `GOI_API_KEY unset` while Setup shows inception/mercury-3). Fixed by `refresh_live_route()` on every successful POST/DELETE `/api/settings`: re-open `settings.conf` (applies to process env), `ServerRuntimeConfig::try_from_env_with_yaml(config.provider_defaults())`, rebuild provider, swap the `RwLock`-held fields; on resolution failure keep the current route and log. Rule: any new consumer of the route must read through `live_runtime()`/`live_provider()`/`live_route()` — never a cached field — and `ConsoleState` owns `runtime`+`provider_route` because you cannot hold a lock across a body build. A saved route change now applies to the next turn WITHOUT restart; the key env named must be in `known_credential_names` or the credential is invisible.
- **Stale-state re-render**: a save handler that re-renders without updating the client state object (`settingsValues[key] = value`, `delete` on clear) looks unchanged until a full reload. Update the state in the same `.then` as the re-render (optimistically for switches, revert on `.catch`).
- **Scripted Rust refactors: count-assert and brace-check.** When mechanically converting `match arm => expr(...),` into `=> { ... }` blocks, the trailing comma moves to AFTER the block's closing brace, and identical-looking text recurs at different indentation levels (same pattern, two indents = two separate old_strings). Assert each replacement count, then build immediately: an `unclosed delimiter` error pointing at `impl App` usually means one arm lost its balance, not the impl.
- **Rewriting prose inside a Rust string literal needs re-escaping, and a `python3 - <<'PY'` patch will silently produce invalid Rust.** Tool descriptions live as `const DESCRIPTION: &str = "…"`; pasting replacement prose that contains `"` (JSON examples, an escaped quote the text wants to cite) terminates the literal early and the build fails with `expected one of \`.\`, \`;\`, \`?\`, \`where\`, or an operator` hundreds of columns into line 45 — which reads like a syntax error in code you never touched. Two rules: write the replacement with every inner quote already `\\"`, and prefer building the new text as a Python variable and re-escaping the whole literal body before writing (`walk the const span; double any `"` not already preceded by `\\``) rather than hand-quoting one fragment. Then `cargo check -p <crate>` before anything else, because the escaped text also has to stay valid when a later patch script edits it again.
- **A tool description is user-facing prose with a compile-time cost, so treat it as code.** Changing it is a rebuild, and the model will not see the new text until the binary is redeployed — a description fixed in source and never installed leaves the model behaving to the OLD wording while every check says the file is right. Prove the change reached the model by reading the served `/api/tools` entry, not the source file.
- **Sub-nav collision**: a second tab strip (Providers Presets/API keys/Endpoints) collides with the settings tabs unless wiring is scoped — filter listeners by `dataset.setTab` / `dataset.setPanel`.
- **`/api/voice/providers` has no `revision` field** despite the settings POST accepting `expected_revision`; top keys are `defaults / native_provider / readiness / stt / tts`. Don't assume a revision envelope.
- **Backend readiness must serialize what it computes**: emit `{state, detail, credential:{present, source, masked_hint, reason}}`; frontend reads `state.readiness[dir].credential`, never a nonexistent `cfg.credential.present`.
- **New whitelisted setting = no frontend edit**: `/api/settings` returns `schema[]` (`{key, group, label, hint, kind, options}`) and the console renders generically. Add backend keys in `settings.rs EDITABLE` (26 keys) with `SettingKind` (`Text/Select/Switch/EnvName`); new credential slots go in `known_credential_names` (static, allow-list gated — G0I and ElevenLabs are deterministic members).
- **Providers custom endpoints are metadata only**: `~/.zeon/endpoints.json` via `/api/providers/endpoints` (GET/POST/DELETE `?id=`), never secrets; credential stays in the env-name credential store. `kind` (`anthropic`/`chat_completions`/`responses`) is recorded for future wire protocols — runtime is OpenAI-compatible on every route today.
- **A route existing does not mean a surface exists — check the UI, not just the dispatch table.** The inverse of the route-table rule is just as costly: `/api/sessions`, `transcript`, `rename`, `pin`, `clear` and `tags` were all implemented server-side while the chat surface offered only "New chat" and a refresh icon, and the current-session indicator was a bare `<span>` with no handler. Before reporting a feature as present, grep the surface file for the ids *and* for event bindings on them (`addEventListener`, `data-*` handlers); a `grep -c` of the element id proves markup, not wiring. Likewise a list rendered only inside a hidden or secondary view is absent from the flow the owner actually uses.
- **Attribute model traffic to the session, not the worker.** When the owner reports spend on a provider you believe is idle, enumerate `/proc` for provider-bearing processes AND read `state.db` `sessions.billing_base_url` per session. The owner's own chat session is a live consumer: it bills on every status check, so traffic continues while all workers are stopped. Distinguish `billing_provider: custom` (a user-defined `config.yaml` entry) from the base URL, which is the real evidence of where calls go; `billing_provider` reads `custom` for every custom route.
- **Interrupting a worker does not empty its admission queue.** A CLI session can hold a started turn plus several queued admissions; killing the process or sending an interrupt ends the running turn while the queue keeps draining — and it keeps calling the *pinned* provider, so cost accrues on a route the owner thinks is abandoned. After any stop, re-read `session.resume` and cancel each remaining `queued` admission individually; verify `PENDING_AFTER []` and `RUNNING_AFTER False` before reporting the work stopped.
- **Detect a looping worker by hashing its gate logs, not by watching its call count.** An agent that re-runs a passing gate produces same-size log files; `md5sum` two consecutive runs and compare — byte-identical output means the loop is real and further waiting only burns tokens. Correlate with `git status` (unchanged dirty set) and a missing deliverable report. Then stop it and author the closeout yourself rather than letting it re-run a green gate a sixth time.
- **Write posture is a PERSISTED SETTING, and `/proc/<pid>/environ` cannot show it.** `write_allowed` is an owner-facing editable key (`settings.rs` `EDITABLE`, `:51/247/836`) stored in **`~/.zeon/settings.conf`** and applied to the process env at startup via `set_var` — which is exactly *why* `tr '\0' '\n' < /proc/<pid>/environ` does **not** list it. On 2026-11-04 `settings.conf:10` was `write_allowed=true`, so the console was intentionally writable while my env probe said otherwise. **Read the settings store before inferring a capability from the environment**, and note `/api/overview` `capabilities.tool_writes` IS `state.write_allowed` (`console.rs`), so `tool_writes=true` with no such env var is EXPECTED, not binary/source drift. Do not flip the setting to seed or migrate data; credential routes are allow-list gated, not write-gated.
- **`cargo test --workspace` — the command AGENTS.md:107 calls "the only gate that counts" — is not a reliable gate on a default shell.** Two independent reasons, both reproduced: (1) the 11 `office_engine_gate` tests are all `#[ignore]`d, so the workspace run reports them as **ignored** and can never fail on a `.docx` import regression; nothing in the repo passes `--include-ignored` (no `.github`/`.gitlab`/`.ci` at all — `git ls-files | grep -cE '^\.github/|Jenkinsfile'` = 0). (2) 30 `zeon-runtime` suite tests abort in a default environment with `no managed scratch root: set ZEON_TEST_SCRATCH` (`crates/zeon-runtime/src/suite.rs:965`), because `scratch_root()` falls back to **`CARGO_TARGET_DIR`** — the very variable that is unset by default — and then refuses `/tmp`, `/var/tmp`, `/dev/shm`, `/etc`, `/usr`. Measured on a default shell: **FAILED 262 passed; 30 failed**. `ZEON_TEST_SCRATCH` is documented in `docs/BUILDING.md:150,202` but **not in AGENTS.md**, so anyone following the documented gate hits 30 spurious failures. Fix: export `ZEON_TEST_SCRATCH="$PWD/.test-scratch"` (and `CARGO_TARGET_DIR`) before the workspace run, and gate the office suite explicitly with `--include-ignored`. This is the same class as the `set -u` finding: **environment-dependent tests that abort on a default shell**, so "green" depends on who ran it.
- **Never put a backticked command inside a double-quoted `echo`.** Writing `` echo "so what does `cargo test --workspace` see?" `` **executes** it — backticks are command substitution, not quoting. Doing exactly that ran a full workspace test suite inside a verifier's pinned tree (11 G `target/`, must be removed afterwards, and it dirtied a tree that was supposed to stay pristine). Use single quotes, or write the command without backticks, or escape them. Use a quoted heredoc delimiter (`<<'EOF'`) for prose and code samples: an unquoted heredoc also expands backticks, `$VAR` and `$(...)`, which can execute examples and silently corrupt evidence records.
- **A shell gate's correctness standard is DEFAULT-ENVIRONMENT REACHABILITY, not "unreachable from a normal checkout".** `set -u` plus an unguarded `$VAR` aborts the gate before its assertions, so it reports a failure that looks like a product bug. Judge each site by whether the variable is set in an ordinary shell: `CARGO_TARGET_DIR` is `[<UNSET>]` by default, so `scripts/qa/r14-console-persistence-check.sh:19` (`BIN="${R14_BIN:-$CARGO_TARGET_DIR/debug/zeon}"`, `set -u` at :16) dies `unbound variable`, exit 1, on the default path — the same failure mode as the suite gate. `$EUID` is a bash builtin and `$HOME`/`$PATH` are present in any login shell, so those are NOT defects; a static grep that flags them is over-reporting. **Classify by measurement, not by grep**: expand the token under `set -u` in a default env, then read the *exact source line* in context, because the guarded idiom `if [ -n "${X:-}" ] && kill "$X"` and the messaged precondition `: "${JAVA_HOME:?...}"` both look unguarded to a scanner and neither is a defect. Generalisable hazard: `set -u` followed by `export PATH="$HOME/.cargo/bin:$PATH"` dies *before* the assignment when `$HOME` is unset, reporting `HOME: unbound variable` — which reads like a PATH bug.
- **Patch scripts must end with the write, and assert it landed**: a python heredoc that computes a patch and stops at a `print()` without `open().write()` silently loses the patch (the CSP meta was computed, printed, never saved; the served-root marker grep caught it). End every patch script with the write plus an assert of a post-write marker, and keep the served-root grep as the backstop.
- **Wrapping a whole JS function in try/catch: rename, don't splice.** Rename `function NAME() {` to `function NAME_impl() {` (brace-count to the matching close) and emit a thin wrapper `function NAME() { try { return NAME_impl(); } catch (e) { if (root.console) root.console.warn(...); } }` before it. Hand-inserting `try {` into a body without the matched `catch` breaks syntax and tempts an aborted script — which is the pitfall above.
- **Firefox BiDi `network.addIntercept` negotiates parameter forms; failure is fail-closed.** Firefox 156 refuses `addIntercept` with explicit `urlPatterns` (flat refusal, `no message`); the accepted form is phases-only (`{"phases":["beforeRequestSent"]}`), which intercepts every request the browser reports — strictly stronger than the pattern list. Try patterns first, then intercept-all; if every variant is refused, refuse to start the browser — never swallow the error and browse without the claimed network boundary. After ANY `bidi.rs`/`cdp.rs` change, run the zeon-tools suites BOTH default AND `ZEON_BROWSER_BIN=/usr/bin/firefox` (131/131 each) — a change that passes only Chrome is a Firefox regression.
- **Check the backend route table before concluding a UI feature is missing.** `/api/tags/update` existed in the service dispatch; only the renderer lacked the edit control. Grep `service.rs` dispatch arms for the route before adding a feature or declaring a gap.
- **Provenance comes from the endpoint actually used, not a shared config field.** The legacy voice config carries ONE engine for both directions; with an ElevenLabs-TTS + Groq-STT pairing, reporting `config.engine` for a transcription names the TTS engine and lies about the STT upstream — derive provenance from the URL (host match), and surface `truncated` payload flags in the HUD instead of presenting a depth-bounded index as complete.

## Multi-lane candidate sorting (before declaring a fork or a gap)

- **Two lanes given one writable root will silently overwrite each other, and the survivor's report will look complete.** On 2026-11-03 the `pro-office-ui` lane and the `zeon-office-sheets-successor` lane were dispatched with the *same* writable root. The second lane replaced the first's `zeon-office.css`, `zeon-office-chrome.js`, `zeon-sheets.js`, `report/visuals/*.png` and even its closeout `report/PRO-OFFICE-UI.md` (preserved by the first lane as `report/PRO-OFFICE-UI.other-lane.md`), and registered a `zeon-docs.js` route before the file existed, breaking the build. The correct recovery, which the victim lane executed, is **move your work into a git worktree and namespace every new asset** (`su-` prefix, `window.ZeonSuiteChrome`) so the two designs cannot collide — then let the parent compare, never merge. Residue tells the story: the aggressor's "clean" tree still contains the other lane's namespaced files.
- **Never claim a candidate was never gated until you have searched its own directory for gate logs.** A sibling scratch tree held `gates-*.log`, `final-*.log`, `EXIT.json` and a closeout `PRO-OFFICE-UI.md` documenting a full green gate run (build, 6 Rust suites, 70-check Chromium gate hot *and* cold) that a parent-level `ls` of a *different* subtree had missed entirely. Grep for `*-log`, `RESULT.md`, `CLOSEOUT*`, `PRO-*.md` across the whole workstream before asserting a lineage is unverified — a wrong "never gated" claim is as costly as a wrong "it passed".
- **When your hand-rolled gate fails, check whether the repo ships its own runner first.** Two jsdom suites "failed" under an ad-hoc script only because the repo's suite requires `--base=<url>` and starts a real loopback server: `crates/zeon-server/assets/tests/run-suite.sh` builds, boots the server, runs every Rust suite *and* the browser suites, and asserts the served `/hud` digest equals the source. A `--base=… required` error is a harness-usage error, not a product failure — never report it as a regression.
- **Audit scratch trees for other writers' residue before trusting a `git status` clean.** A clean worktree only means *that* tree's index is clean; a peer process can still be running servers out of it (`ps -o ppid=` on stray `zeon serve` processes identified gate harnesses started hours earlier). Identify the parent before killing anything.

## Lane dispatch mechanics

- **The brief filename is `${LANE}-brief.md`, exactly.** `dispatch-lane.sh` computes `BRIEF="$W/${LANE}-brief.md"` and exits **3** (`BRIEF_MISSING`) when it is empty or absent. A lane dispatched as `union-fix` needs `union-fix-brief.md`; a descriptive name like `union-fix2-brief.md` is never found. Exit 3 happens **before** hermes launches, so no worker touched the tree — rename and re-dispatch.
- **Never kill by a pattern that appears in your own command line.** `kill -TERM $(pgrep -f '<x>')` where `<x>` also occurs in that same command terminates the shell running it (surfaces as `exit -15`, which reads like a mystery command failure). Resolve pids in one call, then kill **explicit numeric pids** in a separate call, and re-verify the service (`MainPID`/`NRestarts`/`/hud` 200) afterwards.
- **Orphaned headless Chrome accumulates after a lane dies.** Identify by `--user-data-dir` (a `zeon-office-<rand>` scratch dir), read `tr '\0' '\n' < /proc/<pid>/cmdline` and `ss -tnp` for live sockets, confirm the parent is gone, then kill explicit pids. Dead chrome profile dirs (`Default/`, `BrowserMetrics`, `SingletonLock`) with no live owner are safe to `rm -rf`; renamed candidate trees containing `.git` are not.
- **Monitor the REAL child, not the wrapper shell.** A backgrounded agent launched as `bash -c '… | tail' &` gives you a wrapper pid that burns 0% CPU, holds no sockets and looks stalled forever; the actual worker is its child. Before diagnosing a stall, resolve the child (`pgrep -P <wrapper>`) and judge from three signals that cannot lie: live sockets (`ss -tnp | grep pid=<child>`), scheduler state (`/proc/<child>/wchan` — `futex_do_wait` under an established connection means waiting on the provider, not dead), and CPU over time. Reporting "stalled" from the wrapper's 0.0% CPU is a false alarm that has cost a real investigation twice; the same mistake on a kill loop self-terminates the session, so resolve pids in one call and act on explicit numeric pids in another.
- **A release build that runs far past its usual time is usually STARVATION, not a compile problem.** Before re-running cargo, reading compiler output, or doubting the tree, check the machine: `cat /proc/loadavg` and `ps -eo pid,pcpu,etime,cmd --sort=-pcpu | head`. A fleet of orphaned headless-Chrome GPU processes from an earlier UI review — a dozen or more, several running for a day at ~200% CPU each — pinned a 4-core box at load 17 and stretched one release build past an hour; killing them dropped load to 0.35 and the build finished immediately. The tell is a `rustc` child at normal CPU with a huge `loadavg`, and an artifact whose mtime never advances. Confirm before killing that the processes are yours (`readlink /proc/<pid>/cwd` pointing at a candidate or scratch tree), never a GUI browser session.

## When scope grows mid-flight, the running brief is stale

- **A worker dispatched under a four-item brief cannot deliver a twelve-item scope that accumulated after dispatch.** Owner corrections arrive one message at a time and each adds a requirement; the lane keeps working against the contract it was given. Do not let a long-running lane's output stand in for "the update" — commit its work as a checkpoint, diff it against the current scope index, and hand the remainder to successor lanes. Say plainly which items the running lane can and cannot deliver.
- **Keep one ordered scope index, not a pile of correction notes.** Every owner message during a live build produced another requirements file; later corrections supersede earlier ones (`HUD` as the interactive surface overrides "dashboard-only"), and a lane reading them out of order re-implements the wrong thing. Maintain a single index that lists every record **in order, with supersessions stated**, and make successors read it first.
- **Verify the substrate before designing a mechanism.** Before specifying a new event bus, action protocol, or panel registry, grep for what already exists: an in-repo precedent tool, an existing authenticated stream, or a live pane handler usually means the task is a contract *extension*, not greenfield. See `references/hud-interaction-tooling.md` — the HUD already has 25 real panes, a session-bound SSE channel, and a `presentation_action` tool that is the working template for scoped UI actions.

## Review-lane dispatch (Attesa / external reviewers)

- **`--provider atessa_openai` is logged internally as `provider: custom`.** The usage JSON and `state.db.sessions` both read `custom` with `billing_base_url: https://atessa.top/v1`. A reviewer that treats that internal label as a route mismatch **refuses the entire audit and returns zero findings** (12.9k tokens burned on a no-op). Put in the brief: `custom` is expected, the parent owns route provenance, and the reviewer must not inspect config/keys/`state.db` itself. With that line added the same route completed a real review.
- **A broad "review every file" brief produces a partial summary, not coverage.** Repeated shape: `6 of 669 reviewed`, then `7 partial / 47 unread`, then `7 partial / 47 unread` again — each run stopping early with no environmental blocker. **Shard to exactly ~8 explicitly named file paths** and require a per-file coverage manifest in a fresh `batch-NN/` output dir. That shape completed fully every time. Compute the next shard programmatically from the union of prior `COVERAGE.json` **`selected_paths` AND every `files[].path`** minus `git ls-files`, so batches never overlap or drift. Reviewers drift the manifest shape between runs — one batch emitted `selected_paths: []` and recorded its eight paths only under `files`, so a `selected_paths`-only union re-selects already-reviewed files and burns a whole lane re-reviewing duplicates. Parse defensively and cross-check the union against the batch's own `REPORT.md`.
- **`rc=0` is process exit, not coverage.** A reviewer that refuses the route, stops early, or reviews six of six-hundred files still exits 0. Read its coverage manifest and findings artifact before saying anything to the owner, and describe the dispatched scope as *requested*, never as reviewed. Announcing "all 16 crates and the HUD" while the manifest says 24 of 439 files is a false completion claim the owner will catch.
- **Textual/static probes are not reproductions.** Reviewers reported grep-style "evidence" as findings, and one explicitly labeled a filesystem-pattern demo as *not* an actual tool invocation. Force the three-way label in writing: `source-confirmed` vs `reproduced through the real tool` vs `hypothesis`. A symlink-swap demo of `canonicalize → check → read` proves the *pattern*, never `stage_jar` itself.
- **Performance asks need units that fit the path.** Nanoseconds only make sense for an isolated in-process operation; HTTP/model/tool paths need measured µs/ms/s with p50/p95/p99 under a **named workload**. Forbid minimum-RAM or ns figures without measurement. Ask for the benchmark *method* when the reviewer has no measurement.

## API surface

See `references/zeon-api-surface.md` for routes, payload shapes, credential slots, presets, and the voice providers envelope.
See `references/hud-panes-and-tests.md` for the pane inventory, marker verification recipe, and smoke-harness details.
See `references/suite-dashboard-continuity.md` for the two-surface product rules (`/` vs `/hud`), the OOXML format-engine decision and crate table for the Office suite, and the CLI/worker recovery pitfalls for multi-lane suite work.
See `references/genoffice-engine-vendoring.md` for the proven recipe that turns the Apache-2.0 GenOffice source into a headless Node sidecar producing real `.docx`/`.xlsx`/`.pptx` — build steps, the `package.json` name anchor that fixes the `jsdom not found` trap, op syntax, Rust invocation hardening, and what stays unavailable without Electron.
See `references/authd-headless-chrome-cdp.md` for the authenticated headless-Chrome spot-check procedure (bearer header, target attach, screenshots, console-error capture).
See `references/atessa-codebase-review.md` for dispatching owner-requested reviews (Terra UI / SOL full-codebase) to the Attesa endpoint at low reasoning.
See `references/hud-interaction-tooling.md` for the verified interactive substrate: the 25 real HUD panes and their handlers, the session-bound SSE channel to extend rather than replace, the `presentation_action` contract that scoped UI tools must copy, and where `exec` and memory lookup actually stand.

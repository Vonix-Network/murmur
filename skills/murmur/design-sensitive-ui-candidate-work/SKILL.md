---
name: design-sensitive-ui-candidate-work
description: Use for owner-corrected UI design candidates.
license: MIT
author: Oro / Vonix
version: 0.1.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/design-sensitive-ui-candidate-work sha256:71d52f447e1a2303; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Design-sensitive UI candidate work

This skill governs UI work where the owner is correcting product feel, interaction model, spatial behavior, animation, or visual hierarchy—not merely requesting a color or copy change. It produces bounded candidates only. It does not authorize acceptance, deployment, publication, messaging, DNS, credential changes, or production effects.

## When to Use

Use when the owner says a UI still feels like a website, asks for a launcher/console setup, supplies a product or game UI reference, rejects a previous visual pass, or asks for richer interaction/animation. Treat that feedback as a first-class product requirement rather than a subjective afterthought.

Also use when the owner rejects a surface's **design language** outright — naming a reference template, saying an admin panel looks wrong, or reporting that an internal tool still looks like part of the public product. That is a direction correction, not polish: re-derive the surface from the reference before editing.

Do not use this skill to authorize deployment, publication, messaging, DNS, credential changes, or production effects. It produces bounded candidates only.

## Route policy

- If the owner names Opus 5 or Grok 4.6 for design work, invoke that exact model through its real approved CLI route after a fresh substantive route probe. Model identity comes from the launcher, not prompt role-play.
- Generic visual-design skills are supporting vocabulary only. They are not the design authority for an owner-corrected candidate unless the named design-capable route researched or built the candidate.
- Preserve the data-class ceiling, workspace boundary, candidate-only role, and verifier independence. Provider failure never lowers risk or silently substitutes a weaker design route.

## Named builder on a dirty backend candidate

When the owner names a model/CLI to implement a UI pass on a backend candidate that already contains uncommitted work, snapshot the **current candidate**, not a clean upstream commit: the UI must compile against the backend state it will later join, while the backend writer must remain untouched. Record a manifest/hash for the snapshot, give the builder an allowlist containing only the UI template/style/script paths, and reconcile the result back into the backend worktree only after parent-owned gates. A clean baseline produces a visually plausible but integration-invalid candidate; a shared dirty checkout lets a UI worker silently widen scope.

Before dispatching the named builder, run both a live model/launcher marker probe and a disposable native-edit probe. A catalog entry or successful text response proves routing only; the edit probe proves that the selected sandbox can actually change a file. Put the design contract, forbidden paths/effects, exact candidate identity, reference paths, and parent-owned checks in the brief. Mount reference material read-only when possible and state that it supplies visual grammar, not copyable markup or artwork.

If the approved hero calls for a featured image but no approved real capture exists, implement the image slot, blur/scrim/layering behavior, and an explicit honest fallback without generating art or hotlinking a third-party URL. Keep “the hero mechanism exists” separate from “an approved image is present.”

Update the durable implementation plan before dispatch when the new UI lane changes the acceptance shape: name the builder, Rust-owned paths, visual invariants, no-image rule, and the parent render gates. Do not let the old preview or a superseded platform source stand in for evidence about the new Rust front end.

## Outcome-first brief

Write the worker brief around intent and observable outcomes, not an implementation recipe. Include:

1. The owner's exact correction and the current failure mode.
2. The desired interaction model and what must feel different.
3. Reference products or media as behavioral inspiration and the limits on translation/copying.
4. Current visual evidence: geometry, hierarchy, clipping, focus, motion, and the relationship between the primary surface and navigation.
5. Exact owned files, forbidden paths, forbidden effects, and inherited invariants.
6. Truthful-data, accessibility, reduced-motion, responsive, input, and route requirements. When consolidating shells, agree one route-and-capability map before dispatch: map existing URLs, aliases, fragments, and registered panel IDs to operator destinations or embedded tools. Keep that map as the single source of truth — separate feature lists drift and let side panels disappear. Preserve auth, compatible deep links, and existing approval semantics. Do not turn per-request approval into a bulk action as part of a shell redesign, or present an unverified backend capability as enabled.
7. Deterministic parent gates and a separate browser/owner visual gate. For route consolidation, freeze the case matrix and harness before editing. Run them against the packaged predecessor first, then replay the same cases and harness against the packaged successor after commit. Compare identifier sets and assert the canonical shell, active destination, and visible capability marker on every mapped URL and panel. Prove required-auth fixtures return the expected refusal before comparing the two builds; matching server errors are not auth parity. Require an unchanged positive case and a missing or misrouted entry that fails the same assertion. A resolver unit test, registry count, or matching banner does not prove the old entry serves the new shell.

Give a destination and its similarly named settings subsection distinct route IDs. Verify each via direct entry and, if supported, the production event consumer; accepting a URL does not prove the event allowlist accepts it. For native changes, build and capture the primary shipped executable by name, not an optional app with similar branding.

### 3D and game-surface quality bar

For a 3D game or interactive world, separate **playable/prototype health** from **presentation quality**. A scene can load, accept input, pass tests, and still fail the owner's visual bar. Review the actual rendered hero and representative gameplay views for material depth (albedo/roughness/specular or equivalent), lighting and shadow readability, geometry fidelity, surface variation, asset completeness, environmental density, camera composition, HUD alignment, and visible placeholder-class geometry. Treat blank façade panels, untextured roof patches, flat skyline masses, sparse street dressing, washed highlights, aliased markings, and competing or misaligned controls as explicit findings rather than hiding them under "recognizable" or "functional".

Require the visual reviewer to return a strict verdict (`AAA/presentation-ready`, `prototype-only`, or `blocked`) plus strengths, highest-impact gaps, render-health observations, and unverified dimensions. Bind that verdict to the exact labeled screenshot and candidate identity; do not upgrade a prototype to presentation-ready because the build, tests, or preview server are healthy.

For owner-specified vision routes, verify both that the reviewer received pixels and that the requested route actually ran. Preserve model/provider metadata and the screenshot hash with the review artifact; if either is missing, report the visual pass as unverified rather than attributing findings to the named model.

For this owner's UI reviews, send the reviewer fresh screenshots **and the product contract**, not a request for generic visual polish. Explain what the product does, who operates it, its real user workflows and surfaces, which controls must reach live runtime behavior, the intended visual identity, and what must remain truthful when unconfigured. Include prior rejected interactions and reference-product originality boundaries. Ask for prioritized, evidence-located fixes plus things to preserve; separate pixel observations, source findings, and behaviors not exercised. A UI review must assess whether the interface lets the intended user operate the product, not merely whether it looks attractive.

Before editing, separate the **control protocol** from the **operator surface**. An MCP/API/backend route may implement the control plane without being the right place for its human UI: place controls under the domain navigation the operator uses (for example, Minecraft → Servers → Minecraft Panel), and reserve an MCP/API pane for protocol status, client keys, scopes, and transport diagnostics. Record the intended tab/route in the product contract and verify both the source location and the rendered active tab before review. Make the boundary deterministic: assert the domain section occurs inside the intended pane, assert that its identifying controls are absent from the transport pane, click the real domain tab in the browser fixture, and capture that active state at desktop and narrow-mobile widths.

When the owner asks to see the latest UI, provide the actual image attachments as well as the review status. Bind “latest” to the captured source identity and state which surfaces were not captured; never imply native desktop/mobile evidence from a browser screenshot alone.

Do not prescribe a CSS architecture, component tree, animation name, layout algorithm, or library unless the owner explicitly asks for that implementation. Hold the outcome contract fixed and let the selected design route choose the mechanism.

## Conjunctive multi-artifact and render closure

When the owner names multiple visual deliverables—such as rotor UI, iconography, Blender geometry, rendered media, and a fallback—the candidate contract is conjunctive. Inventory every named artifact before dispatch and require each one to be changed, hash-bound, and independently read back. A polished web layer does not close an unchanged Blender/media requirement, and a changed `.blend` file alone does not prove that the public video/poster path changed.

- Inspect the actual render pipeline before dispatch. A Blender script may emit frames only; encoding, poster extraction, and copying into `public/` can be separate mechanical stages. Name those stages and their outputs in the brief.
- Require before/after evidence for the primary visual surface: source/artifact hashes, representative render samples, and browser screenshots against the pinned base. Screenshot existence, a large pixel diff, worker confidence, or a successful build alone is not visual acceptance.
- If a worker times out after producing artifacts, treat the worker packet as incomplete. Inspect the exact session and current worktree, re-pin if scope or identity changed, and resume the same lineage when valid. Do not silently accept partial output or start a substitute design worker.
- If the worker has produced complete render frames but not encoding, the parent may perform only the mechanical encode/copy step when that boundary is explicitly declared and the frames are proven to be generated from the candidate source. Record the parent action, regenerate the manifest, and rerun the affected gates and verifier; never let mechanical packaging hide an absent creative deliverable.
- Freeze only after every named artifact is present, materially differs from the pinned base where change was required, and is bound into one final manifest. See `references/multi-artifact-render-closure.md`.

## Launcher/console interaction contract

For a launcher or console surface, the primary selector is an operating surface, not a bounded website carousel:

- Let the usable stage/viewport carry the composition; avoid narrow centered reading columns, hard visible rail edges, and equal dashboard tiles.
- Make the focused destination visually dominant. Adjacent destinations may remain visible as spatial context, but they remain subordinate and interactive.
- Use short, purposeful, one-shot transitions that communicate spatial handoff. Support both media-query and class-based reduced-motion paths.
- Keep unavailable, locked, sign-in, empty, and live states explicit. Never invent users, counts, comments, ranks, online status, or activity to make a surface feel inhabited.
- Preserve route semantics, keyboard/gamepad/pointer behavior, accessibility labels, responsive behavior, and existing external-egress boundaries.

Console-social references such as Nintendo Miiverse can inform low-friction community context, expressive human-scale feedback, and a sense that destinations are places rather than marketing cards. Do not copy proprietary artwork, branding, trademarks, or assets; translate behavioral principles into the target product's own visual language and truthful data model. See `references/console-launcher-design-brief.md`.

## Candidate-bound browser evidence and responsive closure

- Every browser/visual artifact is bound to one exact candidate. Give each successor unique report filenames and screenshot directories, and include `candidate_id`, commit, and tree in structured output. Never let a reusable harness overwrite an earlier candidate's evidence or treat copied screenshots as fresh proof.
- Run both design gate layers against the served candidate: source pattern checks with `--category slop`, then rendered quality checks with `--category all`. Capture and measure every contracted viewport, including any known-risk intermediate width (for example 1024px) and print media; source CSS can pass while browser quality or overflow still fails. Rerun the full rendered gate after every HTML/CSS repair and freeze a new pin before review.
- Make local reverse proxies preserve non-2xx responses and response headers when testing negative routes; clients such as `urllib.request.urlopen` raise on 404 and can turn a valid route-back requirement into a proxy exception. Use a status-preserving HTTP client and verify both success and intentional 404 paths.
- For an authenticated admin or control pane whose remote API is unsafe or unavailable for visual QA, copy the exact candidate web assets into a disposable local bundle, serve them with `python3 -m http.server`, and launch headless Chrome with CDP. Install a pre-navigation `Page.addScriptToEvaluateOnNewDocument` fetch shim that returns explicitly synthetic, non-production fixtures only for the required read endpoints; label the render synthetic and never use it to claim live health, authorization, or effect success. Capture at least desktop and narrow-mobile viewports, activate the target tab before measuring, inspect DOM rects/overflow, and submit the actual pixels for review.
- If the marketing site and running application come from different candidates, pin them separately and label the mismatch in every visual-review brief; embedded runtime screenshots do not make the site and application one integrated release. Freeze a dirty static site into a hash-bound snapshot before capture rather than editing or serving over the owner's live showcase.
- Submit actual pixels through an image-capable input, with labeled viewport captures and full-resolution originals retained. A path, hash, or textual screenshot description does not demonstrate that the reviewer saw the UI. Use an overview contact sheet for navigation, not as the only evidence for small text or dense controls; require original-image review or mark those details unverified.
- If a harness contains a stale hard-coded evidence path, copy it to a disposable path, retarget it, and rerun against the exact candidate checkout. Reconstruct failed predecessors only in disposable worktrees for provenance; their results are not current acceptance evidence.
- Visual closure must check the whole responsive surface, not only the requested component: selected and neighboring cards, rotor controls, action rows, console/plaque, system launcher, HUD legend/note, and touch deck across every required viewport. Include geometry/intersection results and representative screenshots.
- If an independent reviewer finds two defects in the same responsive/layout family, escalate the next successor brief to a complete multi-viewport overlap audit and regression coverage rather than applying a second single-coordinate patch.

See `references/candidate-browser-evidence.md`.

## Reference images are specifications, not artwork

An owner-supplied screenshot of a product UI is a **layout and behavior
specification**. Never use its pixels as a background or hero asset: the chrome
you are supposed to build is already baked into those pixels, so live DOM drawn
over it duplicates every element and the surface can only ever describe the one
item that was captured.

- **Recover the grammar by measuring, not by eyeballing.** Run
  `tesseract ref.png stdout --psm 11 tsv`, then divide each word box by the frame
  size. A block whose top sits near 0.70 of frame height with letter height ≈0.10
  is a bottom-anchored headline, not a centered card; a strip of chrome-sized
  boxes along the bottom edge is a control row. Derive anchoring from those
  ratios before writing any CSS.
- **OCR the reference early for the reason you will otherwise miss:** it also
  tells you whether text is burned into the image, which decides whether that
  image may ever be an asset.
- **Source per-item artwork separately** — product/modpack banners, key art,
  screenshots per destination — and cache it into your own origin. Never
  hotlink a third-party CDN at runtime; it leaks user IPs, adds an availability
  dependency, and breaks offline/preview verification.
- **When artwork legitimately contains a baked-in wordmark**, bias
  `background-position` away from the content column and deepen the scrim over
  that column, then prove it by OCR'ing the rendered page and confirming the
  baked text no longer reads through next to your live title.
- **Judge the composition against the reference's own geometry.** If the owner
  says "like the original, fullscreen edition", the deliverable is art edge-to-edge
  with content anchored where the reference anchors it — not a bounded glass card
  floating in a centered column. Equal-width cards, a centered reading column, or
  a pill-shaped container around the whole surface reproduces the website mental
  model the owner is rejecting.

See `references/rendered-overlay-verification.md` for the asset-type, OCR, contrast,
per-item cycling, and collision-matrix recipes, and `scripts/cdp_probe.py` for a
stdlib-only CDP client that reads live rects and computed styles out of a real
render (start the browser with `--remote-debugging-port=9333` first).

When the surface under review sits behind a sign-in gate, use
`references/gated-surface-browser-evidence.md` — the throwaway-account recipe for
rendering an authenticated admin, including the endpoint-shape, edge-block, and
mandatory-cleanup details.

For a missing or illegible favicon/app icon — why a detailed emblem cannot be
cropped into a 16px icon, how to render SVG gradients faithfully, and the full
asset set to ship — see `references/app-icon-and-favicon-derivation.md`.

## Owner-named design references: render the product, not an article about it

When the owner rejects a design and answers with a URL, the URL often points at
prose *about* a product (a template round-up, a blog comparison) while the
reference he means is the rendered product. Load the live demo and measure it
before writing any CSS.

- **Sample the render, do not paraphrase the prose.** Read the pixel histogram and
  computed geometry: dominant surface colours, accent hex, sidebar width, border
  colour, radius. A template's identity is those numbers — a paragraph saying
  "sleek, responsive, customizable" cannot stop you from building the opposite.
- **Write the measured palette into the brief and the report** (for example
  `page #F9FAFB, card #FFFFFF, border #E5E7EB, accent #465FFF, sidebar 290px`) so
  the next pass has no room to drift.
- **A light reference means a light build.** The expensive version of this mistake
  is a dark, glow-heavy console for a reference that measures 68% white with one
  indigo accent: every element works and the owner still calls it horrible,
  because the surface language is wrong rather than the layout.

## The internal console is its own surface

An ops/admin console is not a page inside the public product, and it does not
inherit the product's decorative theme.

- **Separate address and identity.** Give it its own route, its own title, its own
  brand mark and an explicit exit. Keeping the old path as an alias is fine for
  bookmarks; the primary address should say what the surface is.
- **Remove the product's chrome outright** — its nav stylesheet, nav element and
  nav script — plus any body padding that existed only to clear that bar. Leaving
  them in makes the console read as another section of the site, and the owner
  will report it as "still in the main app".
- **Light, dense, conventional.** An admin surface is tables, figures and long
  lists: white cards on a soft gray page, thin borders, tabular numerals and one
  accent read faster than a themed dark surface. Reserve the product's atmospheric
  dark aesthetic for public surfaces where mood is the point.
- **Mobile is a layout, not a narrow desktop.** A console built desktop-first has
  a fixed-width rail and wide tables; on a phone the rail eats half the screen and
  every table scrolls sideways, which hides columns entirely and reads as missing
  data. Below ~860px: rail becomes a horizontal scrollable tab strip pinned to the
  top; tables become stacked cards with each cell labelled from a `data-label`
  attribute so a stacked row still says which column it came from; modals go
  full-viewport with a sticky action bar and safe-area padding; inputs are 16px
  (below that, iOS zooms on focus); targets are 38-44px under
  `(hover: none) and (pointer: coarse)`, and nothing is hover-only. Verify at 390px
  by asserting `scrollWidth === clientWidth` — horizontal overflow inside a flex
  row is invisible to `document.documentElement.scrollWidth` unless you check.
- **Content-size table columns and bound sparse panes.** Default even column sharing puts a severity `2` in a 200px column on a one-row table — the page reads stretched and unfinished. Give data columns `width: 1%; white-space: nowrap` and let the name/subject column take the slack. Cap form/list pane content (`max-width` ≈1160px, centred) with an explicit wide opt-out class for data-heavy panes (long tables, telemetry), and make empty states explicit (dashed card, empty glyph) so an unpopulated pane reads as a state, not a broken render. For the probe recipes that turn "space feels wrong" into numbers, see `references/console-layout-audit-probes.md`.
- **“Manage”, not just view, or the owner will say so.** A console that renders
  rows and offers no mutation is a read-only report, and reporting is the first
  thing an operator outgrows. For each entity surface, ship the full control set
  the domain implies — for accounts: role change plus suspend/reinstate with a
  required reason; for a resource list: create, edit, reorder, hide, delete. A
  destructive control needs its guards in the same change: refuse acting on
  yourself, require a reason, gate acting on a peer of equal-or-higher rank, and
  revoke live sessions so a suspended user cannot keep browsing on an existing
  cookie.
- **Gate the page server-side.** Serving a privileged shell to anonymous callers
  and redirecting in JavaScript is not access control — the markup arrives first.
  Return the redirect from the handler unless the session holds the permission.
- **A dashboard needs at least one real trend, not just KPI tiles.** An operator
  asks "is this growing" before "what is the total", and a grid of six counters
  cannot answer it. Ship the time series with the counters, and if the underlying
  rows do not exist yet, say which store the numbers come from and add it rather
  than drawing a placeholder. See `references/admin-dashboard-charts.md` for the
  bucketing, DISTINCT-count, coverage-honesty and DOM-verification rules —
  including why `COUNT(*)` over a per-entity-per-minute table overstates a chart
  by roughly the sample rate.

## Unify a console that already contains two design languages

A console frequently holds a vendored shell and one imported panel that arrived
with its own styling (a telemetry card, an embedded chart component, a copied
dashboard module). The owner reads the mismatch as "the rest looks horrible" and
the panel as the good one. The fix is to **re-derive the host layer from the
embedded panel**, not to restyle the panel.

1. **Measure both sides before editing.** Read computed style for one element of
each family — surface colour, border, radius, shadow, label size/weight/case,
value family — and diff them. Name the numbers in the report.
2. **Adopt the panel's system as the console's tokens**, not as per-component
  overrides: page/card/border/ink colours, radius, shadow, font stack and a
  shared `--label-size`/`--label-track`. The embedded panel then matches for
  free, and new panes inherit one language.
3. **Rebuild the loudest offenders, do not tint them.** A dark hero with a lime
  decorative orb, an 800-weight headline, or a solid accent fill on the active
  nav item are different products from a flat bordered card with an uppercase
  micro-label. Deleting the decoration and rebuilding the surface is the change;
  adjusting its hue is not.
4. **Prefer a divided ribbon over floating pills** for a KPI row: `border-top`
  plus per-cell `border-left` reproduces the reference's density at any count,
  where `flex-wrap` pills break onto a second row and read as debris.
5. **Re-capture and rate coherence, then look for the residuals the restyle
  exposes** — usually a too-dark active state and two panels quoting different
  numbers for the same quantity (see `references/admin-dashboard-charts.md` on
  cross-panel consistency).

## A theme that styles selectors no template uses is a no-op

Before editing a theme file, confirm the selectors it targets actually exist in
the markup. A theme written against an invented component vocabulary still parses,
still passes CSS lint, still has a `:root` token block — and changes nothing,
because a vendored stylesheet loaded earlier already styles the real class names.
The symptom is a fix that "did not apply" while `git diff` shows the edit.

- **Read the template for its real class names first** (search the `.html` for
  `class="` with `search_files`), then check the theme covers those, then check any
  vendored sheet loaded before it for competing rules.
- **Load order decides ties.** A vendored `main.css` linked before `themes/x.css`
  loses at equal specificity in file order but wins any selector the theme omits.
  Restyling requires covering the real selectors, not raising specificity on the
  wrong ones.
- **Run the repo's own completeness gate** when one exists (a `theme-check.py`
  that inventories classes from markup and fails on unstyled ones). It converts
  "looks unchanged" into a list of exact missing selectors. If the gate reports
  structural shell classes as unstyled, the theme was never styling the shell.
- **Do not assume a second theme file is the live one.** Check which stylesheet
  the page actually links and which rules the browser computed; a theme may exist
  in the tree and never be served.

## Scope and framework-shell rules

- Treat a quick UI correction as a scoped surface repair: change the named navigation/shell files and their required styles only; do not opportunistically rewrite product versions, release labels, documentation copy, or unrelated content because that obscures visual diagnosis and widens the candidate.
- For framework-owned navigation, inspect the framework component, the page-frame wrapper, and one generated representative page before editing. Target the actual nested DOM, not a guessed selector; use `references/starlight-header-layout.md` for Astro Starlight shells.
- If the owner redirects the session to provenance, a correctness correction, or a stop instruction, preserve the current candidate and stop the UI mutation. Treat the latest correction as the active scope; do not continue stale enhancements from the previous request. Resume only after explicit continuation, then re-read the current diff and re-pin if the scope changed.

## Wiki and documentation home navigation

For wiki/documentation home surfaces, treat the home page as a wayfinding surface rather than another article listing. Put one full-width route map or section index ahead of content, and do not render two competing global/contextual sidebars on the home route; reserve sidebars for listing and article routes where local context earns the space. Derive route labels, counts, and destinations from the canonical category registry so navigation cannot drift from the corpus.

When the owner says a wiki still looks like a named generic reference, treat that as an information-architecture correction before a palette polish: compare the rendered first fold at matched desktop, tablet, and mobile widths, then change the composition that makes the surfaces feel equivalent. Read back the DOM and pixels after the edit: assert the home has one primary navigation model, no visible duplicate rails, keyboard/focus access, truthful counts, and zero horizontal overflow. Keep the candidate bounded to the home shell/navigation and its required styles unless the owner explicitly expands scope.

See `references/wiki-home-navigation.md` for the reusable route-map contract and browser assertions.

## Candidate workflow

Before substantive edits, pin the base commit and preserve the exact dirty and untracked state without staging or committing unrelated changes. Create a named branch or isolated candidate from the verified base only where the scoped repository and authority permit it; never commit into a live runtime checkout merely to make a backup. If a Git safety or author override is needed, use per-command `git -c safe.directory=<repo>` or `git -c user.name=... -c user.email=...`; do not change global Git configuration.

1. Inspect the canonical repository, current candidate, project rules, screenshots or source-located visual evidence, and existing tests. Compare representative rendered live routes and the served asset identity with the proposed source and its build; a service's working directory or nearby `dist/` does not prove that the checkout generated the active UI.
2. If source and deployed UI differ, preserve both, locate matching source, and report the mismatch. If matching source remains unavailable, obtain an explicit choice before using an older or different baseline; label the resulting work a separate candidate, not a continuation of the deployed build.
3. Classify risk/data/authority. For bounded public-static UI edits, pin the exact base identity, allowed paths, forbidden effects, inherited invariants, route, and visual gate.
4. Probe the selected review client with the same input modality as the real task before dispatch: after a text marker, attach a small synthetic image and require an observation that depends on its pixels. Inspect the actual result event, exit status, returned model metadata and response text. CLI help accepting an image flag, a catalog listing, and a successful text-only probe do not establish that the active gateway/client can deliver screenshots. If image delivery is unproven, stop the visual-review claim; do not describe an untested API alternative as a working route. Before the probe, check the parent's own vision tool on the active platform: `hermes tools list --platform <platform> | grep vision`. If it is disabled there, run `hermes tools enable vision --platform <platform>` and start a new session, since toolsets load at session start. A delegate's `images` argument helps only when its route accepts image input; a text-only child will not see the pixels.
5. Dispatch one candidate-only worker with an outcome-first brief. Keep the same candidate lineage when scope remains valid.
6. Quiesce the worker and read back the actual diff. Workers return candidates, never acceptance.
7. Run parent-owned deterministic gates: focused tests, syntax/type/lint/build checks as applicable, the repository's canonical asset-version/cache-buster generator after JS/CSS edits, diff check, changed-path allowlist, secret/effect scan, and exact candidate manifest. Include generated asset-version outputs in the candidate rather than leaving hashes stale.
8. Keep visual/browser QA separate. Static tests can prove structure and behavior contracts but cannot prove composition, motion feel, viewport geometry, or visual quality.
9. Use one independent read-only verifier when the risk/acceptance profile requires it. Hermes records acceptance separately; acceptance never authorizes effects.
10. Before reporting review status, read the exact run's completion metadata and nonempty report, confirm normal completion rather than truncation, and check that its findings refer to the supplied labeled images. Distinguish process launched, image delivery verified, review complete, and candidate accepted. An empty report file, initialization model event or process-start result proves none of the later stages. If the run failed, correct any earlier submission/completion claim explicitly and preserve its evidence as superseded; report the actual blocker without attributing opinions to the reviewer. Then report candidate status, exact digest, evidence, blockers, uncertainty, and owner actions. Do not deploy or publish without separate named authority.

## Initial entry and persistence checks

When a UI requirement says the experience must visibly load or arrive on page load, test more than a fresh browser context. Persistent local state can make a correct first-visit path disappear on later reloads.

- Exercise both fresh storage and persisted storage with a hashless launcher URL.
- Verify the intended initial scene, visible loading/arrival surface, exact notice/copy, primary control, viewport containment, and page errors before any skip or timeout.
- Exercise explicit deep links separately (`#world`, district routes, overlays) so the fix does not destroy route semantics.
- Verify skip/auto-entry and reduced-motion timing after the initial surface is observed.
- Treat dev-server readiness, DOM presence, HTTP success, or a fast boot log as insufficient UI evidence; use rendered browser state and immediate/settled screenshots.
- If the desired behavior is a launcher arrival on every hashless page load, do not let a persisted `entered` flag suppress that path. Preserve persistence for explicit routes and post-entry state unless the product requirement says otherwise.
- Distinguish fresh navigation from an actual browser reload. Test `performance.getEntriesByType('navigation')[0].type` (or an equivalent navigation signal) before startup state is created; a persisted explicit hash may be a valid direct deep link on `navigate` but still require the arrival screen on `reload`. Test the same URL with both `page.goto(...)` and `page.reload(...)`, and sample before and after the arrival timer. See `references/reload-aware-launcher-arrival.md`.

Use `references/persisted-launcher-arrival.md` for the reusable reproduction matrix and evidence fields.

## Interruption recovery

If a worker is interrupted after making edits but before returning its result:

1. Inspect the live worktree and changed-path allowlist; do not replay interrupted tool calls blindly.
2. Locate the exact persisted worker session and inspect its last durable action when available.
3. Resume the exact session only after re-pinning the current candidate and requiring a fresh delta read. If the session is unavailable, start a successor run and label the lineage change.
4. Treat a missing or partial worker report as a worker-evidence blocker, not as proof that the candidate is good or bad.
5. Re-run parent-owned gates from the current candidate, regenerate the manifest, and record the interruption explicitly.
6. Keep acceptance, deployment, publication, and owner effects separate from recovery.

## Absolute visual requests ("no shadow", "fully transparent", "no bubbles")

An absolute owner correction is closed by measurement, not by eyeballing a screenshot. Repeated "still has X" replies mean the first pass fixed only the elements that were visible to the agent.

1. Before editing, run one DOM scan in the target mode over every visible element and list those with a non-transparent `backgroundColor`, any `backgroundImage`, a non-zero border, `boxShadow`, `textShadow`, `filter`, or `backdropFilter` (id/class, rect, value). Controls, badges, logo marks and the full-screen backdrop layer are the usual leftovers.
2. Fix everything the scan lists in one pass, scoped to the mode (`body.<mode> …`). Re-run the scan; the pass condition is an empty list apart from named exceptions such as the page background and focus rings. Keep keyboard focus outlines.
3. Inject representative content (user, agent, error messages) before scanning; an empty transcript hides the message-bubble rules.
4. Beat existing rules with selector specificity or source order, not `!important`; the project's a11y/asset checkers flag forced `!important` backgrounds.
5. A DOM scan cannot see canvas-drawn glow. State that the orb/canvas rendering was not covered and ask which element if the owner still sees one.

## Single-file static export (the "one HTML for a web agent" deliverable)

A request for the UI as one self-contained HTML file is a request for a **snapshot**,
not a second deployment, and it must say so on its face. The delivery rules — deriving
the inline list from the page rather than a hand-kept array, snapshotting the endpoints
the UI actually fetches, gating any fetch shim on `location.protocol === 'file:'`,
and verifying from `file://` — are in
`references/single-file-static-export.md`, together with how to adopt a redesigned
single-file UI without regressing fixes the live shell already carried.

## A named approved design is a requirement, not a suggestion

When the owner approves a specific design and assigns it to a specific builder (a
named model, a named designer, "the mockup we agreed on"), the artifact they produced
**is the specification**. If it is not on disk, the work is blocked — not
reinterpreted.

- **Report the gap; never substitute.** Re-deriving a page that satisfies the same
  functional contract is not a fix, it is a different design shipped under the
  approved one's name. The owner approved the pixels, and a functionally-equivalent
  surface still fails the requirement. Say exactly what is missing (which artifact,
  from which builder, what it was supposed to contain) and stop.
- **Hunt for it before declaring it missing, and say how you looked.** One empty
  search is not a conclusion. Cover, in order: the repo (branches, open PRs,
  stashes, `git fsck` dangling commits, and `git log --all --diff-filter=A --name-only`
  for files that ever existed), every `git worktree list` path, the specialist
  profile's `work/` and `designs/` output dirs and its session/state DB, the
  adjacent agent homes (`~/.claude/projects`, `~/.codex`), Hermes attachment and
  image caches, the deploy host trees, the share/preview host, and `gh repo list` /
  `gh api .../branches` across the org. Use `search_files` for the filesystem
  sweeps and report the search as evidence.
- **Check whether it arrived through a bridge or a handover channel before blaming
  the builder.** A builder on another machine may have delivered into a chat bridge,
  a hosted-room inbox, or an attachments directory that is empty because nothing was
  sent. Read the bridge/service log's last entry and the inbox table's row count: an
  audit log whose last line predates the work is proof of **no delivery**, which is a
  different (and reportable) fact from "the builder did not build it".
- **A nickname is not a filename.** If the owner refers to the builder by a model
  nickname rather than a product name, resolve the nickname to a model family first
  (`vonix-agent-catalog` → catalog) — grepping the filesystem for the literal
  nickname finds nothing and that emptiness is meaningless.
- **Offer the owner the fork in the road, not a decision made for them.** Name the
  real options — deliver the artifact, deliver the reference it was built from, or
  explicitly accept an interim design — and state plainly that accepting an interim
  page is a design decision requiring their word, because it is not the approved one.

A subdomain or route left serving an honest 404 is a better outcome than an unapproved
design served at the approved one's address.

## Pitfalls

- A polished screenshot, worker confidence, HTTP 200, source presence, or passing static tests alone does not establish visual acceptance.
- OCR, PIL, and pixel-count output are supplementary measurements, never a visual verdict. A review that cannot view the image and falls back to those scripts must say "no visual review" and stop; its OCR-derived findings are not design judgement and must not be presented as one.
- Never report a UI, preview, or "it's live" status from HTTP status codes and layout math alone. Open the page in a real browser and look at pixels before reporting, or say explicitly that nothing was rendered. A route answering `200` while the browser applies zero styling is the normal failure, not an exotic one — a static handler that labels a stylesheet or script with the wrong `Content-Type` gets MIME-blocked, and `curl -w '%{http_code}'` cannot see it. Always print `%{content_type}` per asset.
- Do not reuse an owner-supplied reference screenshot as background or hero art; its pixels already contain the chrome, so the result duplicates every element and can only describe one item.
- Do not sample contrast, clipping, or alignment from hand-typed pixel coordinates. Read the element's live rect from the DOM and crop exactly that rect; a stale y-offset measures empty background and reports a false pass or a false failure depending on which direction you guessed wrong.
- **An async CDP evaluate without `awaitPromise` returns `{}`, which reads as a completely broken page.** `Runtime.evaluate` with `returnByValue` serializes a Promise as an empty object, so probing an async IIFE reports no fields at all. Set `awaitPromise: true` before concluding anything failed; the bundled `scripts/cdp_probe.py` `CDP.value()` already does. A probe that returns `{}` for every key is a harness bug until proven otherwise.
- **Measuring an element inside an inactive pane reports 0×0 and fabricates a collapsed-layout bug.** Tab shells keep every pane mounted and toggle `display:none`, so a rect read on a child of a hidden pane is all zeros. Assert which pane is active (`getComputedStyle(pane).display` or the `is-active` class) and re-measure in the pane that actually contains the element before reporting a sizing fault.
- **`pkill -f <pattern>` can kill the shell running it**, because the pattern matches its own command line — the command dies with SIGTERM and the work never runs. Resolve the PID from the listener instead (`ss -ltnp | grep :<port>`, then `kill` that pid).
- Do not seed a latency, count, or status readout for only some items. An early-return loop such as `if (i > 0) ping(i)` leaves the initially visible item permanently blank while every later item is correct.
- A dev-server `ready` message proves only that the server started; it does not prove that the first rendered route shows the required loading/arrival surface.
- Persistent local/session state can suppress a loading or arrival screen after the first visit. Reproduce with `entered=1` plus a hashless URL before concluding the screen is present.
- Testing only a fresh `goto(url)` is insufficient for reload-sensitive startup UI. The browser may return to `#world` or `#district/...` after entry; verify the exact persisted URL with `page.reload()` and assert the arrival state before the timer settles. Do not confuse an unknown hash such as `#section` with a valid district route or with a hashless path.
- A generic visual skill or copied reference can pull the candidate back toward a conventional website; preserve the owner's interaction-model correction.
- Do not treat an article or round-up *about* a design reference as the reference. Render the product, sample its palette and geometry, and quote those numbers back; describing a template from its marketing copy is how a light dashboard gets rebuilt in dark neon.
- Do not reuse a public product's dark/decorative theme for an internal admin console, and do not leave the public nav bar or its padding in it. Both read as "this is still the main app" rather than a separate operational surface.
- Do not gate a privileged page with a client-side redirect; the console markup is delivered before any JavaScript runs.
- **Build interactive rows as DOM nodes, not an `innerHTML` template literal.** Row fields routinely include user-controlled values (display names, emails); a template literal concatenates them as markup and a crafted name injects into the admin console. Another reason to prefer nodes: a template string cannot carry per-cell `data-label` attributes cleanly, so the mobile stacked layout silently loses its labels.
- **Let optional data fail independently.** Exercise a fixture where the primary request succeeds and the optional enrichment is disabled or unavailable; assert that the usable primary view still renders. A shared `Promise.all` rejection can turn healthy data into an apparent whole-page failure.
- **A catch-all in a data loader will blame the network for a renderer bug.** `catch { status.textContent = "Couldn't reach the service" }` around `await fetch(...)` also wraps the subsequent render call, so a `ReferenceError` from a helper that is out of scope reports as a connectivity failure — and you go and check the server, which is fine. Keep the fetch and the render in separate try blocks, or log the caught error to the console and distinguish a network rejection from a thrown `ReferenceError`. If a helper is used by more than one script section, define it at module scope; a function declared inside one IIFE is invisible to the next.
- Prompting a model to “act as Opus” does not select Opus; use the actual CLI/model route.
- Equal-width card rows, bounded content columns, opaque edge fades, and detached navigation often preserve the website/carousel mental model even when the colors look futuristic.
- Do not mix a navigation repair with version/content rewrites; unrelated edits widen the candidate and make it impossible to attribute the visual result.
- Do not hand-write escaped framework selectors from memory; inspect the emitted CSS/DOM or use a stable attribute/class-token selector, because over-escaping can silently make the intended rule a no-op.
- **Swapping a Tailwind utility class in markup is a silent no-op against a vendored (prebuilt) CSS bundle.** The compiled sheet only contains the classes that existed at build time: changing `py-1` to `py-1.5` in the HTML removes the padding entirely — the element shrinks, nothing errors — because `py-1.5` was never compiled. Grep the vendored `tailwind.css` for the exact utility before editing class attributes. When the class is absent, override from a stylesheet you control, and verify the computed value live: equal-specificity ties against a utility are unreliable (runtime-injected component stylesheets can reorder the cascade regardless of source `<link>` order), so escalate to `!important` or a higher-specificity selector and re-measure on the deployed page.
- Do not use global overflow hiding to conceal a broken header or control; constrain the offending title/search zone and verify the actual element bounds.
- Do not make neighbors inert, hide truthful unavailable states, or add fabricated social activity to create atmosphere.
- Do not infer the human UI location from the backend route owner. Protocol ownership and information architecture are different concerns; putting domain controls under an MCP/API tab makes the console read like a transport debugger and forces avoidable rework.
- Do not let a worker edit auth, backend, database, runtime, deployment, or production paths to solve a visual problem.
- Do not ship a single-file export whose inline script list is maintained by hand; it silently omits whatever the page gained after the builder was written, and the omitted modules fail as absent features rather than as a missing file.
- Do not install a snapshot fetch shim without a protocol gate, and do not assume a DOM removal that runs at script position can see an element defined further down the document.

## Verification

A design-sensitive candidate is ready for visual review only when:

- the exact candidate and allowed paths are pinned;
- deterministic gates pass on the current worktree;
- no forbidden effects or protected-domain changes are present;
- reduced-motion, accessibility, truthful-state, and input contracts are read back;
- visual/browser QA is either independently completed or explicitly recorded as unavailable;
- acceptance and owner effect authority remain separate.

For the reusable brief and recovery details, load `references/console-launcher-design-brief.md`.

For dashboard charts drawn without a library — bucketing by range, DISTINCT-entity
counts, coverage labelling, and DOM-based verification — load
`references/admin-dashboard-charts.md`.

For Astro Starlight shared-header repairs, load `references/starlight-header-layout.md`.

For deterministic layout-audit probes behind a vague "space looks wrong" complaint,
load `references/console-layout-audit-probes.md`.

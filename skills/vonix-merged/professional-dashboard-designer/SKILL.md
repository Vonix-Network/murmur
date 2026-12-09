---
name: professional-dashboard-designer
description: Design enterprise dashboards; use for SaaS/admin CRUD, analytics, MUI, Next/Vite, responsive UX, and visual QA.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: design
---

<!-- provenance: hermes-oro:design/professional-dashboard-designer sha256:c1ab0bc7a56c89b1; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Professional dashboard design router

Use for enterprise/SaaS/admin dashboards, analytics, CRUD tools, marketing-plus-dashboard surfaces, or MUI v6/Next App Router/Vite React design and implementation. Preserve product identity, real data boundaries, accessibility, and responsive behavior.

## Design contract

- Choose an app-like information architecture: icon rail/sidebar, clear page hierarchy, full pages for complex workflows, drawers/modals only for bounded actions.
- Use a consistent shell, spacing/type/color tokens, card/table vocabulary, empty/loading/error states, and keyboard/focus semantics.
- Mock data is allowed only in explicit development fixtures and must be absent from production builds. UI success must reflect a real successful operation; never fake a save/toast.
- Inspect the existing source/deployed target before redesigning. Preserve user changes and verify the actual served artifact, not only a local build. After porting UI changes, compare selector-level CSS as well as markup: a byte-identical header can retain a foreign background, inset, blur, border, radius or shadow through non-conflicting merge hunks. Test computed styling on the served route, not just element presence.
- Reconcile rejected patch hunks against current source before reapplying or reporting a missing feature; an integrator may already have implemented the behavior with different surrounding text or shortcuts. Keep the rejection as unresolved evidence until every intended behavior is verified, rather than treating the `.rej` filename itself as a functional failure.
- Pin the scope of the owner's reference before fan-out: a product-wide dashboard reference governs navigation, composition, typography, spacing, surfaces, forms and interactions across the suite, not merely the linked chat page or accent color. Retrieve observable reference evidence, distinguish inaccessible details from observed ones, and give every lane the same reference contract. For Zeon's main app, OkyAI's overall dashboard is the primary visual reference; keep the separate voice HUD unchanged.
- Treat requests for a complete production suite as end-to-end implementation requirements, not permission to substitute disconnected local prototypes. Bind every advertised workflow to real authenticated APIs, durable storage, revision/conflict handling, authorization and exercised UI-to-backend tests. Browser-local saves, static agent cards and disabled controls are design artifacts, not completed backend systems. Never satisfy a request to remove prototype labeling by hiding missing functionality; finish the systems before production promotion.
- **Measure the reference's surface before writing any CSS, and do not substitute your own aesthetic.** An owner who links a template means *that* look. Render the reference and sample it — a top-colour histogram over the live screenshot settles light-versus-dark in one command:

  ```python
  from PIL import Image; from collections import Counter
  im = Image.open('ref.png').convert('RGB')
  px = [im.getpixel((x,y)) for y in range(0,im.height,5) for x in range(0,im.width,5)]
  for c,n in Counter(px).most_common(6): print(c, f'{100*n//len(px)}%')
  ```

  A page that reads 68% pure white over `#f9fafb` panels is a light admin surface; building a dark neon console from the same brief is not a near miss, it is the wrong product and comes back as "this is horrible". Pull the accent hex off the same render (`im.getpixel` on a nav pill) rather than inventing one. Reserve dark surfaces for the marketing/picker page and light surfaces for dense data — a console of tables and numbers reads badly on near-black.
- **When the owner says the app replaces an existing surface, build it standalone.** Do not wire fallback reads to the old service, do not keep its API as the source of truth, and do not present a read-only mirror as the new app. Seed local data from the current listing once, then own it; the owner will say "we are 100% building new app standalone" if a residual dependency is visible, and that is a rework rather than a review note.
- When an owner supplies a reference, inspect its actual UI and source before prescribing components or claiming a dependency is necessary. Apply its interaction hierarchy across every requested application, not just one example; respect an explicit from-scratch choice, and assess real rendered screenshots and working interactions rather than CSS or element-name counts. When native and web applications are both requested, deliver separately tested user paths for both; shared engines or a native fork do not substitute for a from-scratch web interface.
- Pin the final route and protected surfaces before implementation: a new additive `/app` candidate does not satisfy a requested replacement of `/`. Verify the actual requested route with the new shell and complete workflows before promotion; keep the prior surface rollbackable and protected HUD assets byte-identical.
- **A privileged console is its own application, not a page inside the site shell.** When the owner asks to build or remodel an admin/control console, give it a separate address and its own shell: no shared site nav bar, no body offset left over for a nav that no longer renders, its own identity in the rail, and an explicit exit control. Assembling it inside the main app's chrome gets read back as 'this is still in the main app' and returned for rework. Gate the page **server-side** — a handler that returns the console markup and redirects unauthenticated callers from JavaScript has already disclosed the entire privileged shell; redirect from the handler, and prove the no-cookie, bogus-cookie, plain-user and admin cases by HTTP status.
- **Give app JS/CSS a content hash in the URL and never rest on a bare cache TTL.** An unversioned `/admin.js` behind any cache (nginx `expires`, CDN edge) keeps serving the previous bundle after a deploy, so new markup runs old code and shipped features look missing. Rewrite asset references to `?v=<content-hash>` at serve time and mark HTML/JS/CSS `no-cache, must-revalidate`; the URL changes when the file changes, so no cache can conflate generations.
- **A page-level bootstrap call must be the LAST statement in the bundle.** Appending a new module below an existing `boot()` / `init()` / `main()` invocation leaves that module's `const` and `let` in the temporal dead zone when boot runs — function declarations hoist, module-scope bindings do not — so the first call into the new code throws and the shell's loading placeholder stays on screen forever with no visible error. Symptom the owner reports: the page is "stuck on Checking services…" or every stat shows an em dash while the API returns real numbers. Keep the bootstrap last, and when you append to a large hand-rolled JS file, check where the existing bootstrap call sits before assuming order is harmless.
- **Verify the PAGE, not each panel in isolation.** A console can pass individual checks — call each loader, assert each pane's markup, capture each tab — while the assembled page never booted. Exercise the real route end to end (load `/control`, wait for the placeholder to clear, read populated values off the live DOM) before reporting a dashboard fixed; per-panel assertions are what let a whole-page bootstrap failure survive a "fixed and verified" report.
- **Only coerce numbers you own.** A shared KPI/stat helper that runs every value through a number formatter turns an already-formatted `"$25.00"` or `"4/4"` into `NaN` — so the panel renders `NaN` for every money/count field while the endpoint is correct. Have the helper format only `typeof value === "number"` and pass strings through unchanged.
- **A public AI/agent endpoint needs a limit, not a login wall — and the wall is the wrong fix.** A support chat is anonymous by product design, so requiring a session breaks it; but every turn spends model budget, so an unthrottled anonymous POST is a cost-abuse vector. Use a sliding-window limiter keyed by address for anonymous callers and by session for signed-in ones (so it cannot be reset by dropping a cookie), plus a global ceiling so a distributed flood still cannot drain the budget. Verify by driving the real form until it refuses, and require the refusal to state what happened and how long to wait — collapsing a 429 into "couldn't produce an answer" hides the only actionable case, and claiming the UI handles limits without writing the branch is worse than not handling them.
### Desktop-first shells fail on a phone, and tables are the worst part

An admin console built desktop-first gets returned as "not very optimized for
mobile" — a fixed 290px rail eats half a phone screen and wide tables scroll
sideways, which hides columns entirely and reads as missing data rather than as a
layout choice. Treat the mobile shell as a second layout, not a squeeze:

- **Rail becomes a horizontal, scrollable tab strip** pinned to the top
  (`flex-direction: row; overflow-x: auto` with the scrollbar hidden). Keep it
  `sticky` so navigation is reachable at any scroll depth.
- **Tables become stacked cards, one row per card,** and every cell carries its
on its own label via a `data-label` attribute rendered with `td::before { content:
attr(data-label) }`. Without the label a stacked row shows bare values and the
reader cannot tell which column is which — the fix is half-done.
- **Modals go full-viewport** with a sticky action bar and `env(safe-area-inset-bottom)`
  padding, so the primary button is not under the home indicator.
- **Inputs must be ≥16px font-size on small screens** or iOS zooms the page on
  focus and the layout jumps on every tap.
- **Gate on `@media (hover: none) and (pointer: coarse)`** for 38–44px targets
  rather than relying on hover affordances that never fire on touch.

Verify at 390px with `document.documentElement.scrollWidth === clientWidth` —
horizontal overflow is the failure the owner sees first and the one a desktop pass
never catches. Assert the stacked shape too (`getComputedStyle(row).display ===
'grid'` plus a labeled cell), because a media query that parses can still fail to
match.

- **A console's mutating fetches need the CSRF header from the shared helper, not a hand-rolled `fetch`.** Every new write endpoint you add will look wired and fail `403` if you build the request inline; use the file's existing `headers()`/`opts()` helper and prove with/without-token cases. Related: a `get()` lookup that reuses the *public, hidden-filtered* listing cannot find a row it just hid, so a show/hide toggle reports `not_found` after succeeding — the admin read path must include hidden rows.
- **An admin list that is only readable is not "management".** When the owner says a section needs managing *like the old one*, they mean create/edit/delete/reorder/visibility plus a live status per row — not a nicer read-only table. Check what the incumbent admin actually exposes (`grep -oE 'admin-[a-z-]+'` over its bundle, or its route table) before designing, and treat hardcoded registry entries as the defect: if changing a name or port requires a rebuild, the data is in the wrong place. Move it to a store, seed it once from the current listing so the picker is not blank on first boot, and make display order a column rather than array position.
- **Empty-state defects are invisible until the second user arrives.** A directory/directory-style list populated lazily on first visit shows only the owner who opened it — everyone else looks "missing". Seed the list from the account table at startup (idempotent upsert) and verify by searching for a member who has never logged in.
- Verify destination-specific navigation: Documents, Sheets and Slides must open their corresponding tool and preserve a coherent state contract. Multiple links to the same undifferentiated iframe entry do not constitute integrated workflows.
- Prove policy and revision enforcement through the actual HTTP deserialization and apply path: exercise every new mutation while writes are disabled, confirm the request DTO retains the client's revision/digest, then change the file after queueing and require apply-time refusal with the other writer's bytes intact. A disabled UI control or a frontend digest field alone is not a backend boundary.
- Verify each replacement surface through normal navigation on the served main page: its assets must be registered and loaded, its mount called, and the old initializer removed or bypassed so duplicate handlers cannot fire. A synthetic harness that injects module bytes or manually mounts a component proves the component only, not the production integration. Check the real route under its effective CSP, then exercise a representative edit, save and error path.
- Bind agent-running status to a real executor and task lifecycle, not just a fleet slot state transition. Honest unavailable messaging prevents false success but does not complete an owner-requested execution workflow; keep that requirement open until bounded execution, cancellation and policy-preserving tests are implemented.
- Render agent Markdown in conversation surfaces when requested: support common formatting, fenced code and links, and treat model output as untrusted by blocking executable HTML and unsafe URL schemes. Exercise rendered streaming and completed messages in the real UI rather than prompting the agent to avoid Markdown.
- Visual QA is mandatory: screenshots at target breakpoints plus accessibility/responsive checks; a green typecheck is not visual acceptance. Audit visible controls against their actual behavior—decorative handles, boundary-only resizing and text-only editors must not be described as autofill, true insertion or rich-text editing.
- **Every list that can grow is paginated, server-side, before it is shown to anyone.** The owner's standing instruction is "pagination always pagination" — treat an unpaginated list as an unfinished feature, not a v1. This applies to catalogs, audit/log tables, activity feeds, and anything reading a table that an attacker or a busy day can grow. Page the API (`limit`/`offset`, default ~25, **clamped server-side** so a client cannot request `limit=100000`), return `total`/`matched`/`has_more` alongside the rows, and render Previous/Next with a "page N of M · showing X of Y" label. Three defects are near-universal and each is invisible in a diff:
  - **Filter before you slice.** Slicing first and filtering the page in the client means search silently only covers rows already downloaded — the classic pagination bug, and it looks like "search doesn't find things".
  - **"Shown" is `offset + count`, not the last page's total.** Computing it from the page count makes page 1 read "222 shown".
  - **Read paging fields off the object that carries them.** Pulling `total`/`has_more` off a nested summary that never had them silently falls back to the visible row count, so the pager shows "page 1 of 1" while the API is correct — the UI lies and the server gets blamed. Verify by reading the raw response body, which tells you which side is broken.
  Also reset to page 1 whenever a filter or sort changes, and clamp the offset to the result count so a shrinking result set does not strand the viewer on an empty page.
- **A dashboard that reads as "a static info page with things shoved on it" has a composition problem, not a styling problem.** Equal-weight cards stacked top to bottom — hero, four stat boxes, a config panel, six chart cards, two tables, all roughly the same size — is *assembled*, and owners read it back as unfinished no matter how good each card looks. Before restyling anything, decide what the eye hits first, second and third, and group by **intent** (am I healthy / what is my data doing / what do I configure) rather than by the order the panels were built. A dense grid is fine when the grid has structure; uniform cards are not a layout.
- **`opacity` on a bar/gauge *track* also fades its child fill.** A progress bar built as a dimmed track containing a coloured fill renders at that same opacity, so every bar looks empty at 12% and the chart reads as broken data. Colour the track explicitly (`rgba(...)`) and leave `opacity` to text-only elements; then re-screenshot, because the first pass will have looked "correct but sparse" in a way that reads as a data problem.
- **A visual panel may only render what its endpoint returns.** Map every endpoint's values before designing panels, and classify each one as live, designed-empty, or refused. A panel for a capability the backend reports as unavailable renders the server's own refusal sentence — never invented nodes, arrows or charts. Demand a `panel → endpoint → state` table in the worker's report; a panel that cannot name its source invented something.
- Populate a demo through the product's real API (including the approval queue), never with frontend fixtures, and ship a manifest stating what was seeded and how to reset.
- **A theme is a complete design system, not an override layer.** Layering a new kit's colours onto the incumbent stylesheet leaves the old theme's typography, spacing and shadows showing through and reads back as "half-applied". Count the selectors: if the new file redefines N and the base still owns M untouched, that is mixing. Generate the component inventory from the markup and JS (`el("div","cls")`, `className=`, `classList.add`) and fail any theme that misses a single class — do not curate the list by hand, recollection misses a third of it. Every theme must also neutralise `[hidden]`: a component's own `display: grid` outranks the bare attribute, so dialogs paint open on load and Close appears broken.
- **Installing a template means installing its markup and stylesheets, not sampling its palette.** Colours applied to your own class names is a skin — the kit's layout, spacing, component and responsive rules never apply, and the owner will ask for "the actual template". Vendor the kit's CSS and map your existing class names onto its rules rather than rewriting markup. When adding a route for those assets, remember axum allows **one parameter per path segment**: `/x/{id}.css` panics at router construction and takes the whole service down (502), not just that route.
- **Measure what a CSP actually gates before weakening it.** `style-src 'self'` blocks `style=""` attributes and inline `<style>`, but **CSSOM writes are not gated** — `el.style.color = x` and `setAttribute('style', …)` both work. Probe it rather than assume: a component that colours itself through the CSSOM imports unchanged, and only its *delivery* (CDN script, font `@import`, inline blocks) needs replacing with self-hosted files. Compile a CSS framework once to a static sheet instead of shipping its browser JIT; the result is both policy-clean and smaller.
- **Never render authored sample data under a live badge.** If an imported component ships with a transcribed dataset, replace its authoring-time constants with a fetch before first paint, and leave the chart empty on failure — an honest gap beats a fake curve. Preserve `null` as a gap rather than coercing to zero, which would claim an empty server instead of missing data.
- **Stamp "N of M" labels inside the render function, never at module scope.** Module scope runs once before the first fetch resolves and freezes zeros permanently; the panel then reads "0 SERVERS" while the chart beside it is correct.

## Route by need

| Need | Load |
|---|---|
| reference atlas/source selection | `references/modernize-dark-reference-extraction.md` |
| dashboard shell/navigation/cards | `references/mui-console-shell-and-shared-primitives.md` |
| tables/forms/editors/media managers | `references/app-dashboard-flow-and-venary-admin.md` |
| Next/MUI implementation | `references/mui-v6-nextjs-dashboard-scaffold.md` |
| Vite/React/MUI implementation | `references/vite-react-mui-marketing-plus-dashboard.md` |
| live build/swap/stale-cache traps | `references/nextjs-standalone-deploy.md` |
| accessibility/responsive audit | `references/wcag-responsive-console-audit.md` |
| review an existing control-plane dashboard for enterprise readiness | `references/enterprise-dashboard-review.md` |
| visual polish/screenshot loop | `references/visual-qa-and-mock-first-saas-console.md` |
| gate a UI candidate by rendering it (real browser, CSP + overflow + chart-node assertions) | `scripts/render_ui_gate.mjs` |
| visual/telemetry panels (graph, memory, agents, live metrics) | `references/live-telemetry-console-visuals.md` |
| app icon / favicon set, or a mark that must read at 16px | `references/app-icon-and-favicon.md` |
| hand a built UI to someone else as one offline file | `references/single-file-ui-export.md` |
| delegated UI wave | `references/mui-dashboard-premium-polish-pass.md` + `delegating-parallel-builds` |
| multi-theme console, or importing a kit/component under CSP | `references/external-design-system-integration.md` |
| admin CRUD over an existing live database schema | `references/admin-crud-against-live-schema.md` |

Detailed existing references remain available; load only the branch matching the task. For external deployment or protected data, apply the relevant evidence/owner gates separately.

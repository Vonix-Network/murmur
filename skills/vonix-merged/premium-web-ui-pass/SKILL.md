---
name: premium-web-ui-pass
description: Use when a site must look premium, not templated.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: creative
tags:
  - ui
  - design
  - visual-qa
  - delegation
  - accessibility
---

<!-- provenance: hermes-oro:creative/premium-web-ui-pass sha256:a856a648b62328d2; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Premium web UI pass

Use when the deliverable is judged on how it *looks and feels*, not only on whether
it works: a docs site, a landing page, a dashboard, a redesign. The method below is
the one that actually closed the gap on a site that was "correct but basic" —
measured, delegated, re-verified.

## Establish the surface being judged

1. Read the owner's actual URL and compare the served HTML/assets with the proposed candidate before choosing a baseline; an unpublished redesign may not be what the owner is seeing.
2. State whether the assignment changes the public product website, operational application, or documentation. Preserve their separate purposes and existing useful functionality.
3. Preserve the rejected composition and capture its actual desktop/mobile rendering before edits. Keep candidate progress separate from live visibility; a design request alone does not authorize cutover.

## Operational console and app dashboard

A marketing page sells; an operator console is used forty times a day. They fail
differently. When the surface is an authenticated app — dashboard, admin console,
control plane — judge it against these, not against landing-page polish:

- **A console's front-end assets can be embedded in the binary.** If `strings <binary> | grep <css-class>` finds a stylesheet class, the assets are compiled in: editing the files changes nothing until the binary is rebuilt. Check before reporting "the UI did not change", and treat the rebuild as part of the UI task.

- **A settings screen must contain controls, not a status readout.** The failure shape is
ten sections of read-only label/value rows (`Ui.row('Bind', …)`, `Ui.row('Always-on cap', …)`)
with one cosmetic toggle as the most prominent interactive element. That reads as a
diagnostics page. Every value an operator can change should be a real control (select,
toggle, input) bound to a live endpoint and persisted; a genuinely startup-only value must
say so inline — "set by environment, restart required" — rather than being styled
identically to an editable field. **A cosmetic option as the only editable thing is the
tell** that a settings panel was never designed as one.
- **This owner's standing product requirement: many settings with optimised defaults.**
Both halves bind. Instrument every existing behaviour an operator would plausibly tune, and
require the zero-configuration default to be safe and useful on its own. "Optimised" never
means permissive-when-uncertain: an unreadable setting resolves to an error or the
restrictive value, never to a silent loosening.
- **One navigation model.** A persistent sidebar list of N destinations *and* a slide-over
menu with the same N, both always in the DOM, is an undecided layout. Pick one; let the
second become a narrow-viewport fallback.
- **A menu that claims grouping and hardcodes a single label is ungrouped.** Nineteen flat
entries is a settings dump. Group by what the operator is doing — conversation, operate,
configure, occasional — and keep the group labels real.
- **Do not re-render navigation into each panel body.** If every panel's text begins with
the nav, a screen reader hears all N destinations before the panel's own content on every
open. Chrome and content are separate regions.
- **Density variance with identical framing reads as broken.** A panel rendering 294
characters beside one rendering 5,095, in the same shell, makes the sparse one look like a
failure rather than a deliberate empty state. Give sparse surfaces a designed empty state
that says what *will* appear, or merge them into a neighbour.
- **Every entry in the nav is a promise.** A near-empty panel inside a 19-item navigation
degrades the whole product's credibility more than the panel's absence would.

## Convert taste into numbers before delegating

"Make it look premium" is unverifiable, so a worker cannot know when it is done.
Turn it into measurements first, then put the numbers in the brief:

- `document.documentElement.scrollWidth - clientWidth` at 390 / 768 / 1440.
- The x/width of the header inner, the content shell and the sidebar — a header that
  does not share the shell's grid edges is the single most common "looks off" cause.
- Measure width in `ch` for hero ledes and prose columns (66–72ch reads well; 62ch is
  fine — do not "fix" a measure someone only eyeballed).
- Contrast ratios computed with alpha compositing over the real ancestor backgrounds.
- Counts: visible nav links, open nav groups, unlabelled controls.

Hand over the baseline table. A worker that starts from numbers fixes causes; one
that starts from adjectives restyles at random.

## Brief shape that produces design work

- Name every owner-facing dimension explicitly: function, **visual design and
  polish**, copy, performance, accessibility. A worker satisfies what the brief
  says and nothing else.
- Require the review artifact **before** any edit (`docs/UI-REVIEW.md`), with the
  screenshot filenames it relied on. A review written after the fixes is retrofitted
  to them and worthless.
- Require **computed-style numbers**, not impressions, for every claim it makes.
- Give the reference class and say *conventions and feel*, copying no art, names or
  assets.
- Explicitly permit push-back. On a real pass the reviewer refuted two of the
  parent's premises ("hero is 78ch" — it was 62ch; "muted text fails contrast" — it
  was 6.28:1) and the correct response is to accept the refutation, not to force the
  original instruction.
- Require per-item evidence and a VERIFIED / ASSUMED / INCOMPLETE / RISKS split in
  the final report. The INCOMPLETE list is the natural brief for round 2.
- For round 2, **reuse the actual conversation and measurement baseline**. Resume
  with `--resume <SESSION_ID>` only when the selected CLI supports that syntax.
  Raw Chat Completions and Anthropic Messages need explicit conversation-history
  replay; their response IDs are not resumable sessions. Preserve the original
  source-and-image scope unless the owner approves a narrower assignment.

## Product-aware visual implementation packet

Before dispatch, explain what the product **is**, who operates it, which workflows
must remain usable, and which claimed capabilities are still requirements rather
than verified behavior. An autonomous-agent console needs real chat, sessions,
tool activity, approvals, settings and worker/error states; decorative presence
art must support those workflows rather than replace them. Separate the public
marketing page, operational web console, setup flow and native clients so the
worker does not infer that a screenshot of one proves another.

Make the deliverable unambiguous: review-only versus review **and implementation**,
exact editable candidate and file allowlist, protected original assets, screenshots
and source pins, intended design latitude, required interaction tests and final
artifacts. Keep the initial prompt outcome-oriented rather than prescribing every
CSS value; preserve space for a coherent redesign and evidence-backed push-back.

For exact-count visual additions, inventory existing stable IDs first and explicitly
record **additional versus total**. Require materially distinct implemented
renderers, not renamed color presets; preserve old IDs/defaults, then test every
new selection, lifecycle state, persisted restoration, invalid-ID fallback and
reduced-motion behavior. Test persistence by selecting through the real picker,
then navigating and reloading **without a variant query parameter**; a URL override
can otherwise conceal a broken storage restore. For canvas renderers, check painted
pixels and renderer-error/fallback logs as well as the reported selection; a status
getter can name a design whose draw function failed. Provide a deliberate
keyboard/touch-accessible selector;
do not reintroduce accidental swipe or digit-key theme changes when the owner has
rejected them. Capture rendered contact-sheet evidence without turning the main
product into a gallery.

Check that the worker's actual browser tools can exercise this acceptance matrix
before launch. A generic desktop/mobile screenshot helper cannot by itself prove
all variants, keyboard focus or reload persistence. Keep the before-edit critique,
implemented candidate and independent verification as distinct artifacts; none is
a substitute for another.

## Rules that measurably raise perceived quality

1. **Accent means interactive.** Links, primary buttons, active nav. Inline code,
   metadata chips and decorative marks must not share the accent, or the eye cannot
   tell what is clickable.
2. **Lock the header to the shell.** Same max-width, same padding, brand left edge on
   the sidebar's left edge. Measure both boxes; do not trust the screenshot.
3. **Scroll-triggered sections are the density device, not decoration.** When the owner
   asks for a page that "animates in with the screen like a gaming site", the mechanism is
   one `IntersectionObserver` on a `.band` class applied to every content `<section>`, not a
   per-element fade. Observe each band at `threshold: .08` with `rootMargin: '0px 0px -60px 0px'`,
   add `.in` on first intersection, `unobserve` after, and stagger children by setting a
   `--d` delay from their index. Verify by counting: at page top few or no bands are
   revealed; scrolling a fraction reveals more. A reveal that fires everything at load, or
   that reports `revealed === total` immediately, is not an entrance.
4. **Tighten the section rhythm before touching any other spacing.** Essay-feel comes from
   one value: `padding: clamp(88px, 11vw, 140px)` per section. Halve it to
   `clamp(44px, 5.2vw, 64px)`, add a small `padding-top` between adjacent sections so boards
   stack rather than float, and rebuild the frame. Do not "polish" the rest of the spacing
   while this number stands.
5. **Section headings above ~2rem are what make a page read as an essay.** Cap section `h2`
   at `clamp(1.5rem, 2.5vw, 2rem)` and reserve the large display type for the hero and the
   closing CTA, which are full-bleed moments rather than panels. Shrinking headings is the
   single highest-leverage fix for "the headers are bad".
3. **Sidebar collapses to the active group.** Group head = link + separate chevron
   button + count. Hide closed lists only under `html.js` so no-JavaScript readers
   keep every link.
4. **Micro labels are wayfinding, not decoration.** ≥12px, real weight step, one
   colour; letterspacing alone at 11px reads as disabled text.
5. **Card metadata lives in the card header**, not pushed to the bottom with
   `margin-top:auto` — that produces a dead zone in every short card in the row.
6. **Demote secondary counts** to a separate line under the section heading instead
   of sharing the heading's row.
7. **Disclosures need a control look**: dot or icon + label + chevron, not a bare
   word in a bordered box.
8. **Long tables**: sticky `thead th` inside the scroll wrapper, a container border +
   radius so the table reads as one block, and a deliberate column ratio (identifier
   columns narrow, prose column wide). Never `nowrap` on prose cells.
9. **Mobile**: drop the search label and keep the icon, ≥44px targets, drawer as a
   dialog with scrim + Esc + outside-click, and measurement — not a screenshot — to
   prove nothing overflows.
10. **Motion**: use 120–220ms for small control feedback; give cinematic reveals distance-appropriate pacing rather than forcing every scene into a microinteraction duration. Under `prefers-reduced-motion`, remove movement and expose all content and controls immediately.

## Direction: credible chrome, expressive surface

A site can be visually ambitious and still read as a game skin or an AI mockup. The split
that satisfies both "make it premium" and "rebuild from this loud reference":

- **Chrome stays quiet, the landing carries the style.** Nav, tables, forms, settings and
  dashboards use the body face, sentence case, one accent, flat controls. The hero and
  marketing sections may use the display face, gradients and motion.
- **A display face on 10–13px UI is what reads as "gamified".** Restrict it to headings
  ≥22px; set nav, buttons, chips and badges in the body face at 13–14px with zero
  tracking. Wide-tracked uppercase labels are the second tell.
- **Keep the game features, delete the scoreboard language.** A skin viewer, quest book or
  achievements panel is content; `Lv ∞` chips, emoji icons and neon outer glows are the
  costume. Cut the costume first.
- **Use an override stylesheet for bounded polish**, imported after tokens/components. When the owner rejects the composition, redesign hierarchy, scene order and product framing while preserving functionality; a color override or new hero above the old template is not a composition redesign.

Reference-theme adoption (reading the reference's fonts/palette/motion stack, swapping GSAP
and Swiper for CSS, the de-gamify checklist, evidence-bearing sections) is in
`references/reference-theme-adoption.md`.

## Direction: compact boxed panels (comic-panel density)

This owner judges marketing pages by **density and framing**, not by airiness. The rejection
note is usually "the spaces are bad, same with the headers" and the reference they send is
a boxed, tight, panel-per-section layout. Do not answer that with another whitespace pass —
measure the reference and rebuild the frame.

Measure the reference's computed styles before designing; adjectives from a screenshot
converge on whatever you already had. The measured values for the boxed/gaming reference
class this owner sends, the essay-vs-density numeric tells, the per-section word budget, the
three headline grammars, and the scroll-entrance observer recipe are all in
`references/section-composition-and-rhythm.md` — load it when the note is about density,
spacing, headers or "reads like an essay".

**Gradient headline text is a genre tell and this owner rejects it.** Colour interpolation
across a heading (`background-clip: text` with a two-hue gradient) is the single most
reliable marker of a template SaaS deck; it appears in rejected drafts and in none of the
references this owner approves. Use solid colour, and let weight, case and tracking carry
the hierarchy.

**"Compact" is a per-surface decision, not a global one.** An operator console wants
density and small controls; a marketing page wants boxed panels and tight rhythm. Both are
"compact" and neither is the cinematic reveal below — pick from the owner's most recent
direction, which overrides an older stylistic preference when the two conflict.

## Cinematic product-reveal direction

For product-launch pages, this owner has also asked for a sleek, ambient Apple/MacBook-reveal reference class over a generic SaaS feature-card wall. Translate that into a coherent direction before dispatch: stage the actual product as the hero, build one continuous reveal rather than unrelated entrance fades, keep engineering detail in documentation, derive platform availability from real artifact metadata, use `ui-motion-flow` for continuous-scroll mechanics, and review settled initial/middle/final scenes at desktop and mobile sizes plus reduced-motion and no-JavaScript behaviour. Transform counts alone do not prove the desired composition.

## Every section must earn its space

A section that restates the section below it is worse than no section: it reads as filler
and it pushes the real content down. Ask, per section, what a visitor learns or does here
that they cannot get above.

- **Template filler is not content.** FPS / 4K / "100+ hours" / lorem bios / a three-card
  value prop above a list showing the same thing all get cut, not restyled.
- **Prefer data the product owns**: live status from its own API, released artefacts read
  from the registry (real tags, download counts, loader chips), the in-product assistant,
  or proof of a property competitors cannot claim.
- **When you cut a section, keep its one useful sentence** as the lede of the neighbouring
  section, where it sits next to the evidence instead of floating in a card.
- **Order by user intent**: the action (pick a world / start / buy) precedes the
  engineering story. Re-check the section order after every insertion.

## When to build it yourself instead of dispatching

Delegate design *work* when the brief can carry numbers and a worker can be verified
against measurements. **Build visual craft inline** when the owner says "do these
yourself," or when the deliverable is a novel visual (a 3D renderer, a generative
canvas, a motion system) that has no numeric acceptance test to hand a worker. The
tell is that the brief would have to describe the *look* rather than a property — at
which point a worker either paraphrases the instruction back or ships something you
then rewrite, and you have paid a full agent tree for a draft.

This is a routing decision, not a claim that workers cannot do UI: measurement-driven
polish (spacing, contrast, density, nav structure) delegates well and should. Novel
rendering should not.

## 3D visualizers (galaxy, knowledge graph, force field)

When the owner sends a reference of a glowing 3D node galaxy, they mean projected 3D
depth — not a flat graph with a vignette. Build it canvas-2D-first with a cached glow
sprite composited by `'lighter'`, a yaw/pitch focal camera with a clamped minimum
depth, and painter's-algorithm depth sorting; keep the layout deterministic by hashing
the node id so the scene does not reshuffle between reloads. **Prove it is live 3D, not
a still:** drive an orbit gesture and compare the two screenshots by hash — identical
hashes mean nothing moved — and assert painted pixel ink, because a canvas with zero
painted pixels passes every DOM check.

The camera maths, spiral layout, sprite cache, two-pass glow, key map, reduced-motion
handling and the exact verification probe are in `references/depth-visualizers.md`.

## Component detail is a craft bar, not a feature list

When this owner sends a detailed UI specification "for reference on how detailed I
want the components", treat it as the **craft bar** for every component you build
next — not a literal spec to clone, and not permission to keep shipping stack-of-cards
layouts.

The tells that separate a spec-grade component from a first-pass one, all measurable:

- **Hairlines, not gaps.** `1px solid var(--border-subtle)` between rows and around
groups; a KPI row is a grid with `gap: 1px` on a border-coloured background, so the
dividers are the grid itself. Wide floating margins with nested cards read as a mock.
- **Tabular numerics everywhere a number can change.** Every timestamp, duration,
count, ID and percentage gets `font-variant-numeric: tabular-nums` and the mono face.
Proportional digits make columns jitter and are the fastest visual tell of a
non-professional console.
- **Controls are 30–32px with 6px radii.** Pill-shaped (`9999px`) primary controls are
the template-SaaS marker this owner rejects; badges alone may be rounded.
- **A strip beats a loose row of chips.** Summary metrics become one hairline strip with
vertical dividers between zones — left: 3–4 core metrics; right: the breakdown pills,
colour-coded to the same palette the chart uses.
- **Fill the horizontal dead space with data.** A two-column list inside a wide card
leaves an empty middle third. Add the missing visual column — a proportional timeline
track per row, a sparkline, a status bar — rather than stretching the two columns.
- **Filters are one compact bar,** each input `32px` high with an inline prefix label
inside the control. Giant stacked label-above-input forms are the pre-spec shape.
- **Every view opens with a header strip:** title + count badge left, search/filter/primary
action right.

If you cannot name the numeric value a component is displaying, it is decoration — cut
it rather than enlarge it.

## Verification gates (run them yourself)

```text
build clean → every route 200 → 0 broken internal links →
scrollWidth == clientWidth at 390/1440 → element border boxes also inside the viewport →
contrast computed (composited) for body, muted, chip, breadcrumb, nav →
Tab walk reaches every control with a visible outline → ⌘K/Esc work →
drawer opens, scrim closes, Esc closes → no-JavaScript pass keeps nav + article →
print media emulation hides chrome and prints link URLs → screenshots opened
```

**Never measure `:focus-visible` with a programmatic `.focus()` call.** `el.focus()` from
script does not set the focus-visible heuristic, so `getComputedStyle` returns
`outline-style: none` on a page whose keyboard focus rings work perfectly. Reporting that
as "no visible focus" is a false accessibility defect against a correct page — the mirror
image of the false-negative this section already warns about, and just as costly because
the owner may act on it.

Measure focus rings only with **real key events**, then read the computed style of
`document.activeElement` after each press:

```python
w.call('Input.dispatchKeyEvent', {'type':'keyDown','key':'Tab','code':'Tab',
        'windowsVirtualKeyCode':9,'nativeVirtualKeyCode':9})
w.call('Input.dispatchKeyEvent', {'type':'keyUp','key':'Tab','code':'Tab',
        'windowsVirtualKeyCode':9,'nativeVirtualKeyCode':9})
```

Then require a non-`none` `outline-style` on each stop. Keyboard-focus reachability and
focus-ring visibility are two separate claims and each needs its own evidence.

**Budget the Tab walk at `2 × focusable + 16` presses, not `focusable + 8`.**
Focus can reset to the document mid-cycle, so a full pass needs more presses than
there are controls. A budget of `focusable + 8` reports a phantom miss on the last
control — typically the final footer link — and it reproduces every run, which makes
it look exactly like a real accessibility bug in the page.

Before touching the page, prove which side is wrong: enumerate the focusable
controls, walk with a generous press budget in a separate script, and diff the sets.
If the wide-budget walk reaches every control, the harness is under-iterating and
the page is fine. Only then fix the budget. "A control is unreachable" is a claim
about the page; check it with an independent walk before editing markup.

The same discipline applies to a test runner reporting a stable non-zero failure
count: two concurrent `cargo test`-style runs contend on the build lock and the
parsed summary picks up a partial suite. Re-run sequentially and compare before
believing a regression that contradicts an earlier clean run.

`body { overflow-x: hidden }` hides real overflow: page-level `scrollWidth` can be
clean while a table or a long token spills. Measure element boxes too.

## Pitfalls

- **Prove native key injection before diagnosing a keyboard defect.** In a CDP
  driver, call `Input.dispatchKeyEvent` for both `keyDown` and `keyUp`, supplying
  `windowsVirtualKeyCode` and `nativeVirtualKeyCode`: Enter `13`, Tab `9`, Escape
  `27`. Include `text:'\r'` and `unmodifiedText:'\r'` on Enter's keyDown only.
  Focus a temporary button with a click counter, press Enter and require exactly
  one activation, then remove the fixture. A `key`/`code` pair alone can dispatch
  JavaScript events without triggering the browser's native button activation;
  verify the harness before changing the product.
- **A headless `--window-size=390,844` screenshot without a forced device scale can
  lie** — a 4px sliver where the header button should be. Trust CDP
  `Emulation.setDeviceMetricsOverride` (deviceScaleFactor 1) numbers, and capture the
  screenshot from the same CDP session.
- **`backdrop-filter` makes an element the containing block for `position: fixed`.**
  A "full-screen" overlay rendered inside a blurred header anchors to the 56px bar and
  centres off-screen (measured `top: -293px`). Portal overlays to `document.body`; also
  centre with flex + `overflow:auto` and cap the panel height, so a short window scrolls
  the panel body instead of pushing the frame out of view.
- **An opaque full-viewport backdrop paints over static content.** A decorative
  `position:fixed; inset:0; z-index:0` art layer sits above later non-positioned siblings;
  the DOM, accessibility tree and hit-tests all look right while cards render blank. Give
  the backdrop `z-index:-1` and the app shell `isolation:isolate` (or
  `position:relative; z-index:1`).
- **A full-width scrim over hero artwork erases the artwork.** Left-to-right darkening at
  0.9 alpha across the whole canvas produces a black rectangle that reads as a missing
  image. Use a radial scrim behind the copy only, keep the art side clear, and prove it by
  hiding the scrim and re-capturing.
- **A hardcoded content array silently drops live items.** Three curated worlds against an
  API returning four means the fourth can never render, and neither can anything added
  later. Derive the list from the API, merge curated metadata by id, give unknown items a
  generated fallback, and hide the fields you do not have (no empty address box, no dead
  "CurseForge" link) instead of rendering blank controls.
- **A fallback branch referencing an unimported component unmounts the whole tree.**
  Clicking the generated-art item blanked every card and even the thumbnail strip, with no
  error visible in the DOM. Walk every item in a data-driven list, not just the first.
- **A vision review invents defects.** "No active nav state", "no scroll-spy" and
  "header misaligned" were all false on a build that measured 1 active TOC item,
  1 active nav link and identical header/shell boxes. Re-measure before chasing a
  screenshot claim; record the measurement either way.
- **A section-cropped screenshot omits the sticky header.** Reviewing a crop and
  concluding "no navigation, no framing" is a review artifact, not a finding.
  Capture one true viewport shot including chrome before judging framing.
- **Inline body links still need a 24px target.** WCAG 2.2 SC 2.5.8 applies to a
  link inside a paragraph, and a natural text link is only ~21px tall. A target-size
  check that scans `a, button, summary` will catch it; give inline links
  `display:inline-block; min-height:24px`.
- **A display face is not automatically the headline face.** A reference's condensed
  display font is often only the wordmark and decorative numerals while the running
  headline is a heavy normal-width grotesque. Assigning the display face to `h1`
  forces cramped leading and colliding lines. Measure each tier's family, size,
  weight and line-height separately.
- **An odd item count in a 2-column grid leaves a hole.** Thirteen panels in two
  columns strands the last one beside an empty cell. Let the final odd row span the
  full grid rather than shipping the gap.
- **`margin-top:auto` on a card footer plus `display:block` on the card** silently
  never runs — the layout you designed and the layout that ships differ.
- **A hover-to-expand sidebar fights click-to-toggle.** A closed group that opens on
  hover cannot be closed to look closed. Use the chevron.
- **Screenshots over ~1400px tall time out the vision call.** Capture the viewport
  scrolled to the section instead of the whole page.
- **A shipped page and any one-file export of it diverge the moment either is edited.**
  Inlining a UI copies every module, so a defect fixed in the source assets survives in
  the export, and an export polished by an external agent returns without the fixes the
  source gained since. Before adopting or re-shipping an export, inventory it (external
  refs, modules it defines, whether data is embedded or fetched), then re-apply the known
  fixes and re-verify in a browser. Keep the modular assets authoritative; treat the
  returned file as a design surface to port from, not a new source of truth. The
  build/verify/adopt procedure lives in the `hermes-rust-port-maintenance` skill,
  under its single-file UI export reference.
- **A CDP device emulation followed by a screenshot in a long-lived browser session
  can hang.** Use a fresh session for capture, or take the numbers from JS and the
  picture from the CLI renderer.

## Reference models

Study, do not copy: well-built documentation shells converge on the same shape —
three columns (rail · article · on-this-page), tokens for every visual value, a
collapsible tree that shows only where you are, breadcrumbs above the title, page
actions that offer the page as Markdown to an assistant. `modern-wiki-architecture`
carries the measured detail of three such sites.

## References

- `references/section-composition-and-rhythm.md` — measured boxed/gaming reference, the four numeric tells of an essay-shaped page, per-section word budget, the three headline grammars a shipped product page uses, section tone alternation, and the scroll-entrance `IntersectionObserver` recipe with its count-based verification.
- `references/reference-theme-adoption.md` — reading a reference's fonts/palette/motion stack, swapping heavy libraries for CSS, the de-gamify checklist, evidence-bearing sections.
- `references/depth-visualizers.md` — hand-written 3D galaxy / node-graph renderer: yaw-pitch focal camera with depth clamp, FNV-1a deterministic spiral layout, cached radial-gradient glow sprites, painter's-algorithm passes, key map, and the drag-then-hash probe that proves a live scene.

For the *truth* side of a marketing page — claim auditing, the allowed-facts list, comparison-matrix evidence rules, readiness framing — that lives in `marketing-ui-candidate-gates`, not here. This skill owns how the page looks and moves; that one owns whether its claims survive inspection.

Study, do not copy: well-built documentation shells converge on the same shape —
three columns (rail · article · on-this-page), tokens for every visual value, a
collapsible tree that shows only where you are, breadcrumbs above the title, page
actions that offer the page as Markdown to an assistant. `modern-wiki-architecture`
carries the measured detail of three such sites.

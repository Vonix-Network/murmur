# Chart and console visual polish

Depth for unifying a console's visual language and for the class of chart defects that
make a working chart *look* broken. Every rule here was found by rendering the page and
measuring it, not by reading the CSS.

## Unifying a console onto one design system

When the owner says one surface looks right and "the rest looks horrible", the cause is
almost always two design systems in one document, not a bad palette. Diagnose then unify:

1. **Name the reference surface and extract its tokens from the DOM, not from prose.**
   Read the computed style of the surface the owner likes — `background-color`,
   `border`, `border-radius`, `box-shadow`, `font-size`, `font-weight`,
   `letter-spacing`, `text-transform`, `font-family` — and write those values *down as
   the token set*. "Clean and professional" is not a spec; `1px solid #e6e9ee`,
   `14px radius`, `box-shadow: none`, `11px / 600 / 0.04em uppercase` is.
2. **Diff the other surfaces against that token set.** Typical mismatches: 24px pill
   radii next to 14px cards, a decorative gradient orb on one card and flat white on the
   next, 800-weight headlines next to 600-weight labels, a saturated accent fill where
   the reference uses a 2px accent rule.
3. **Replace the token block, then the components.** Changing `:root` alone leaves
   every literal outside it behind. Grep the stylesheet for colour and radius literals
   outside `:root` and migrate them.
4. **Match the typeface, not just the sizes.** A display face on the chrome and the
   reference surface's face inside one card reads as two products however the sizes
   agree. Self-host both faces (a CSP `default-src 'self'` silently drops a font CDN link
   and falls back to system type).
5. **Keep one label treatment across every tile and table head.** Pick the reference's
   micro-label spec and put it in a token (`--label-size`, `--label-weight`,
   `--label-track`) so a future surface cannot invent a fourth variant.
6. **Flatten in the same order the eye reads.** Card surface → border weight → radius →
   shadow. A `box-shadow` on a card beside a flat card is more visible than a colour
   difference.

## A theme rule on a class that appears in no template does nothing

**The single highest-cost mistake in this class.** A stylesheet "themed the sidebar" by
styling `.admin-rail` / `.admin-tab` while the markup used `.sidebar-wrapper` /
`.sidebar-menu-link`. Inline, the rules were perfect; on screen, a vendored
`spark/main.css` kept winning and the rail kept its old look through every attempt.

- **Before believing a stylesheet change applies, confirm the selector exists in the
  markup.** `grep -o 'class="[^"]*"' <template>` and intersect with the selectors you
  wrote. A selector in no template is dead weight that reads as an applied change in
  review.
- **A component-coverage checker does not catch this.** A gate that asserts "every
  inventory class has a rule somewhere in the theme" passes while the *real* rules live
  in a vendored sheet loaded earlier. Coverage proves nothing about which sheet wins.
- **Load order decides same-specificity conflicts.** The theme must come *after* the
  vendored base sheet in `<head>`. Verify the order in the served HTML, not in the
  source you edited.
- **Two variable namespaces can coexist safely, and they look like a collision.**
  `--brand-*` in the vendored sheet and `--ink` / `--page` in the theme do not fight.
  Check the actual names before concluding there is a conflict.

## Classes drawn by JS with no CSS rule render invisible

`admin.js` built the growth chart with `svgEl("path", { class: "line" })`,
`{ class: "area" }` and `{ class: "dot" }`. No rule anywhere styled those three classes.
SVG `stroke` defaults to `none` and `fill` of an unset path is black-but-zero-area, so
the line rendered **invisible** — the card read as an empty chart with a stray bar and
was reported to the owner as broken.

- **Enumerate every class a renderer assigns** (`grep -oE 'class: "[a-z-]+"' | sort -u`)
  and confirm each has a rule. A class invented in JS is invisible to a scan of the
  templates.
- **Give every generated SVG shape an explicit `fill`/`stroke`.** Never rely on SVG
  defaults for a series, area, or marker.
- **Prefer `vector-effect: non-scaling-stroke`** on a path inside a `viewBox` with
  `preserveAspectRatio: none`, or the stroke thins and thickens with the container.
- **Replace hardcoded colours in the renderer with the theme accent** — a `#465fff`
  gradient hardcoded in JS survives a token migration and is the one blue element on a
  green-themed page.

## A screenshot can make a working chart look blank

A viewport-height capture cut the chart off: the plot began **11px below the fold**. Two
reviews of one image disagreed — one called it "a blank white box, blocker", the other
described four plotted lines — and both were describing the same broken capture.

- **Never report a blank chart from a viewport screenshot.** Probe the live DOM first:
  count the shapes (`document.querySelectorAll('#mount svg path').length`), read the
  mount's `getBoundingClientRect()` against `innerHeight`, and measure a path's
  `getTotalLength()`. Non-zero geometry means it renders.
- **Capture the chart by clipping to its own box**, not by scrolling and hoping. Read the
  SVG's rect and pass an explicit `clip` with `captureBeyondViewport: true`.
- **Two reviewer descriptions of one image that disagree are evidence the capture is bad,
  not that one reviewer is wrong.** Resolve with a measurement before relaying either
  verdict to the owner.

## Chart defect checklist

Each of these produced a chart that was technically correct and visibly wrong.

### Axis ceiling should fit the data

Rounding a max to the next power of ten (`11 → 20`) compressed every line into the bottom
half and left the upper half empty. Round up to a step chosen from a candidate ladder
(`1, 2, 2.5, 5, 10, 15, 20, 25 …`) with ~12% headroom above the true max, so the peak has
room for its callout without wasting half the plot.

### Duplicate tick labels over a narrow range

Four evenly spaced ticks across a `307…308` range, each rounded to an integer to label,
produced `308 308 308 307 307`. **Suppress a repeat label** — still draw the gridline,
skip the text when `label === previousLabel`.

### Annotations need collision detection

Peak callouts placed at a fixed vertical offset from each point produced overlapping
pills and crossed leader lines wherever two series peaked near each other. Lay them out
with a settled-rectangle list:

1. Compute the ideal slot.
2. If it collides, try alternating horizontal nudges (`±w/2`, `±w`), clamped to the plot.
3. If still colliding, step vertically up to ~5 rows.
4. If it still collides, **drop the pill** rather than draw an unreadable overlap.

An unlabelled peak is better than two illegible ones.

### Initials used as a legend read as clipped text

Rendering `name.slice(0, 2).toUpperCase()` as a chip produced `TE` and `LI`, which an
owner reasonably reported as truncated text. **Use a colour dot, or the full short name** —
never a two-letter abbreviation nobody defined.

### One entity, three names on one screen

A palette table held `HTTY Dragon` while the series carried `HowToTrainYourDragon` and a
KPI badge derived `HTTP Dragon`. **Derive one short label per entity and use it in the
legend, the callouts, and the chips.** If two surfaces can name the same server
differently, they will.

### A tile count that does not divide the grid orphans a tile

Six KPI tiles in a `repeat(auto-fit, minmax(190px, 1fr))` grid laid out five-then-one;
the orphan stepped out of line and read as a layout bug. **Count the tiles and pick an
explicit column count that divides them** (6 → 3-up, with 2-up and 1-up breakpoints),
rather than trusting auto-fit with an arbitrary minimum.

### Type below ~10px is a legibility defect

Two inherited `9px` / `9.5px` styles were the smallest text on the page. Raise the floor
to **10px** and verify with a measurement: walk the rendered nodes, take
`parseFloat(getComputedStyle(el).fontSize)` on any element with non-empty text, and report
the minimum.

## Two different numbers on one screen must say they measure different things

The hero summed a **live status ping**; the chart's "Current Load" is the **newest
recorded bucket**, which lags by up to one bucket interval. Both correct, both visible,
12 vs 10 — and it reads as a bug.

Do not reconcile them to agree; they are different measurements. **Label the measurement,
not the number**: `LIVE NOW` / `PLAYERS NOW` for the live ping, and keep the chart's
staleness-aware `Current Load` / `Last recorded` treatment. Add a `title` naming the
source. A reader who can see which clock each number is on stops seeing a contradiction.

## Verify the whole surface set, not the page you were looking at

"Fix every UI surface" is a countable coverage task.

1. **Drive the real navigation control.** Setting `location.hash` and waiting does not
   necessarily switch panes — the audit reported `pane-overview` for all 22 tabs. Click
   the tab element (`a[data-tab="…"].click()`) and assert the *active pane id changed*.
   A per-tab report that never changes is measuring the nav, not the tabs.
2. **Per tab, assert:** the expected pane is active, horizontal overflow is zero
   (including nested elements, excluding intentionally scrollable ancestors), no
   `[hidden]` element is visibly rendered, and the text contains no `undefined`, `NaN`,
   or `[object Object]`.
3. **A short pane is not necessarily a broken pane.** 63 characters can be a designed
   empty state ("No reports in this view."). Read the text and the screenshot before
   calling it a defect; then say which panes are genuinely empty versus unfetched.
4. **Run the viewport sweep last** — 1440 / 2560 / 768 / 390 — and count console errors.

## Temporary authenticated accounts for capture

Rendering an auth-gated console needs a session. Create a throwaway, promote it, capture,
then delete it **and** its sessions, and read the counts back:

- Require the row count to return to its pre-capture value and the orphan-session count
  to be zero.
- Write the cleanup as its own read-only verification pass so the proof does not depend
  on the deleting script's own output.
- Say in the report that a temporary account existed and that it was removed; a role
  count that quietly includes a stale admin is a real finding.

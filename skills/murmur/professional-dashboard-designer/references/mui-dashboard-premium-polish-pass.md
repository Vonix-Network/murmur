# MUI v6 dashboard "premium polish" pass — reusable techniques

Captured polishing the Tectonic Agents customer dashboard (Next.js App Router +
MUI v6 + MUI X) to production quality across login / signup / pricing / overview /
activity. Builds on `mui-v6-nextjs-dashboard-scaffold.md` (the initial scaffold of
this same app). These are the durable techniques that a future polish pass on any
MUI dashboard benefits from.

## Pricing-card row alignment: use FIXED heights, not minHeight
When four plan cards must have title / price / cap-line / description / divider /
feature-list / CTA all landing on the same baseline across columns, `minHeight`
is NOT enough. `minHeight` only sets a floor — a card whose content wraps to more
lines than the floor grows taller and shifts every row below it (the divider and
feature list drift down ~20px = one line).

Fix that actually holds:
- Give each variable-content region a **fixed `height`** (not `minHeight`), sized
  to fit the tallest instance across all cards: e.g. price+sub+cap block `height:84`,
  description block `height:60`.
- Add `noWrap` (or a line clamp) to any single-line metadata line (the cap line)
  so a longer string can never wrap and push the divider down.
- Anchor the CTA to the card bottom with the card as `display:flex; flexDirection:column`
  and the feature `Stack` as `flexGrow:1`.
Verify objectively, not by eye: read `getBoundingClientRect().top` of each card's
`<hr>` and CTA `<button>` via `browser_console` — all dividers should share one Y,
all CTAs another. Vision/screenshot heuristics repeatedly mis-judged 20px drift;
the DOM measurement is the source of truth.

## Consistent metadata slot across tiers
Every plan card should carry the SAME semantic line under the price even when the
value differs in kind. A BYOK/platform tier has no action cap, but still gets a
cap-style line ("No action cap · BYOK") so the slot is visually uniform. Reserve
the top-right badge exclusively for the single "Most popular" tier — do not put
generic tags there on other cards.

## Dependency-free SVG charts (keep the "green build, no backend" bar)
Do NOT add `@mui/x-charts` just for a usage sparkline/area chart if it isn't already
a dependency — adding it risks the green-build guarantee. Hand-build a pure-SVG
area chart in a `'use client'` component: fixed viewBox `W×H`, padding object,
`x(i)`/`y(v)` scale helpers, a `linearGradient` fill + stroke, 4-5 gridlines, and a
pointer-tracking tooltip driven by `onMouseMove` → nearest index. Responsive via
`viewBox` + `preserveAspectRatio="xMidYMid meet"` and `width="100%"`. Renders
identically at build time and on the client; zero new deps.

## Hand-built SVG half-circle GAUGE — geometry, id, and containment gotchas
Nickelfox's action-cap "gauge" is a semicircular arc with an amber fill over a dark
track. Hand-rolling it (no chart dep) is easy to get subtly wrong. The three traps
that cost real time on the Tectonic gauge:

1. **Arc sweep-flag direction.** For a gauge that sweeps left → over the top → right,
   compute endpoints with `angle = π·(1-t)`, `x = CX + R·cos(angle)`,
   `y = CY - R·sin(angle)` (y-up via minus). The SVG arc command MUST use
   **large-arc-flag = 0** (a gauge never spans >180°) and **sweep-flag = 0** (over the
   TOP is counter-clockwise in SVG's y-down space). Using sweep-flag = 1 draws the arc
   the long way round the BOTTOM, which reads as a "fragmented / broken / overflowing"
   arc — exactly the symptom that looks like a rendering bug but is a flag bug.
   Known-good path for a 62% fill on R=96, CX=120, CY=130:
   track `M 24 130 A 96 96 0 0 0 216 130`, value `M 24 130 A 96 96 0 0 0 155.9 40.97`.
2. **`useId()` output contains `:` (e.g. `:r7:`)** which is legal in an SVG `id` but
   brittle inside `url(#…)` gradient references across renderers. Sanitize:
   `const gid = React.useId().replace(/[^a-zA-Z0-9]/g, '')` before building
   `id={`grad-${gid}`}` / `stroke={`url(#grad-${gid})`}`.
3. **Containment.** Don't set `style={{ overflow: 'visible' }}` on the `<svg>` — with a
   rounded `strokeLinecap` the caps extend ~STROKE/2 beyond the geometric endpoints, so
   size the viewBox to include that margin (arc bbox with stroke must fit inside
   `0 0 W H`) and the stroke stays inside the box. Give the gauge a track color that is
   visibly lighter than the card bg (e.g. `#2E3644` on obsidian) or the unfilled portion
   vanishes and only the amber "hook" reads.

**Prove correctness before believing a "it's broken" verdict** (see next section) — for a
gauge, dump the two `<path d>` attributes and compare the amber endpoint to the expected
fill fraction; you can also compute the arc's min/max x/y in a throwaway node script to
confirm it fits the viewBox.

## The vision model gives FALSE "malformed / overflow" verdicts on small SVG — trust the DOM
Recurring, expensive trap: `vision_analyze` / `browser_vision` repeatedly reported a
correctly-rendered 62% gauge as "fragmented, lopsided, hook-shaped, overflowing the card,"
across multiple rebuilds. Every one of those verdicts was WRONG. What actually settled it:
- **`getBoundingClientRect` on the SVG vs its `.closest('.MuiPaper-root')` card** proved
  full containment (svg.top ≥ card.top, svg.bottom ≤ card.bottom, etc.).
- **Reading the raw `<path d>` strings** proved the arc geometry was a clean semicircle.
- **Rendering the byte-identical SVG standalone** (write the exact markup to a `.svg`,
  `convert`/`rsvg-convert` to PNG, view it) rendered perfectly.
Rule: for small/precise SVG (gauges, sparklines, badges), the aux vision model is
UNRELIABLE and will invent defects — a partial-fill arc genuinely looks like a "hook."
Do not chase vision-reported SVG defects with more rebuilds. Get ground truth from
`getBoundingClientRect` + the actual path `d` + a standalone render, and only act on a
defect the DOM/geometry confirms. (This is the same "DOM is source of truth" lesson as the
20px card-drift case — it applies doubly to sub-100px SVG elements.)
Reliable ground-truth probe (mcp playwright has a stable `evaluate`, unlike the primary
`browser_console` which can trip the web-storage/navigation guard):
`page.evaluate(() => { const svg=document.querySelector('svg[aria-label*="…"]');
const c=svg.closest('.MuiPaper-root'); const s=svg.getBoundingClientRect(), b=c.getBoundingClientRect();
return {contained: s.top>=b.top-1 && s.bottom<=b.bottom+1 && s.left>=b.left-1 && s.right<=b.right+1,
paths:[...svg.querySelectorAll('path')].map(p=>p.getAttribute('d'))}; })`

## Pastel-tinted KPI icon chips (Nickelfox stat-card language)
Nickelfox KPI cards lead with a rounded pastel icon chip (top-left), then big value,
muted label, colored delta. Implement with a per-KPI `tone` prop mapping to a color, chip
bg `alpha(tone, 0.16)` (0.12 is too dark on obsidian — the chip disappears), chip fg =
solid tone, ~12px chip radius inside a ~16px card. Keep the brand accent (amber) as the
hero KPI's tone and use muted blue/violet/green for the others so the row reads multi-hue
like the demo without leaving the palette.

## Shared DataGrid / list styling — factor it once
Every `/app/*` list page should pull ONE exported `dataGridSx` object (borderless, muted
gray headers, thin `HAIRLINE` row dividers, roomy `minHeight` rows, brand-alpha row hover,
and an amber-filled active pagination page via `.MuiPaginationItem-root.Mui-selected`) plus
a `PillSearch` (rounded 999 TextField with a leading magnifier, ≥44px) and an `InitialAvatar`
(deterministic pastel-tone circular initials keyed off a hashed name). Spread `dataGridSx`
into each DataGrid's `sx` so header/divider/hover/pagination styling never drifts per page.

## Auth pages: MUI floating labels already satisfy "persistent floating label"
MUI outlined `TextField` animates its label up to the notch on focus/fill and keeps
it there — that IS the persistent floating-label pattern (label never vanishes on
focus the way a placeholder does). Do not fight it or hand-roll one. Add amber focus
rings via theme `MuiOutlinedInput` overrides (`&.Mui-focused` border + `box-shadow`
ring), inline validation with `error`/`helperText`, a show/hide password
`InputAdornment` IconButton (≥44px), and a password-strength `LinearProgress`.

## `next start` serves a STALE build after a rebuild — the silent trap
`next start` serves the `.next` snapshot from when THAT server process started. If
you rebuild while an older `next start` is still running (or a leftover one holds
the port), your browser keeps showing the OLD UI and you'll chase phantom "fix
didn't land" ghosts. Symptoms: `curl .../page | grep <new-string>` returns the OLD
string; a `next-server` PID predates your latest `next build`.
Protocol after every rebuild you intend to verify in-browser:
1. `ss -ltnp | grep <port>` to find the serving PID; confirm with `pwdx <pid>`.
2. Kill exactly that PID (or the tracked background session), confirm port free.
3. Start a fresh tracked server (`terminal(background=true)`, watch for "Ready in").
4. `curl` for a known NEW marker string before trusting the browser.
Also: don't `pkill -f "next start"` from a foreground terminal — it kills the
tool's own process group (exit -15). Kill by explicit PID or via the process tool.
NOTE: `next start` also warns and refuses to serve when `next.config` sets
`output: 'standalone'` — it prints the warning but still serves for local visual QA;
for a real deploy use `node .next/standalone/server.js` (see `nextjs-standalone-deploy.md`).

## Verify at real breakpoints, cheaply
Horizontal-overflow check across all pages at 390px without screenshots:
`document.documentElement.scrollWidth > window.innerWidth + 1`. A DataGrid that
scrolls horizontally inside its own container is fine and does NOT count as page
overflow. Add `overflowX:hidden` on `html`/`body` (CssBaseline override) plus each
full-bleed motif's clip Box as a guard. Sweep every route in one `page.evaluate`
loop at a 390-wide viewport and assert `scrollWidth === clientWidth` per page.

## Favicon in App Router
Drop `src/app/icon.svg` (App Router auto-serves it as `/icon.svg` and injects the
`<link>`), and add `icons` + `themeColor` to `metadata`/`viewport` in `layout.tsx`.
The route shows as `○ /icon.svg 0 B` in the build output.

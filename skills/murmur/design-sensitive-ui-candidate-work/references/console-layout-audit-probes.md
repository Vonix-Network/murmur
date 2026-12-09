# Console layout-audit probes

Deterministic DOM probes for the class of owner complaint that arrives as a feeling —
"space isn't properly used", "a lot is still bad". Measure before touching CSS: such a
complaint is usually about composition (stretched tables, voids, palette leftovers, tiny
controls), not literal width.

Run every probe from one CDP session against the deployed page, navigating by clicking
the real tab control and asserting the pane became active first (see
`raw-cdp-ui-inspection` for the harness and the tab-shell navigation trap).

## Triage: measure the complaint first

Probe the maximum right edge of visible elements against the viewport, per pane. If
width usage is already ≈95%, the owner is not complaining about margins — stop tuning
width and look at composition: column sizing, voids under sparse content, retired-palette
leftovers, control heights.

## Probes

### Off-palette scan

Walk visible elements and flag computed `backgroundColor`/`color` whose RGB matches the
retired accent (e.g. lime: `G>200 && R>150 && B<90`) or a stray old brand blue. Report
the count per pane, fix, re-run, and report the delta — "219 → 5, and the 5 are semantic
role/info accents" is the auditable form. Classify survivors deliberately: role chips
(superadmin purple, info blue) are semantic colour, not leftovers.

### Space usage

Max element right edge vs `innerWidth`; largest vertical gap between consecutive
top-level blocks; `gridTemplateColumns` of wide grids. Interpretation: a `.split`
master-detail at `270px + rest` is intentional raggedness, not a defect; mixed-width
siblings inside one `.form-grid` usually are — except explicit `grid-column: 1 / -1`
spans, which are by design.

### Touch-target floor

Every `button`/`select` under ~30px tall via `getBoundingClientRect()`. Judge by
context: dense table row-actions at 27px may be accepted; filter/segment controls the
owner uses constantly should clear 30px.

### Ragged card grids

Siblings in one flex/grid row whose widths differ >6%. The usual culprit is an orphaned
tile from `auto-fit` (six tiles in a 4-up grid wrap 5+1). Fix with explicit column
counts at breakpoints, not `auto-fit`.

## Remedies that map to these findings

- **Content-size table columns**: `th, td { width: 1%; white-space: nowrap }`,
  first-child `width: auto` (and `white-space: normal` where a name may wrap). Even
  column sharing is what makes a one-row table look stretched and empty.
- **Bound sparse panes**: cap pane content (`max-width` ≈1160px, centred; raise the cap
  on very wide screens) with an explicit wide opt-out class for data-heavy panes.
- **Empty states**: dashed-border card, centred, an explicit empty glyph, generous
  padding — an empty pane must read as a state, not a failed render.
- **A void under a sparse table is data sparsity**: layout cannot fix a one-row table.
  Say so in the report instead of inventing filler or stretching the card.

## Loop

theme completeness gate → build → deploy → re-run every probe against the LIVE page
(never judge from source; a probe result measured before a deploy describes a page that
no longer exists) → commit with the measured deltas in the message.

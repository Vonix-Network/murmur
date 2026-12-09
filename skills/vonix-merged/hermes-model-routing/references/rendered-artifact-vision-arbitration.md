# Arbitrating vision feedback against the DOM

Applies to any rendered artifact Hermes builds and self-reviews — doctrine pages, dashboards,
diagrams, decks. Companion to `topology-artifact-visual-verification.md`, which covers the
specific defects; this file covers **how to decide whether a vision finding is real**.

The governing skills for design process (`claude-design`) and web QA (`dogfood`) are bundled
and cannot be patched, so these lessons live here.

## Sort every finding before acting

| Claim kind | Trust | Settle it with |
|---|---|---|
| Aesthetic / semantic — hierarchy, contrast, "reads as a tag not a seal", column mixes unlike metadata | **High** — this is what vision is for | Act directly |
| Existence / structure — duplicate element, missing section, stray rule | **Low** | `querySelectorAll(...).length` |
| Pixel geometry — alignment, equal widths, shared baselines, flush edges | **Do not trust** | `getBoundingClientRect()` |

Both failure directions cost real iterations, and they are opposite mistakes.

## Direction 1: geometry — measurement wins, stop iterating

Vision reported card bottoms "off by one line, ragged." Every card's
`getBoundingClientRect().bottom` was the same integer (886). The layout was correct.

```js
new Set([...cards].map(c => Math.round(c.getBoundingClientRect().bottom))).size === 1
```

Full-page screenshots are stitched from multiple scroll positions, so sticky elements and
mid-transition states composite twice and produce ghosts in the *image* that never existed in
the *document*. When measurement and vision disagree on geometry, measurement wins — do not
refactor structure on a duplicate or misalignment report.

## Direction 2: aesthetics — a passing measurement does not refute the complaint

Inverting rule 1 is its own bug. Vision reported "the three cards have no visible panel
surface." The `background` declaration was present, so the complaint looked wrong — but the
value was `rgba(6,12,20,.55)` over a `#04070c` page, compositing to almost exactly the page
color. The declaration existed; the surface did not.

Check the **resolved, composited** value against its backdrop, never the declaration:

```js
getComputedStyle(card).backgroundColor !== getComputedStyle(document.body).backgroundColor
```

Low alpha over a near-black page is the recurring trap. Use an opaque value one step lighter.

## Vision misreads text — never fix "data bugs" it reports without checking

Vision OCR produced `9:29:4` for a price cell, `Reuters` for a source cell, and
`arn9tqvj/claude-opus-5` for a model identifier — none of which were in the document. Dump the
parsed grid and compare before touching content:

```js
[...s.querySelectorAll('tbody tr')].map(tr => [...tr.cells].map(c => c.textContent.trim()))
```

Its *structural* critique of the same table was correct and worth acting on: unlike metadata
(confidence intervals, source names, time bands) had been mixed into one column, and a price
column held a provider name. Judge the critique, discard the transcription.

## Measure only after transitions settle

A freshly clicked expandable reads `height: 0` mid-transition; a reveal animation reads
`opacity: 0` before its observer fires. Neither is a bug. Wrap assertions:

```js
new Promise(r => setTimeout(() => r(measure()), 1500));   // 3000 if reveals are involved
```

Nuance: *all* reveal elements hidden means the observer never ran — a real delivery defect for
anything printed, screenshotted, or crawled. A *partial* count usually just means those
sections are below the fold; compare `getBoundingClientRect().top` to `innerHeight` first.

## Utility classes referenced but never defined fail silently

Markup citing `.mut`, `.lst`, `.cy` when the stylesheet lacks them renders content that is
present, unstyled, and produces no console error. Same class: a base class that exists but not
the variant written (`.tag.no` when only `.tag.r` is defined). After adding a section, grep the
stylesheet for each class used, then confirm one resolved value:

```js
getComputedStyle(el).fontSize   // '13.6px', not the inherited default
```

## Anchor jumps clip their target without `scroll-margin-top`

`href="#section"` scrolls the target to y=0, pinning its first element against the viewport
edge or under a sticky header. Default is `0px`; the tell is
`getComputedStyle(section).scrollMarginTop === '0px'`. Set it to clear the sticky height plus
air, and test the jump rather than assuming.

## Semantic weight lives in geometry, not wording

A verdict marker styled like every other metadata chip (same pill radius, same ~10px caps)
pattern-matches as a *label* before it is read as a *ruling*, regardless of its text. To read
as a seal: rectangle (`border-radius: 2px`, not a pill), larger type, outlined keyline rather
than a small solid fill, its own line, dated sub-line separated by an inset rule. Remove the
word from the section heading so it appears exactly once.

Related: `em` inheriting a muted color makes the emphasized clause the *least* legible text in
a paragraph. Set `em { color: var(--ink) }` explicitly inside muted copy.

## Serve over HTTP, bust cache every iteration

Use a local `http.server` rather than `file://` (mask, fetch and module behaviour differ), and
append `?v=N` per iteration so you never verify a stale render. Kill the server when done.

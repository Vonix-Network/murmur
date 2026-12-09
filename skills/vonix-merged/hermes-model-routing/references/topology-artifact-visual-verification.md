# Verifying a rendered topology diagram or doctrine artifact

The SKILL.md diagram gate says to "visually verify full-resolution readability, contrast,
clipping, overlaps, and semantic arrow direction before delivery." This file is *how*,
because visual verification alone produced three false findings and missed two real defects
while delivering an Opus-5-era topology artifact (2026-07-25).

Serve the file over HTTP rather than opening `file://` (mask, fetch and module behaviour
differ), and bust cache per iteration with `?v=N` so you never verify a stale render.

## Triage vision output into three kinds

| Kind of claim | Trust? | Action |
|---|---|---|
| **Aesthetic / semantic** — "this column mixes unlike metadata", "the label wraps and the row sags", "hierarchy unclear", "contrast too low" | **High** — this is what it's for | Act directly |
| **Existence / structure** — "there's a duplicate hero", "a section is missing", "a stray hairline" | **Low** | Confirm with `querySelectorAll(...).length` first |
| **Pixel geometry** — alignment, equal widths, shared baselines, flush edges | **Do not trust** | `getBoundingClientRect()` only |

The expensive mistake is treating a category-2 claim as fact and "repairing" a bug that was
never there. One DOM call settles it.

## Phantom duplicates from full-page capture stitching

**Reported:** "the headline, paragraph, stat strip and both buttons appear a *second time* at
reduced opacity — a duplicated DOM node or an animation clone never cleaned up."

**Actual:** exactly one of each existed.

```js
JSON.stringify({
  h1:    document.querySelectorAll('h1').length,     // 1
  hero:  document.querySelectorAll('.hero').length,  // 1
  stats: document.querySelectorAll('.stats').length  // 1
})
```

Full-page screenshots are stitched from multiple scroll positions; fixed/sticky elements and
mid-flight transitions can composite twice, producing a ghost in the *image* that never
existed in the *document*. Never refactor structure on a duplicate report.

## Reveal animations strand content invisible

Scroll-reveal built on `opacity:0` + `IntersectionObserver` looks like "the section failed to
render":

```js
[...document.querySelectorAll('.rv')].filter(e => getComputedStyle(e).opacity === '0').length
// 8 of 8 hidden -> observer never fired
```

Anything that never scrolls never intersects: screenshots, `print()`, crawlers, capture
harnesses. For a doctrine artifact the owner may print or screenshot, this is a delivery
defect, not a cosmetic one. Always add escape hatches:

```js
setTimeout(function () { els.forEach(function (e) { e.classList.add('in'); }); }, 2600);
window.addEventListener('beforeprint', function () {
  els.forEach(function (e) { e.classList.add('in'); });
});
```

**Nuance:** hidden == total means the observer never ran. A *partial* count is usually
correct — those sections are below the fold. Check `getBoundingClientRect().top` against
`innerHeight` before calling it a bug.

## `position: fixed; inset: 0` does not size a `<canvas>`

```js
const c = document.getElementById('field');
[c.width, c.height]   // [300, 150]  <- HTML default, not viewport
```

`<canvas>` is a **replaced element**; `inset: 0` does not stretch its intrinsic size the way
it does a `<div>`. The backing store stays 300×150 and the drawing crops into a corner, which
reads visually as "the effect is faint / clustered in one area."

```css
/* wrong */ #field { position: fixed; inset: 0; }
/* right */ #field { position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; display: block; }
```

```js
W = cv.clientWidth || window.innerWidth;   // guard a zero read during layout
H = cv.clientHeight || window.innerHeight;
```

Prove it draws by counting non-transparent pixels rather than squinting at a dark capture:

```js
const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
let lit = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) lit++;
lit   // 4202 -> rendering; 0 -> not
```

Keep an ambient layer off the copy column with a mask, not global opacity:

```css
mask-image: radial-gradient(120% 100% at 78% 12%, #000 32%, rgba(0,0,0,.35) 66%, transparent 100%);
```

## Measure after transitions settle

```js
n.click();
n.querySelector('.n-body').getBoundingClientRect().height  // 0  <- mid-transition
// settled: 354, 290, 311
```

Wrap assertions in `new Promise(r => setTimeout(..., 3000))`; ~3s covers reveal timeouts and
height transitions together.

## A click that lands but changes nothing is usually occlusion

A click can return success and have no effect because a sticky toolbar covers the target at
that scroll offset. Before suspecting the handler, invoke it directly:

```js
const c = [...document.querySelectorAll('.chip[data-f]')].find(x => x.dataset.f === 'think');
c.click();
document.getElementById('count').textContent    // "4 / 11 nodes"
document.querySelectorAll('.node.dim').length   // 7
```

Direct `.click()` working means the logic is fine — don't rewrite it.

## Close every fix with a number

```js
const cells = [...document.querySelectorAll('.stat')].map(s => Math.round(s.getBoundingClientRect().width));
const tops  = [...document.querySelectorAll('.stat dd')].map(d => Math.round(d.getBoundingClientRect().top));
JSON.stringify({
  equalWidths:    new Set(cells).size === 1,  // true — all 187
  sharedBaseline: new Set(tops).size === 1,   // true — all 535
  labelHeights:   [...document.querySelectorAll('.stat dt')].map(d => Math.round(d.getBoundingClientRect().height))
})
```

The label sag vision flagged was genuine: heights read `[10,10,10,10,19]` because the fifth
label wrapped. Fix with `min-height` on the label plus `justify-content: flex-end` on the
cell. Use `grid-template-columns: repeat(5, minmax(0,1fr))` — never `auto-fit`/`max-content`
— when dividers must be rhythmic.

## Utility classes referenced but never defined render silently unstyled

Hand-written markup citing `.mut`, `.cy`, `.lst` when the stylesheet lacks them produces
invisible-but-present content. Grep for `${cls}{` after adding a section, then confirm the
resolved value, e.g. `getComputedStyle(el).color === 'rgb(93,113,137)'` for a muted note.

## Table column semantics in a routing/evidence table

Never mix unlike metadata in one column. Confidence intervals, source names, and time bands
belong in columns separate from the score; a price column must hold a price or an explicit
`n/a`, never a provider name. This matters for routing artifacts specifically — an unlabeled
percentage invites exactly the unsourced comparison the SKILL.md evidence rule forbids. Dump
the parsed grid to check:

```js
[...s.querySelectorAll('tbody tr')].map(tr => [...tr.cells].map(c => c.textContent.trim()))
```

Also label unverified provider multipliers explicitly (`Routera multiplier n/a`) rather than
leaving a blank that reads as zero cost.

## A decision artifact must contain the decision

Observed 2026-07-25: a doctrine page shipped with nine sections of topology, evidence, risk
ladder, and cost reasoning — and **never stated the verdict**. The owner asked "final
decision web doc rep?" because the reasoning was all there and the ruling was not.

Reasoning is not a decision. Before delivering any artifact whose purpose is to record a
decision, confirm it carries a section that states, unambiguously:

- **the ruling itself** — one sentence, at the top, in the largest type on the page;
- **what is live now**, with the command that proves it (`hermes fallback list`, config path);
- **what was rejected and why** — cause, not just preference;
- **what is deliberately still closed** — unknowns labelled as unknown, gaps recorded not hidden;
- **what the decision does not grant** — for a routing/authority artifact, that acceptance is
  not effect authority.

Put it **last**, as the closing ruling, and add a hero jump link. Cheap grep before delivery:

```js
JSON.stringify({
  hasVerdict: !!document.getElementById('decision'),
  isLast: [...document.querySelectorAll('section')].pop().id === 'decision'
})
```

## Renumber section indices positionally, never by reverse find-and-replace

Shifting a run of numeric labels (`04→05, 05→06, 06→07, 07→08`) with sequential
`rfind`-and-replace collides: an earlier replacement creates the string a later one then
matches, yielding a duplicate (`['00'...'07','08','08']`). Rewrite in document order from the
match list instead:

```python
spans = list(re.finditer(r'<span class="sec-ix">([^<]+)</span>', t))
out, last = [], 0
for n, m in enumerate(spans):
    out.append(t[last:m.start()]); out.append(f'<span class="sec-ix">{n:02d}</span>'); last = m.end()
t = ''.join(out) + t[last:]
```

Then assert the sequence and that titles still pair correctly:

```js
[...document.querySelectorAll('.sec-ix')].map(e => e.textContent)  // 00..09, no repeats
```

## A low-alpha panel fill over a near-black page is invisible

`background: rgba(6,12,20,.55)` on a `#04070c` page composites to almost exactly the page
color, so "cards" read as bare columns and vision correctly reports *no panel surface* even
though the CSS is present. Alpha is the trap — use an opaque value one step lighter and prove
the delta:

```js
const cardBg = getComputedStyle(card).backgroundColor;   // rgb(13,21,31)
const pageBg = getComputedStyle(document.body).backgroundColor;  // rgb(4,7,12)
cardBg !== pageBg   // must be true
```

Equal card heights need `align-items: stretch` on the grid plus `display:flex;
flex-direction:column` on the card with `flex:1` on its list — then assert one bottom edge:

```js
new Set([...cards].map(c => Math.round(c.getBoundingClientRect().bottom))).size === 1
```

## Anchor targets need `scroll-margin-top` or the jump clips the heading

`href="#decision"` scrolls the section to y=0, putting any stamp/badge flush against the
viewport edge (or under a sticky bar). `getComputedStyle(section).scrollMarginTop === '0px'`
is the tell. Set `scroll-margin-top` to clear the sticky height plus a little air.

## Chip vs stamp: geometry carries the semantic weight, not the words

A verdict marker styled like every other metadata tag (same pill radius, same ~10px caps)
pattern-matches as a *label* before it is read as a *ruling*, no matter what it says. To read
as a seal: rectangle (`border-radius: 2px`, not a pill), larger type, an outlined keyline
rather than a small solid fill, its own line, and a dated sub-line separated by an inset rule.
Also remove the word from the section heading so it appears exactly once — a stamp repeating
its heading is decoration.

Emphasis must not also dim: `em` inheriting a muted color makes the emphasized clause the
*least* legible text. Set `em { color: var(--ink); }` explicitly inside muted paragraphs.

## Don't self-inflict false positives in pre-delivery scans

A naive credential scan over prose fires on substrings: `sk-` matched `task-success`,
`risk-triggered`, `non-security`. Print context per hit and adjudicate; key-shaped patterns
such as `sk-[A-Za-z0-9]{16,}` are the right test for prose.

## Topology bus lines are decorative, not semantic edges

Observed 2026-07-25 on `orchestration_flow.html` (`share.vonix.network`, source
`/root/grok-flow-rebuild/`): owner asked "Flowchart likes matchup correctly?" then "Lines."

`drawBus()` draws **sparse adjacent-tier curves** (all-to-all T→T+1, half-dropped when
`from*to > 6`). It does **not** encode doctrinal edges (Face→GrokBuild only, Luna→Sol,
never Classifier→accept, Sol risk-trigger, human effect authority).

When the owner asks about lines / matchup / flowchart correctness:

1. **Do not** treat path count or pretty curves as proof of correct routing.
2. Audit **tier placement** against O/B/V doctrine (seat / bench / gate).
3. Diff **topology nodes vs model-map rows** — seats present only on the map have no lines.
4. Flag soft role mismatches (e.g. Sonnet 5 labeled "Mid-tier review" but seated on the
   builder bench).
5. Report: tier story pass/fail · decorative-vs-semantic · concrete mismatches · offer a
   semantic connector pass only if they want true edges.

Live paths for this artifact:

| Role | Path |
|---|---|
| Public | `https://share.vonix.network/orchestration_flow.html` (+ `orchestration_plan.md`) |
| Vhost root | `/var/www/vonix-share/admin_share/` |
| Edit source | `/root/grok-flow-rebuild/` then publish-copy to the share root |

Opus max-iterations can stage `.edit_pass.py` without applying; parent face-direct runs the
script + gates when that happens. Serve over HTTP (`python3 -m http.server`) and prove bus
geometry with console counts, not vision alone:

```js
({
  paths: document.querySelectorAll('#bus path').length,
  dots: document.querySelectorAll('#bus circle').length,
  tiers: [...document.querySelectorAll('.tier')].map(t =>
    [...t.querySelectorAll('.node')].map(n => n.querySelector('.n-name')?.textContent?.trim()))
})
```

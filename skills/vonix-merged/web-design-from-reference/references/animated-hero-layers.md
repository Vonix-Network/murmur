# Replicating an animated hero from a reference site

A layered, animated hero (image + scrim + particle field + staggered content) is
the most-replicated and most-mis-measured component on marketing and wiki sites.
The failure mode is building it from a prose description of the effect and
shipping something that reads as "flat with some dots".

The procedure is: **read the reference's actual CSS rules and keyframes, capture
computed styles per layer, then rebuild the stack.**

## 1. Get the real CSS, not a description

A reference frequently answers `502`/`403` to `curl` while loading perfectly in a
browser, so `curl <stylesheet-url>` cannot be the plan. Fetch the stylesheets
**from inside the loaded page** and dump their text:

```js
(async () => {
  const out = {};
  for (const link of document.querySelectorAll('link[rel=stylesheet]')) {
    try {
      const res = await fetch(link.href, { credentials: 'omit' });
      out[link.href] = res.ok ? await res.text() : 'HTTP ' + res.status;
    } catch (e) { out[link.href] = 'ERR ' + e.message; }
  }
  const inline = [...document.querySelectorAll('style')].map(s => s.textContent).join('\n');
  return { sheets: out, inline };
})()
```

Expect the useful sheet to be a large concatenated bundle (hundreds of KB).
Write it to disk and search it; do not try to read it in the transcript.

## 2. Pull the keyframes out by name

Keyframe bodies are the part a computed-style probe cannot give you. Extract by
brace-matching from the `@keyframes <name>` token:

```python
import re
css = open("/tmp/ref-all.css", encoding="utf-8", errors="replace").read()
m = re.search(r'@keyframes\s+NAME\s*\{', css)
i = m.start(); depth = 0; j = i
while j < len(css):
    if css[j] == '{': depth += 1
    elif css[j] == '}':
        depth -= 1
        if depth == 0: break
    j += 1
print(css[i:j+1])
```

Grep for the animation name you read off a live element
(`getComputedStyle(el).animationName`) rather than guessing the keyframe name —
the class and the keyframe are often named differently.

## 3. A declared custom property is not necessarily a used one

**The highest-value trap in this whole recipe.** A particle element can carry
`--dx: 28px` while the keyframe hard-codes `translate(14px, …)` and ignores it
entirely. You will build a `--dx`-driven system, compare it to the reference, and
wonder why the drift differs.

Read the keyframe body and check which vars actually appear in it. To honour a
declared-but-unused variable without changing the default look, make the unset
fallback reproduce the original literal:

```css
/* reference literals were 14px then -6px */
@keyframes rise {
  50%  { transform: translate(var(--dx, 14px), -45vh); }
  100% { transform: translate(calc(var(--dx, 14px) * -.45), -90vh); }
}
```

State in the report which values you reproduced verbatim and which you
parameterised.

## 4. Capture the layer stack, not just the look

The structure that makes this effect work is z-ordering + clipping, and it is
invisible in a screenshot. Record all of it:

```js
const hero = document.querySelector('header.some-hero');
const b = getComputedStyle(hero, '::before');
const a = getComputedStyle(hero, '::after');
const i = getComputedStyle(document.querySelector('.hero-inner'));
const m = getComputedStyle(document.querySelector('.hero-motes'));
JSON.stringify({
  hero: ['position','isolation','overflow','zIndex','backgroundColor'].reduce(
    (o, p) => (o[p] = getComputedStyle(hero)[p], o), {}),
  before: { z: b.zIndex, inset: b.inset, filter: b.filter, opacity: b.opacity,
            backgroundPosition: b.backgroundPosition, backgroundSize: b.backgroundSize },
  after:  { z: a.zIndex, backgroundImage: a.backgroundImage.slice(0, 200) },
  innerZ: i.zIndex, motes: { pos: m.position, z: m.zIndex, overflow: m.overflow, inset: m.inset }
}, null, 1);
```

Two structural details carry much of the effect and are easy to drop:

- **`overflow: visible` + a positive `z-index` on the hero** lets the glow and
  particle field spill past the hero's bottom edge onto the page. Clip it and the
  hero becomes a rectangle.
- **The image layer's inset is usually negative** (`inset: -20px 0`), so the blur
  has material to bleed into and no hard seam shows at the edge.

A typical measured stack:

| Layer | Selector | z-index |
|---|---|---|
| Image | `::before` | -2 |
| Scrim | `::after` | -1 |
| Particle field | `.hero-motes` | 0 |
| Content | `.hero-inner` | 3 |

## 5. Build the particle field in pure CSS

No canvas, no JS driver. One element per particle with inline custom properties,
and a single keyframe that reads them:

```html
<span class="hero-motes" aria-hidden="true">
  <i style="--x:32%;--y:44%;--d:-15.7s;--w:16.0s;--s:3;--o:0.79;--dx:18px"></i>
</span>
```

```css
.hero-motes { position:absolute; inset:0; z-index:0; overflow:hidden; pointer-events:none; }
.hero-motes i {
  --sz: calc(var(--s) * 2px + 2px);
  position:absolute; left:var(--x); bottom:-14px;
  width:var(--sz); height:var(--sz); opacity:0;
  will-change: transform, opacity;
  animation: rise var(--w) linear var(--d) infinite;
}
```

- A **negative `animation-delay`** (`--d: -11s`) starts the field already mid-flight
  so first paint is not an empty hero that fills in over 16 seconds.
- Keep `will-change` to `transform, opacity` and the particle count modest (~30).
  This is the difference between a free effect and one that costs the reader.
- `pointer-events:none` on the field; `aria-hidden` on the wrapper.

## 6. Generate decorative markup deterministically

**Never `Math.random()` in a build step.** Every rebuild then produces different
markup, so each build is a diff, the artifact is not reproducible, and you cannot
compare two builds to see whether a change did anything. Use a seeded LCG:

```js
function seeded(seed) {
  let s = seed;
  return () => (s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296;
}
```

## 7. Full-bleed inside a grid layout

If the page body is a CSS grid, a "full-bleed hero" will be confined to a grid
column. Two working options, in preference order:

1. **Emit the hero outside the grid.** Render it as a slot before the grid
   container. Cleanest; the hero never participates in grid layout at all.
2. `grid-column: 1 / -1` plus `width: 100vw; margin-left: calc(50% - 50vw)`.

Watch for a **duplicate render** when you move a block into a slot: if the old
in-body markup was not removed, the hero appears twice and you get an extra copy
in the accessibility tree. Count the occurrences in the built HTML.

## 8. Honest empty slots for imagery

When the hero's background image does not exist yet, wire the slot and leave it
empty: drive the image layer from a single source (`--wa-bg`), and render a
named fallback class when it is unset.

```css
.hero::before { background-image: var(--wa-bg, none); /* blur, cover, opacity */ }
.hero--noimg::before {
  background-image:
    radial-gradient(60% 70% at 82% 12%, rgba(150,110,245,.30), transparent 70%),
    radial-gradient(70% 65% at 45% 108%, rgba(30,212,95,.20), transparent 72%);
  filter: none; opacity: 1;
}
```

A flat base plus soft radial glows is the reference-appropriate no-image state.
Do not fill the slot with generated or stock imagery — a labelled slot is honest,
a fake screenshot is not. When a real capture arrives it is a one-line config
change, which is the point of building the slot first.

## 9. Gates that make the effect real

These catch the "declared but not working" class, which a screenshot cannot:

- Hero computed `position`/`isolation`/`overflow`/`z-index` match the reference.
- Content layer's `z-index` is above the particle layer.
- Hero's rendered width equals the viewport (±1px) — proves full-bleed.
- `::before` and `::after` resolve to the expected `z-index`; the scrim has both
  gradient layers.
- **Particles are actually moving:** sample `getComputedStyle(el).transform` twice
  ~500ms apart and require the values to differ. A declared `animation-name` is
  not evidence of motion — the element may be off-screen, `display:none`, or
  delayed past the probe.
- Colour variety present (e.g. three distinct `backgroundColor` values).
- Staggered delays are the exact expected sequence (`0s, .05s, .1s, .15s, .2s`).
- **Reduced motion verified in-browser:** emulate
  (`Emulation.setEmulatedMedia` with `prefers-reduced-motion: reduce`), reload,
  and assert the particle layer computes `display:none` and copy computes
  `animation-name: none`. Forgetting this leaves an accessibility promise in CSS
  that nothing checks.
- No horizontal overflow at 390/768/1440 with the full-bleed hero in place.

## 10. Restructuring the markup breaks the selectors that styled it

The hero's copy block almost always reuses existing classes. When you move it,
**every descendant selector that targeted the old parent stops matching** —
`.page-head h1 { font-family: var(--font-display) }` does not style
`.hero-copy h1`, so the heading silently falls back to the body face while the
rest of the restyle looks correct.

This is invisible to review and obvious to a gate: assert the computed
`fontFamily` per tier after any structural move. Fix by adding the new parent to
those selectors rather than duplicating the declarations.

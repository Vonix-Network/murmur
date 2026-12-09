# Adopting a reference theme without losing credibility

Use when the owner sends a stylised site (WordPress demo, game theme, dribbble template)
and says "rebuild based off this". The trap is copying the reference's *content model* —
generic value-prop cards, lorem copy, hardware stats — instead of its style.

## 1. Read the reference, do not eyeball it

```js
// fonts actually in use, not the stylesheet's intent
document.title
document.querySelector('h1')?.innerText
[...new Set([...document.querySelectorAll('h1,h2,p,a,button')].map(e=>getComputedStyle(e).fontFamily))]
// palette by frequency, ignoring transparent
document.querySelectorAll('*')  // count backgroundColor/color per value
// motion stack
document.querySelectorAll('script[src]')
  .map(s => s.src.split('/').pop()).filter(n => /gsap|lenis|swiper|anime|three|locomotive/i.test(n))
```

Note what the reference *depends on*: ScrollTrigger, SplitText, and Swiper all mean its
content is invisible until JS runs. That is the behaviour to replace, not reproduce.

## 2. Get the hero out of the screenshot trap

The reference's own hero often screenshots as an empty dark panel because its content is
observer-gated. Before concluding "the reference is empty", scroll it and re-capture; then
separate *what it looks like* (palette, display face, framing) from *how it behaves*.

## 3. Keep the style, replace the machine

| Reference | Replace with |
| --- | --- |
| GSAP SplitText reveal | CSS keyframes per word, additive (`opacity:1` at rest) |
| ScrollTrigger gated sections | IntersectionObserver adding a class + scroll sweep fallback |
| Swiper carousel | native `scroll-snap` rail, focusable, arrow-scrollable |
| jQuery counters | one rAF counter, runs once when in view |
| Marquee JS loop | duplicated track + CSS `translate3d` animation, pause on hover |

Additive beats gated: if a script fails, the page still reads. Gated motion turns one
bundle error into a blank site.

## 4. De-gamify the chrome, keep the toys

A "game HUD" read comes from **UI text set in a display face**, not from the features.
When the owner says a build is "too gamified, lost all chances of being professional",
change these and leave the skin viewer / quest book / achievements alone:

- Display face restricted to headings >= 22px. Nav, buttons, chips, badges switch to the
  body face at 13–14px, `letter-spacing: 0`.
- Sentence case everywhere; delete `text-transform: uppercase` + wide tracking from labels.
- One accent colour. Hue-coded tiles and per-item colour gradients become neutral surfaces
  with a border, accent on hover/focus only.
- Kill `text-shadow` glows, gradient pill buttons and per-card outer glows. Cards get a
  1px border and a 1–2px ambient shadow.
- Emoji icons become a 20px stroke SVG set using `currentColor` (emoji render differently
  per platform — a bell can land as a warning triangle).
- Replace scoreboard language: `Lv ∞` → `Owner`, `Quest Book` → `Quest book`, tabs
  sentence-cased.

Ship the change as one override stylesheet imported last, so it is auditable and
reversible: tokens first, then components.

## 5. Sections must carry evidence

Every section answers "what does a visitor learn or do here that they cannot get from the
section above?" Template filler — FPS / 4K / "100+ hours" / lorem bios / three-card value
props above a list that already shows the same thing — gets cut, not restyled.

Sections that only this product can show:

- live status board derived from the product's own API (names, counts, version, one action)
- released artefacts with real tags read from the registry (GitHub releases, package index)
- an in-product assistant that actually answers from the product's data
- proof of a property competitors cannot claim (persistence, no resets, rollback)

When a section is cut, fold anything worth keeping into the neighbouring section as one
sentence of lede, next to the evidence.

## 6. Verify like a user, not like a stylesheet

- Walk every item in a data-driven list by clicking each one; a fallback branch can throw
  and unmount the tree, leaving zero items and no error in the DOM.
- Measure computed style for the claims you are about to report: `fontFamily`,
  `textTransform`, `backgroundImage`, `boxShadow`, `maxWidth`.
- Hide the scrim/overlay and re-capture to prove the art is really rendering.
- Check `document.documentElement.scrollWidth === clientWidth` at 390 and 1440.

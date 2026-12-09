# Verifying a rendered overlay UI

Use this when a UI candidate is art-edge-to-edge with floating HUD chrome and
live data, and the owner will judge it by looking at it.

## 1. Prove the assets were applied, not merely served

Check every static asset's declared type, not just its status:

```bash
for p in / /styles.css /app.js /hero.png; do
  printf '%-14s ' "$p"
  curl -s -o /dev/null -w '%{http_code} %{content_type}\n' "http://127.0.0.1:PORT$p"
done
```

A stylesheet arriving as `text/html` returns `200` and the browser drops it, so
the page renders unstyled while every HTTP probe passes. In a handler that embeds
files, set the type explicitly per asset (`text/css`, `application/javascript`,
`image/png`, `image/jpeg`, `image/webp`) rather than reusing one HTML response
type. Confirm in the browser too:

```js
document.styleSheets.length                 // > 0
(() => { try { return document.styleSheets[0].cssRules.length } catch (e) { return 'blocked' } })()
```

`cssRules` returning `blocked` on a same-origin sheet is itself a signal, not a
guard failure.

## 2. Diff the reference against the render by OCR

Prove no chrome is duplicated between art and DOM: OCR the rendered screenshot
and confirm the baked-in wordmark from the artwork no longer appears beside your
live title. Two occurrences of the same word at different sizes/positions means
the art asset is still carrying UI pixels.

```bash
tesseract rendered.png stdout --psm 11 | grep -v '^\s*$'
```

Run it at each viewport. Small viewports crop the art differently and can reveal
an overlap that desktop hides.

## 3. Sample contrast from the live rect, never from guesswork

Read the rect out of the DOM, then crop exactly it:

```js
(()=>{const e=document.getElementById('motd');const b=e.getBoundingClientRect();
return JSON.stringify({t:Math.round(b.top),l:Math.round(b.left),
  w:Math.round(b.width),h:Math.round(b.height),color:getComputedStyle(e).color})})()
```

Then compute WCAG contrast over the crop, taking a low percentile as the local
background and a high percentile as the glyph value:

```python
def lum(rgb):
    def c(v):
        v /= 255
        return v/12.92 if v <= 0.03928 else ((v+0.055)/1.055)**2.4
    r, g, b = [c(x) for x in rgb]
    return 0.2126*r + 0.7152*g + 0.0722*b

def contrast(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)
```

Require ≥4.5:1 for body copy over artwork. Text-shadow alone does not raise the
measured ratio — brighten the fill and darken the local scrim instead. A ratio
near 1.5:1 with the text technically "visible" is the real defect: the element
is legible in the DOM and unreadable on the image.

## 4. Cycle every item, not just the first

An overlay that crossfades art per item can be correct on item 1 and broken
later. Drive the actual control and read state after each step:

```js
document.querySelectorAll('.dot-btn')[i].click()
```

Record per item: title, ordinal chip, status badge and its state attribute, the
active art layer's resolved `background-image`, whether a conditional action is
hidden, and which dot reports `aria-selected`. Assert distinct titles and
distinct art URLs across the set; N items sharing one art layer, or two items
with identical titles, is a data-plumbing defect that a single screenshot cannot
show.

## 5. Layout invariants at every required viewport

Measure, do not judge: horizontal overflow (`scrollWidth > innerWidth`), whether
the content block is fully inside the viewport, and rectangle intersections
between the content block and each fixed chrome element (top bar, bottom bar,
dots rail, carousel rails). Report the intersection matrix per viewport; "no
overlap" claims from a screenshot are unreliable because the scrim hides small
collisions.

Also confirm intrinsic vs stretched sizing of inline chips. A label that spans the
entire content column width instead of hugging its text usually means a flex child
without `align-self: flex-start`.

## 6. State honesty

Exercise and capture the empty and error paths. A failed data fetch must render
an explicit error surface, never fall back to seeded counts presented as live.
Confirm the fallback text names the failure rather than showing a plausible list.

## 7. What remains unverified

State it plainly: hover/focus/active styling, clipboard behaviour, keyboard and
touch gestures, animation smoothness, reduced-motion behaviour, and any action
that needs a real backend are not proven by static screenshots. Do not upgrade a
clean screenshot pass into a working-product claim.

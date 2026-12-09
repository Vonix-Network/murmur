# Professional UI restraint

For owner-facing products on a gaming network: game **content** is fine, game **chrome** is not.

The failure this prevents: the owner asks for "flare", "more interactive", "gamified", and the result
reads as an arcade HUD. He then rejects the whole site — "lost all chances of being considered
professional UI (the whole site)" — which costs a full re-pass. Both requests are the real brief:
**expressive content, restrained chrome.** Build the chrome to survive the second review from the
start.

## The tells, ranked by damage

1. **A display/sci-fi face on UI labels.** Orbitron-style faces on nav, badges, buttons and card
titles at 10–13px. This alone reads as a game skin, and it is usually invisible in your own source
because the family may not even be loading (see "Verify by measurement"). Rule: display face only
on headings ≥22px; every label, control and body in the neutral sans.
2. **Uppercase with wide tracking on everything** — `WORLD 1 / 3`, `ADDRESS`, `CHARACTER`. Use
sentence case; reserve letterspaced caps for nothing, or one deliberate eyebrow style.
3. **Neon** — `box-shadow` bloom on buttons, `text-shadow` glows, violet→purple gradient pills with
coloured shadows. Flat fill, 8px radius, no shadow.
4. **Per-item hue coding** — twelve differently-coloured launcher tiles, glyph icons (`◈ ✦ ☺ ❖`).
One accent, neutral surfaces, monograms or a single stroke SVG set.
5. **Full-bleed art behind a dark gradient** — it reads as empty space, not as art. Frame the art as
copy-left / visual-right: a bordered, rounded panel occupying ~47% width, `brightness()` lifted
because dark art on a dark page is invisible even at 100% opacity.
6. **Shouted hero copy** — ALL CAPS headline, gradient-filled words. Sentence case, one accent colour
on one phrase, plain ink on the rest.

## Mechanism: one override layer, loaded last

Do not hand-edit every component sheet. Add `src/professional.css` and import it **after** all other
stylesheets in `main.jsx`; it wins on order and is revertible in one file.

```css
:root{ --font-display:"Space Grotesk",Inter,system-ui,sans-serif;
       --font-body:Inter,system-ui,sans-serif;
       --nx-accent:#7c6cf5; --nx-line:rgba(255,255,255,.09); }

.brand,.slab h3,.server h3,.st,.mini-chip,.rail-side .grp,.pg-tabs button,
button,h1,h2,h3{ font-family:var(--font-body); text-transform:none; letter-spacing:0; }

*{ text-shadow:none !important; }                      /* kill every glow at once */
.slab,.post,.wc,.launcher-panel{ box-shadow:0 1px 2px rgba(0,0,0,.28) !important; }

.postbtn,.chat-input button,.dm-input button{
  background:var(--nx-accent) !important; background-image:none !important;
  box-shadow:none !important; border-radius:8px; }

.launcher-app{ background:var(--nx-panel) !important; border:1px solid var(--nx-line) !important; }
```

The override list must name the *elements* (`.brand`, `.st`, `.mini-chip`, `.pg-tabs button`), not
just `h1`/`p` — the shouty casing lives on component classes and survives a generic reset.

## Verify by measurement, not by your own source

Reading the CSS you just wrote proves nothing. A `--font-display` naming a family that is not loaded
silently falls back to the system font, so the "sci-fi" read persists after you believe you removed
it — this happened here, where the display family was never in the stylesheet at all.

Assert in the live page:

- `getComputedStyle(document.body).fontFamily` and the same for `h1` (family **and** size).
- `textTransform` and `letterSpacing` on brand, nav, tabs — expect `none` / `0px`.
- Primary button: `backgroundImage === 'none'`, `boxShadow === 'none'`, radius.
- Reading measure: paragraph `maxWidth` (target ~55–75 characters, not 90+).
- Layout claims from `getBoundingClientRect()`: panel `top >= 0`, `bottom <= innerHeight`, and on the
  intended half of the viewport.

Then screenshot and have it described independently (vision) with an explicit question — "does
anything still look like a game HUD / rate 1–10" — because computed styles can all pass while the
composition still reads wrong. Treat the two as different gates: measurement catches a rule that
did not apply; vision catches a composition that did apply and is still ugly.

## Copy

Sentence case everywhere. Prefer product vocabulary when it does not remove a feature the owner asked
for: a level chip `Lv ∞` becomes `Owner`; `QUEST BOOK` becomes `Quest book`. Keep the requested game
features (skin viewer, quest tree, achievements) and neutralise only their framing — 1px border,
10px radius, ambient shadow, no arcade bevel or glow.

## Media sourcing

Never hotlink a third-party render service from the browser. Public skin-render endpoints return
500s, rate-limit, and are blocked by browser privacy settings, so the image silently fails and the
page looks broken. Proxy it through your own server: fetch with a normal `User-Agent`, walk an
**ordered fallback chain** of providers, cache the bytes in memory (~15 min), and serve same-origin
with `Cache-Control`. Verify on the server that the response is an image with `size > 0`, and in the
browser assert `img.complete && img.naturalWidth > 0`.

## Independent critique loop

When the owner says the design is off without naming a fix, dispatch a bounded browser critique
rather than guessing: open the live URL at desktop and mobile, screenshot every route, inspect the
DOM/CSS, and require an output contract of **defect → selector/section → exact CSS values → why it
hurts**, ranked. Apply in damage order — paint-order/z-index defects first, because no polish reads
through an empty column — then typography, then controls, then icons/spacing.

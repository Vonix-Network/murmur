# Design DNA measurement from a live reference

Measured numbers beat impressions. Every value here comes from computed style or
`getBoundingClientRect` in the real page, never from eyeballing a screenshot and
never from a font list.

## 1. Collect a computed-style snapshot

Run this in the reference page and dump the JSON to disk:

```js
(() => {
  const pick = (el, props) => {
    if (!el) return null;
    const c = getComputedStyle(el);
    const o = {};
    props.forEach(p => o[p] = c[p]);
    const r = el.getBoundingClientRect();
    o._box = { x: Math.round(r.x), y: Math.round(r.y),
               w: Math.round(r.width), h: Math.round(r.height) };
    return o;
  };
  const TYPE = ['font-family','font-size','font-weight','line-height',
                'letter-spacing','text-transform','border-radius'];
  return {
    body: pick(document.body, ['font-family','font-size','line-height','background-color','color']),
    rootVars: (() => {
      const out = {};
      const cs = getComputedStyle(document.documentElement);
      for (const sheet of document.styleSheets) {
        let rules; try { rules = sheet.cssRules; } catch { continue; }
        for (const r of rules) {
          if (r.style && r.selectorText === ':root')
            for (const p of r.style) if (p.startsWith('--')) out[p] = cs.getPropertyValue(p).trim();
        }
      }
      return out;
    })(),
    h1: pick(document.querySelector('h1'), TYPE),
    h2: pick(document.querySelector('h2'), TYPE),
    nav: pick(document.querySelector('nav a'), TYPE),
    cta: pick(document.querySelector('a[class*=btn], button, [class*=cta]'), TYPE),
  };
})()
```

Capture the hero's layer stack as well — computed style on the element alone
misses `::before`/`::after`, the negative insets, and the overflow that makes an
effect spill. Recipe: `references/animated-hero-layers.md` §4.

Also capture per-section geometry so the vertical rhythm is measured, not guessed:

```js
[...document.querySelectorAll('section')].map(s => {
  const r = s.getBoundingClientRect();
  const c = getComputedStyle(s);
  return { id: s.id || null, h: Math.round(r.height),
           pt: c.paddingTop, pb: c.paddingBottom,
           bg: c.backgroundColor,
           head: (s.querySelector('h1,h2') || {}).textContent?.trim().slice(0, 44) || null };
})
```

## 2. When computed styles are not enough: read the source CSS

Computed style gives you *resolved* values but not **keyframes**, not the rules
that were overridden, and not the declared-but-unused custom properties. When the
thing you are copying is animated, or when a var on the element does not match
the behaviour you observe, extract the actual rules.

Fetch the stylesheets from inside the loaded page (a reference that `502`s to
`curl` still serves its CSS to the browser):

```js
(async () => {
  const out = {};
  for (const link of document.querySelectorAll('link[rel=stylesheet]')) {
    try {
      const res = await fetch(link.href, { credentials: 'omit' });
      out[link.href] = res.ok ? await res.text() : 'HTTP ' + res.status;
    } catch (e) { out[link.href] = 'ERR ' + e.message; }
  }
  return { sheets: out, inline: [...document.querySelectorAll('style')].map(s => s.textContent).join('\n') };
})()
```

Write the bundle to disk, then brace-match out `@keyframes <name>` bodies by the
name you read from `getComputedStyle(el).animationName`. Full procedure and the
decorated-vs-used variable trap: `references/animated-hero-layers.md` §1–§3.

## 3. Fill the tier table before writing any CSS

One row per tier. A blank cell is an unmeasured hypothesis and must be labelled
as such in the report.

| Tier | family | size | weight | line-height | letter-spacing |
|---|---|---|---|---|---|
| Wordmark / logotype | | | | | |
| `h1` (running headline) | | | | | |
| `h2` (section heads) | | | | | |
| Oversized decorative numerals | | | | | |
| Body / lede | | | | | |
| Nav, buttons, chips | | | | | |
| Mono labels / kickers | | | | | |

Two derived numbers matter more than any single cell:

- **headline ÷ body size ratio** — sets how editorial the page reads.
- **headline line-height ÷ font-size** — below ~1.0 is intentional-tight; ~1.05–1.15
  is normal running text. A condensed face at 0.85 collides on a second line.

## 4. Which face belongs to which tier

A reference often ships two families and uses them counter-intuitively:

- A **condensed display face** is frequently reserved for the *wordmark* and for
  *very large decorative numerals*. It is a poster face; it is unreadable as a
  multi-line running headline and it has no bold weight to step through.
- The **running headline** is usually a heavy normal-width grotesque at a modest
  size with generous leading.

Verify by character count, not by name: count how many characters sit on the
largest headline line. A wordmark at ~5 characters on one line is a logotype; a
headline at 9–17 characters per line is running text. If the variable is called
`--font-display`, that describes its *role in the system*, not its assignment to
`h1`.

## 5. Geometry worth recording every time

- `border-radius` on buttons, cards, inputs — a reference that is uniformly `0px`
  is telling you the corners are square, and a single rounded element will read as
  a different component library.
- **Border width and colour on surfaces.** A `1px` hairline and a `3px` pure-black
  border are different design languages, and the difference is the single
  highest-signal thing when a design is rejected as "generic". Record
  `borderTopWidth` and `borderTopColor` per surface family, not just the radius.
- Button silhouettes: are primary and secondary the *same* shape with different
  fill, or genuinely different shapes? Mixed silhouettes side by side look pasted
  together.
- Hairline widths and the alternation of surface colours between bands.
- The x/width of the content shell versus the header inner, and whether decorative
  art is as tall as the text column beside it. Art that stops 200px short leaves a
  dead quadrant that reads as a broken layout, not as whitespace.
- **Grid track widths and gap**, sampled per grid rather than once: a layout can be
  correct at the container level and still waste space because one inner grid uses
  a different gap or a `minmax` that cannot fill its track.

## 6. Screenshots are for art direction, measurements are for structure

Full-page captures of a tall reference are useful for rhythm and art direction but
they are not a substitute for the numbers above, and a section-cropped screenshot
silently omits the sticky header — a reviewer looking only at a crop will report
"no navigation" on a page that has one. Capture at least one true viewport shot
including chrome before drawing conclusions about framing.

A screenshot also cannot show whether an animation is *running*. For anything
animated, pair the capture with a two-sample transform check
(`references/animated-hero-layers.md` §9).

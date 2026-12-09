# Section composition and vertical rhythm

How a marketing page's sections are built, sized and sequenced. Load when the owner's note
is about density, spacing, headers, or "it reads like an essay / like docs" rather than about
colour or typography.

## Read the reference the owner names by measuring it

An owner handing you a reference URL is giving you a specification, not a mood. Extract the
reference's own numbers over CDP before designing; adjectives read off a screenshot converge
on whatever you already built.

```python
# per-section, from a real load
secs = re.split(r'(?=<section)', html)
# for each: word count, h1-h3 text, images, inline svg, code blocks, link count
# plus getComputedStyle on body, h2, a primary button, and the first 3 card-like elements
```

Record at minimum: page background, panel/card background, accent value, radii, heading
size/weight/case/tracking, body size, button padding. Those nine numbers are the design.

## A measured boxed/gaming reference

The reference class this owner repeatedly sends when they say "compact boxed comics":

| Property | Measured value | Why it reads as a comic panel |
|---|---|---|
| page background | `#181c23` | near-black slate, not pure black |
| panel background | `#292e38` | **lighter than the page** — boxes read as raised, not floating |
| accent | `#dd163b` | one hard red; no gradient anywhere |
| radius | `0px` buttons/headings, `4px` media panels | near-rectangular; large radii dissolve the box |
| headings | 700, UPPERCASE, `0.21px` tracking, ~18.5px | label voice, not editorial |
| body | 14px | small type in tight boxes, not large type in space |
| buttons | 700, ~12px, uppercase, `9px 19px` padding | small, dense, squared |

Translate to the existing brand instead of copying the reference's genre. Keep the product's
own palette and **put every section in its own bordered panel** a few steps lighter than the
page, cap radii at 4–8px, set section headers as compact tracked caps, drop body toward 14px,
tighten section padding to ~28–40px, and reserve one hard accent for "interactive".

Density comes from small type inside tight boxes. It never comes from shrinking a spacious
layout's font sizes alone.

## What an editorial-essay page looks like, numerically

Four values produce the "this reads like documentation" complaint. Check each before
touching anything cosmetic:

| Symptom | Typical value | Fix |
|---|---|---|
| too much air between sections | `padding: clamp(88px,11vw,140px)` | `clamp(44px,5.2vw,64px)`, plus ~20px `padding-top` between adjacent sections |
| headers overpower content | section `h2` at 3–3.4rem | cap at `clamp(1.5rem,2.5vw,2rem)`; keep display type for hero and closing CTA only |
| nothing is framed | 0 bordered panels | one bordered, raised panel per section |
| flat, unsegmented scroll | one background | alternate two surface tones per section |

## Section-size budget, measured from a shipped product page

A reference product page reviewed section by section showed **72–273 words per section**,
with a 447-word FAQ as the single long block, and a **118-word hero**. Roughly 2,000 words
total across 11 sections.

If a comparable section in your draft runs at roughly twice the reference's word count, the
fix is deletion, not rewording. The feature section is the usual offender: it grows because
every capability gets a paragraph instead of a card.

## Copy mechanics that a shipped page uses

From the same reference — 25 headlines, **zero of them uppercase**:

1. **Short declarative with a period** — "Your work lives on your computers." /
   "Your computer. Your server. No rent."
2. **Noun-phrase parallelism** — "All your devices. One Cindy." /
   "Good for a task. Better as a teammate."
3. **Possessive command** — "Give her the work. Keep the say." / "You choose the permissions"

Sub-headings are plain present-tense claims ("Your models can travel too"). Numbers barely
appear: the reviewed page contained **two** numeric claims outside pricing. Quantitative
depth belongs in the inventory and the comparison table, not scattered through the prose.

## Section alternation is the entire pacing device

Alternating two surface tones section by section (cream/ink in the reference) gives rhythm
with no gradients and no decorative dividers. Implement as one class per section
(`.tone-a` / `.tone-b`) toggled by index, not hand-applied, so the alternation cannot develop
a gap when a section is inserted.

## Motion: entrance by section, not by element

When the owner wants the page to "animate in with the screen":

1. Mark every content `<section>` with a shared `.band` class.
2. One `IntersectionObserver`, `threshold: .08`, `rootMargin: '0px 0px -60px 0px'`.
3. Add `.in` on first intersection and `unobserve` — re-entering must not replay.
4. Stagger children inside the band by writing a `--d` custom property from their index
   (about `0.055s` per child) and adding `.in` to them.
5. `.band { opacity:0; transform:translateY(30px) }` → `.band.in { opacity:1; transform:none }`
   with ~`.55s` and a real easing curve. A `0.9s` per-element fade feels like drifting;
   ~`0.48s` with `translateY(22px) scale(.985)` reads as snapping into place.
6. Gate everything behind `@media (prefers-reduced-motion: reduce)` forcing
   `opacity:1; transform:none; transition:none`.

**Verify by counting, not by watching.** At page top the revealed count should be near zero;
scrolling a fraction of the page should reveal more. `revealed === total` immediately after
load means the observer fired on everything and there is no entrance.

# Game-wiki design language

A community/game wiki is **not** a docs site, and the docs-site instinct is the
single most common reason a wiki gets rejected as "a generic docs template". The
information architecture in `SKILL.md` transfers; the *visual language* is the
opposite on almost every axis.

The values below were measured with `getComputedStyle` off a reference game wiki
(the Book of Dragons wiki on minecraft-guides.com), not eyeballed. Treat them as
a calibrated starting point for "make it feel like a real game wiki", then
re-measure the owner's actual named reference — these are illustrative of the
*language*, not a spec to copy.

## The delta at a glance

| Property | Docs site instinct | Game wiki |
|---|---|---|
| Container | 1400–1560px | ~1200px |
| Sidebar | 280px, no chrome | ~240px, **bordered panel** |
| Right rail | TOC only | a *helpers* column: TOC + recently updated + contents + popular |
| Article column | ~812px | ~836px |
| Column gap | 32–40px | ~24px |
| Surface border | 1px hairline | **3px solid black** |
| Radius | 10–16px | 6px |
| Card padding | 14–18px | 10–12px |
| Grid gap | 12–34px | 10–14px |
| Accent | blue/teal | saturated green (or the game's own palette) |
| Headings | Inter/system 600–700 | **pixel/display face**, uppercase |
| Body type | 16–18px | 15px |
| Card text | 13–16px | 11–13px |
| Home top | stat cards | lead + meta line + big bordered search |
| Home body | feature cards | icon'd section heads + **3-up numbered tile grids** |
| Shadows | soft blurred | **hard offset, no blur** (`0 3px 0 rgba(0,0,0,.55)`) |

## Why the 3px black border matters most

It is the single highest-signal detail. A 1px hairline on a dark surface reads as
a web application frame; a 3px pure-black border on a filled tile reads as a game
UI panel. If you change one thing, change this — and apply it consistently to
*every* surface (tiles, cards, tables, callouts, sidebar, infobox, prev/next),
not just the home page. Inconsistent borders are what make a hybrid look
unfinished.

A hard offset shadow with no blur belongs to the same language: it implies the
panel is lifted off a board rather than floating in a page.

## Hub anatomy

1. Lead block: kicker pills → display-face H1 → one-paragraph lead → a meta line
   (`N pages · M sections · Updated <date>`) built from **derived** counts.
2. A wide bordered search field with a filled accent button.
3. *Start here* cover-card grid (image-led, tag chip, name, 1–3 line excerpt).
4. *Browse by type* chip row with counts.
5. One icon'd section per category: section head (icon chip + name + `<n> pages`
   badge), then a 3-up tile grid — numbered `01…`, icon slot, name, clamped
   excerpt.

This replaces stat cards entirely. Stat cards beside a sparse hero are exactly
the "thin placeholder feel" pattern.

## Density is a testable property, not a vibe

Naming "dense" in a brief does not produce it. Assert it. These survive as gates
against a live URL:

- hub has ≥6 tiles across its sections, ≥3 cover cards, ≥2 helper panels;
- the sidebar's `borderTopWidth` is ≥2px (proves the panel chrome exists);
- **each grid's width is ≥98% of the article column** — this is the check that
  catches wasted space, which is the thing the owner actually complained about;
- headings resolve to the display face by computed `font-family`;
- body type ≤16px;
- the infobox's computed `float` is `right` and its left offset from the column
  is >100px (proves it actually floats beside prose instead of stacking).

Measure the article column too and compare it to the reference; a column that
silently collapsed to 620px because of a layout bug looks "sparse" in a way no
amount of restyling fixes.

## Missing imagery

The reference leans on captioned in-game screenshots. When none exist yet, render
an honest placeholder — a token-driven patterned gradient with a glyph and a
dashed inset — that reads as "no capture yet". Do not substitute generated art,
stock renders, or a screenshot of something else; a fake capture is worse than a
visible gap, and for a wiki the no-AI rule usually makes it a hard violation.

**A rotated tile mosaic is the strongest placeholder for card art.** A grid of
token-tinted tiles held at `-6deg` and drifting on a long `alternate` loop reads
as deliberate board art rather than a hole, and it is drawn from CSS so it cannot
be mistaken for a screenshot. Two settings decide whether it works: the tile
*gap* (too tight and the rotated grid resolves as plain diagonal lines) and the
overall `opacity` — at around `.5` it reads as faint hatching, at around `.9` with
saturated token tints it reads as tiles. Put a radial vignette over it so a
centred glyph or label stays legible.

## Animated hero

Game wikis lead with a layered, animated hero rather than a flat band. The
structure is a z-stack — blurred image layer, scrim, particle field, content —
with `overflow:visible` so the glow and particles spill past the hero's bottom
edge onto the page. Replicate it by reading the reference's real rules and
keyframes, never from a prose description of the effect; the full measured
procedure, the declared-vs-used variable trap, and the motion gates are in
`web-design-from-reference` → `references/animated-hero-layers.md`.

Two things specific to a wiki hub:

- **Keep the image slot empty and driven by one variable until a real capture is
  approved.** The documented no-image state is a flat base plus soft radial glows
  (a cool one top-right, an accent one along the bottom), not a dropped-in render.
  Wiring the slot first makes the eventual capture a one-line change.
- **Particles must stay free.** Pure CSS, ~30 elements, `will-change` limited to
  `transform, opacity`, `pointer-events:none`, and fully disabled under
  `prefers-reduced-motion`. A wiki that shares a corpus with a live support agent
  cannot afford a hero that competes with the agent's query path for CPU.

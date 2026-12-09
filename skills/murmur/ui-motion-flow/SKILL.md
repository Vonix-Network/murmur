---
name: ui-motion-flow
description: Use when scroll should drive continuous UI motion.
license: MIT
author: Hermes Agent (round 2 built and reviewed by Grok 4.7, gates re-run by Hermes)
version: 2.0.0
category: creative
---

<!-- provenance: hermes-oro:creative/ui-motion-flow sha256:d58ed52f085c268d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# UI motion flow

## When to Use

Use when a page should move for as long as the reader scrolls, or when entrance
fades are being treated as flow. Copy the mechanics from the reference build at
`C:/Users/Pargon/DEV/ui-motion-lab` (`index.html`, `css/lab.css`, `js/labs.js`).
Do not add a motion library.

## Rules

Normalise each scene to a 0–1 progress and write that number to one custom
property. Drive the property from the scene's own rectangle, not from the raw
page offset.

Measure scroll on a passive listener. Lerp toward the measured progress inside
`requestAnimationFrame` with a factor from 0.10 to 0.20. If a frame arrives late,
apply that same factor once for each missed 16ms slice, capped, so the value
still reaches the target. Do not assign the raw progress to a painted property
inside the scroll handler.

Paint the custom property only with `transform`, `opacity`, `clip-path`, or
`filter`. Do not animate `width`, `height`, `top`, or `left`. Do not use
`transition: all`.

Pin a long scene by making the track taller than the viewport, sticking the panel
to the top, and setting progress to `-rect.top / (rect.height - innerHeight)`,
clamped to 0–1. Keep the stuck panel's content inside that panel. Use
`overflow-x: clip` on the body when a pin is present; `overflow-x: hidden` breaks
sticky.

Count a scrub only from computed style. Sample at least ten scroll positions from
0 to `scrollHeight - innerHeight`. A scrub is an element whose transform or
opacity changes monotonically, takes at least three distinct values, and moves by
at least 12px, 0.08 of scale, or 0.3 of opacity. An `IntersectionObserver` class
that fires once is an entrance. A page whose job is scroll motion needs at least
six scrubs.

Do not let visibility depend on an observer. Under `prefers-reduced-motion:
reduce`, show every animated element immediately. If `IntersectionObserver` never
fires, a timer still reveals elements already in view. Reduced motion is instant,
never absent. A fast scroll or a scroll-restore jump past a viewport leaves every
observer-gated element permanently at opacity 0; that is the defect that reads as
"the page is broken", and measurement catches it in seconds.

Implement that fallback as a rAF-throttled `scroll` + `resize` sweep, not only as a
mount timer: a timer covers only what is already in view, so every section below the
fold stays unrevealed until something scrolls. Sweep elements whose `top` is inside
`innerHeight * 0.94`, and detach the listeners once nothing is pending. Verify by
scrolling once and counting the revealed class (for example 4 of 6 after one scroll),
not by assuming the observer worked — some embedded or occluded frames never fire it.

Declare a `max-width` layout override after the base rule it replaces. A media
query written earlier loses the cascade, and the wide layout stays in force on a
narrow screen.

Give a masked line room for its ink. `line-height` under 1 inside
`overflow: hidden` clips ascenders and descenders at rest, which looks like a
broken font rather than a mask. Pad the mask; do not shrink the type.

Size a scroll-driven counter's window to its own step. A port taller or shorter
than one digit, or a travel that is not an exact multiple of the step, frames a
sliver and reads as a blank or broken readout. Declare one custom property for
the step, use it for the digit height, the port height, and the travel
(`-steps * var(--step)`), and assert that the port contains exactly one digit at
mid-progress.

Do not leave a distribution rule holding a panel together. `justify-content:
space-between` on a tall grid cell pushes the content to the floor and leaves a
void that a section-level gap check will not flag. Centre the content, or give
the panel real content per band.

A gate that samples lerped values must wait for convergence, not for a fixed
duration. Sample until the signature is unchanged across three consecutive
polls with a ceiling well above the lerp's settling time; a 1.7s cap against a
0.16 lerp on a tall mobile document records mid-flight values and fails
intermittently. Run the gate twice and demand identical verdicts before
trusting it.

Make a state change travel between its two layouts. Measure, swap, invert, and
play the delta off. Do not teleport.

Stagger grouped children by 40–90ms. Do not fade the group as one slab.

Ease entrances with `cubic-bezier(.16,1,.3,1)` and state changes with
`cubic-bezier(.4,0,.2,1)`. Reserve linear interpolation for progress and
continuous rotation.

Match duration to distance. A few pixels is about 120ms. A panel is 400–600ms. A
cinematic crossfade is 1200ms or more.

Respond on pointer-down before the outcome is known. Mask the wait with a
skeleton that uses the real layout.

Give the page weight with a small parallax, a cursor that lerps behind the
pointer, and a progress mark tied to the same normalised value.

Leave one deliberate anti-pattern labelled as such when the page teaches. A
width-based bar beside a transform-based bar is worth more than another
paragraph explaining the difference.

## Composition is a gate, not a taste call

A motion gate that only measures transforms passes on a page an owner calls
broken. The measured dimension is not the whole product. Gate the visible defects
too, at 1440x900 and 390x844, on a settled page:

- clipped text: rendered ink (per text node, `Range.getBoundingClientRect()`)
  leaving its nearest clipping ancestor's padding box
- overlapping interactive elements
- dead controls: a `button`, `summary` or in-page anchor whose click changes
  nothing measurable within ~600ms
- contrast per text style against its resolved background (4.5 normal, 3.0 large)
- empty layout cells (a grid whose cell count does not match its item count)
- vertical dead bands wider than the section spacing token

The full definitions, thresholds and the negative-control recipe are in
`the `visual-acceptance-checks.md` reference (unavailable in this tree; do not attempt to load it)`.

Open the screenshots yourself. Render every section at both viewports plus five
evenly spaced progress frames (`scripts/cdp-shots.mjs`), then look at all of them
before calling the page finished. A defect list built from numbers alone reliably
misses the composition faults a human sees in the first two seconds.

Keep a pre-fix copy of the tree and run the visible-defect gate against it. Every
check claimed fixed must fail there for the named reason.

### Composition pitfalls

- Nine cards in a five-column grid renders a blank tenth tile. Change the column
  count or the item count; never ship the orphan cell, because it reads as an
  unfinished card no matter how good the type is.
- A horizontally translated strip inside a pin must hide or absorb its cut edge
  (mask fade, snap points, a partial-card affordance). A card sliced mid-word
  reads as a bug, not as framing.
- Anchor the elements inside a tall panel to a shared baseline. One item
  bottom-aligned in an otherwise top-aligned row reads as stranded, not minimal.
- Hint text, grid lines and axis labels sit near the surface colour, so they need
  their own token and their own contrast measurement. They are the first thing to
  become invisible on a dark theme.
- Measure motion in headless Edge over CDP, never in a backgrounded or offscreen
  tab: rAF and CSS transitions are throttled there, every delta reads zero, and a
  working page looks dead. Zero-delta readings from a hidden tab are an artifact,
  not a defect.

## How to verify

From `C:/Users/Pargon/DEV/ui-motion-lab`:

```
node tools/scrollgate.mjs
```

The script launches Edge headless on port 9222, writes
`evidence/scrollgate-1440x900.json` and `evidence/scrollgate-390x844.json`, and
prints PASS or FAIL for G1–G6. Exit 0 means every gate passed.

Run these gates in the **foreground**. Launched as a background job with
redirected stdout they die on `stdin is not a tty` and exit 1 with no gate
output at all, which reads exactly like a failing gate; a failure you cannot
attribute to a named check is a harness failure, not a page defect.

```
node tools/scrollgate.mjs --root C:/Users/Pargon/DEV/ui-motion-lab-baseline-r1 --baseline
```

That run must fail G2. A tree with fewer than six monotonic scrubs is not
scroll-driven, whatever its entrance fades do. Do not edit the baseline tree.

A gate that has never failed has not been shown to detect anything: keep the
failing predecessor run beside the passing one.

Rendered evidence, no dependencies:

```
node <skill>/scripts/cdp-shots.mjs --page file:///C:/Users/Pargon/DEV/ui-motion-lab/index.html --out evidence/after
```

Launches Edge headless over CDP, writes `sec-<id>.png` for every `section[id]`
and `.lab[id]` plus `p000/p025/p050/p075/p100.png`, at 1440x900 and 390x844.
Then look at them.

## Support files

- `the `visual-acceptance-checks.md` reference (unavailable in this tree; do not attempt to load it)` — the six visible-defect checks with
  measurement method, thresholds, and how to prove them on a pre-fix snapshot.
- `scripts/cdp-shots.mjs` — dependency-free screenshot sweep at two viewports.

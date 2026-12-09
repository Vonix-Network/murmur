---
name: layered-canvas-animation
description: Build stacked canvas/WebGL scenes that stay smooth.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: creative
---

<!-- provenance: hermes-oro:creative/layered-canvas-animation sha256:a571b03fc5f78107; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Layered canvas animation

## When to Use

Use when a UI needs an animated scene that carries real data — a particle field, a
force graph, a HUD with live telemetry, a voice orb — and especially when the owner
says it looks flat, hands you a reference animation to match, or asks for
**detailed but not laggy**. Also load it before promising any frame rate.

Skip it for a static diagram, a CSS transition, or a scene with a handful of elements
where one canvas is obviously enough.

## Decide the layer split before writing a renderer

One renderer cannot serve both roles, and trying to force it produces a worse version
of each:

| Role | Capability needed | Use |
|---|---|---|
| Field, dust, glow, millions of fine points | Fill rate, GPU | **WebGL**, one attribute per point |
| Discrete labelled objects, edges, hit-testing, text | Per-object identity | **canvas 2D** on top |

Stack them. Put the WebGL canvas at z-index 0, a transparent 2D canvas above it, and
share one camera so a drag moves both and the two can never disagree about where
things are. A WebGL point cloud cannot label a node; a 2D canvas cannot afford 100k
points at 60fps.

**A lower layer that paints an opaque background erases the layer above it.** The
2D layer was originally standalone and filled the canvas with a vignette + its own
starfield; stacked, that painted straight over the particle field. Gate the
background on whether the element carries the stacked class, and drop your own
additive glow to a fraction rather than removing it (the nodes still want a centre).

## One loop owns the frame

Never let each renderer run its own `requestAnimationFrame`. Measured on a
three-renderer page: independent loops = **22 fps**, one loop driving all of them =
**smooth**, because every loop redraws a full-size canvas and the compositor has to
resolve all of them each frame.

Give every renderer two seams instead of a loop:

```js
renderer.setLooping(false);   // disable its internal rAF chain
renderer.frame(now);          // advance camera, draw one frame
renderer.cameraMoved();       // did anything actually change?
```

Then the stage owns exactly one chain:

```js
function tick(now) {
  if (now - lastDraw >= 19) {                    // ~50fps is plenty for a field
    if (dust.progress() < 1 || nodes.cameraMoved()) {
      dust.frame(now); nodes.frame(now);
      lastDraw = now;
    }
  }
  raf = requestAnimationFrame(tick);
}
```

### The loop skipping still frames means you now owe explicit repaints

It is the biggest single win and it creates a class of blank-canvas bugs. Anything
that changes state **without moving the camera** no longer paints. Add a `repaint()`
that calls `frame()` once outside the loop and invoke it for every such event:

- **resize** — reallocating a canvas backing store blanks it
- **new data** — node count changed, camera still
- **reset / respawn** — camera snaps to a target with zero delta
- **pane reopened**

Symptom if you forget: a correct, populated scene that is completely black until you
drag it.

### Stop the loop when the surface is hidden

A closed pane must not keep a WebGL context drawing. Kill the loop on close. That in
turn means **reopening must restart it** — an early-return guard like
`if (loaded) return;` on the open path leaves a frozen image that still passes every
visual check (see the fps trap in `raw-cdp-ui-inspection`: a still frame measured 79
fps).

## Never allocate per frame

Gradients, paths, and typed arrays are cheap to *use* and expensive to *build*.

- **Cache gradients** keyed on the geometry that produced them
  (`{w, h, grad}`), invalidated on size change. Two full-canvas
  `createRadialGradient` calls per frame for backgrounds that never change was the
  single most expensive thing the 2D layer did.
- **Cache per-colour sprites** — rasterise a radial-gradient glow once at the largest
  size used, then `drawImage` it scaled. Rebuilding a gradient per particle is
  quadratic pain.
- **Hoist projection arrays** out of the draw loop; sort in place on a reused array.

## Capability-detect, do not assume a GPU

A headless browser, a VM, a remote desktop and a locked-down workstation can all fall
back to a **software rasteriser** — correct output, roughly an order of magnitude
slower on fill. Detect it at startup and scale the workload instead of stuttering:

```js
const dbg = gl.getExtension('WEBGL_debug_renderer_info');
const renderer = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : '';
const software = /software|swiftshader|llvmpipe|basic render/i.test(renderer);
```

Then size the point count from it (e.g. 9k software / 45k small viewport / 100k
hardware). **Do not pass a count down from the caller** — only the layer that holds
the GL context can see the renderer string, so a count chosen a level up is a guess
that overrides the detection.

Also size by **area**, not a flat number: a pane of 100k additive points saturates to
one white smear, because the core blows out before the arms have pixels to resolve.

## A shader point cloud: the details that make it read as depth

- **Round the square point in the fragment shader** (`length(gl_PointCoord - 0.5)`,
  `discard` beyond 0.5, `pow(smoothstep(...), n)` for the glow). Untreated square
  points are the most obvious tell of a cheap scene.
- **Additive blending** (`SRC_ALPHA, ONE`) with `depthWrite` off produces the bright
  core and overlapping-dust glow with no post-processing pass.
- **Perspective size and alpha by depth**, clamped at both ends. Without the upper
  clamp the core becomes a white smear; without a lower floor, far particles clip to
  black and the disc reads as a hole.
- **Differential rotation** (`angle = t * spin / (k + radius)`) is what makes it a
  galaxy rather than a rotating photograph — inner matter orbits faster and the arms
  shear.
- **Seeded PRNG, not `Math.random()`.** A field that reshuffles on every reload
  cannot be compared, reviewed, or iterated on.

## Spawning as an effect, not a fade

When the brief is "watch it form", release particles from a common origin over a
window rather than fading the whole thing in. A per-particle seed staggers the
release (`t = clamp((progress - seed*0.55) / 0.45, 0, 1)`, then smoothstep), so the
structure unwinds outward. Biasing seeds toward early (`pow(rand, 1.5)`) establishes
the shape first and then fills it.

A global fade reads as a loading spinner; a linear reveal reads as a wipe. Give the
effect a **Respawn** control so it can be replayed on demand, and have respawn reset
the progress clock *and* make sure the loop is running.

## Interaction and accessibility

- Put pointer handlers on the **top** canvas only and forward identical deltas to both
  layers. Two independent cameras drift apart the moment either drops an event.
- Auto-orbit must stop the instant the user touches it, or the drag fights the
  animation.
- Every gesture needs a key equivalent — arrows orbit, `+`/`-` zoom, `0` reset, space
  toggles spin — because a one-handed operator cannot drag.
- Honor `prefers-reduced-motion`: skip the auto-orbit, snap easing, and start the
  spawn already complete.
- A `role="img"` canvas needs an `aria-label` that states the interaction, not just
  the subject.

## Verify with numbers, in this order

1. **Renderer string** — quote it beside every frame-rate figure, or a hardware
   benchmark silently becomes a software one.
2. **Frame rate** with a synchronous global counter, measured in three passes: both
   layers, layer A only, layer B only. That attribution names the culprit; one
   end-to-end number cannot.
3. **Paint proof** by screenshot analysis, not `gl.readPixels` after composite
   (returns zeros on a canvas that is visibly drawing).
4. **Motion proof** by two screenshots a second apart hashing differently — an fps
   counter measures the compositor, not your renderer.
5. **Round-trip the states**: open → close → reopen must restart; resize must not
   blank; respawn must animate.

Report the software-only figure as a **floor**, and say plainly that hardware will be
denser. Never present a SwiftShader number as what the owner's machine will do.

## Pitfalls

- **Two rAF chains halve both.** Always one.
- **A still frame passes an fps probe.** Prove motion separately.
- **Gradient allocation per frame** is the usual hidden cost; cache on geometry.
- **Opaque background in a lower layer** erases the layer above it.
- **Skip-still-frames without explicit repaints** blanks the scene on resize, new data,
  and reopen.
- **Stopping the loop on close without restarting on open** freezes a correct scene.
- **A flat particle count** over-saturates a small pane and stutters on software GL.
- **`Math.random()` layout** makes the field unreviewable across reloads.

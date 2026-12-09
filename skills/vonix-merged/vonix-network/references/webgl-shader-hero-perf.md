# WebGL shader hero perf playbook (Astro + React + ogl)

When a Vonix marketing-site page feels laggy and the suspect is a full-screen
WebGL shader (Lightfall, AmbientMist canvas, MagicRings, etc.), Astro is
almost never the bottleneck — it ships ~0 JS for the static shell. The cost
sits in the fragment shader running for every screen pixel every frame.

This file is the optimization checklist that landed on `Lightfall.jsx`
(2026-06-21). Apply the same pattern to any future WebGL hero before
reaching for "rewrite the effect."

## Diagnostic-first

Before touching shader code, ask:

1. What's the effective pixel count? `window.devicePixelRatio * width * height`.
   Retina/4K easily hits 10M+ fragments per frame.
2. What's the frame budget? `fpsCap` of 60 = 16.6 ms. A 144 Hz monitor with
   no cap is paying 144× shader cost for visually-identical motion.
3. Is the canvas STILL rendering when the user scrolls past it? Open DevTools
   → Performance, scroll down, watch GPU activity. If it's still active,
   IntersectionObserver-pause is the single biggest win.

## The 7-point playbook

Each item is independently valuable. Apply all that fit.

### 1. Cap `dpr` at 1.5

```js
new Renderer({
  dpr: Math.min(window.devicePixelRatio || 1, 1.5),
  ...
})
```

For glowy/soft effects the visual difference vs `dpr=2-3` is imperceptible.
The win is 4–9× fewer fragments per frame on Retina/4K.

### 2. `antialias: false` on full-screen triangles

```js
new Renderer({ antialias: false, ... })
```

A fullscreen triangle has no geometry edges. MSAA is doing nothing and
costs context-creation overhead + extra memory bandwidth.

### 3. Use GPU derivatives instead of manual screen-space derivatives

If the original shader calls an expensive function multiple times to
approximate `dFdx`/`dFdy`:

```glsl
// SLOW — three raymarches to fake derivatives:
vec2 c0  = sceneC(C,             r);
vec2 cdx = sceneC(C + vec2(1,0), r);
vec2 cdy = sceneC(C + vec2(0,1), r);
vec2 dCx = cdx - c0;
vec2 dCy = cdy - c0;

// FAST — one raymarch + GPU-provided derivatives:
vec2 c0  = sceneC(C, r);
vec2 dCx = dFdx(c0);
vec2 dCy = dFdy(c0);
```

Enable on WebGL1 via the extension:

```glsl
#extension GL_OES_standard_derivatives : enable
```

```js
try { gl.getExtension('OES_standard_derivatives'); } catch (_) {}
```

Harmless on WebGL2 (extension is core).

Lightfall went from 3 raymarches per pixel → 1 = ~3× shader cost cut, zero
visual change.

### 4. Pause when offscreen (IntersectionObserver)

```js
const visibleRef = useRef(true);
const io = new IntersectionObserver(
  (entries) => { visibleRef.current = entries[0].isIntersecting; },
  { threshold: 0.01 }
);
io.observe(container);

// in rAF loop:
if (!visibleRef.current) return; // skip render, keep loop running for resume
```

Massive: shader pays nothing while the user is reading the rest of the page.

### 5. Pause on hidden tabs (`visibilitychange`)

```js
const tabVisibleRef = useRef(true);
const onVis = () => { tabVisibleRef.current = !document.hidden; };
document.addEventListener('visibilitychange', onVis);
```

Same skip in the rAF loop. Free perf on backgrounded tabs.

### 6. FPS cap

```js
const minFrameMs = fpsCap > 0 ? 1000 / fpsCap : 0;
// in loop:
if (minFrameMs > 0 && (t - lastRenderRef.current) < minFrameMs - 1) return;
lastRenderRef.current = t;
```

Cap at 60. The `-1 ms` slop accounts for rAF scheduling jitter — without it
you intermittently miss a frame and end up at 30 fps.

### 7. Runtime-knob ref pattern

Original code put every tunable prop in the `useEffect` dep array:

```js
useEffect(() => { /* build renderer */ }, [speed, glow, twinkle, mouseRadius, ...]);
```

This tears down + rebuilds the WebGL context on every prop tweak. Move
runtime knobs to a ref + per-frame uniform write; leave only "heavy"
deps (`dpr`, `colors`, `streakCount`) on the rebuild path:

```js
const runtimeRef = useRef({ speed, glow, twinkle, ... });
useEffect(() => { runtimeRef.current = { speed, glow, twinkle, ... }; },
          [speed, glow, twinkle, ...]);

// in rAF loop:
const rt = runtimeRef.current;
uniforms.uSpeed.value = rt.speed;
uniforms.uGlow.value = rt.glow;
// ...
```

## Mandatory: `prefers-reduced-motion` + WebGL-fail fallback

Bail and return early when reduced-motion is requested:

```js
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
if (reduce) return;
```

Wrap the `new Renderer(...)` in try/catch and return early on failure — old
GPUs, headless browsers, integrated graphics blacklists all hit this.

The container CSS provides a static gradient fallback that ships visually
close to a paused frame of the shader:

```css
.lightfall-container {
  background:
    radial-gradient(ellipse 70% 55% at 30% 20%,
      rgba(167, 139, 250, 0.18) 0%,
      rgba(124, 58, 237, 0.08) 35%,
      transparent 70%),
    radial-gradient(ellipse 60% 45% at 75% 80%,
      rgba(192, 132, 252, 0.14) 0%,
      rgba(124, 58, 237, 0.06) 35%,
      transparent 70%),
    #0A0716;
}
```

Without this, reduced-motion users + WebGL-fail users see an empty black box.

## Verifying perf wins

1. `cd /var/www/VonixNetworkHome-v13-work && PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build` — must complete clean.
2. `chmod -R a+rX /var/www/VonixNetworkHome-v13-work/dist` — perms gotcha (see main SKILL.md).
3. Open https://vonix.network in Chrome DevTools → Performance.
4. Record a 5s capture. Check:
   - GPU bar drops to ~0 while scrolling past the hero.
   - Frame times settle at ~16.6 ms (60 fps cap).
   - No tear-down/rebuild on prop tweaks (try changing speed via React devtools).

## When NOT to apply

- **Pure-CSS animations** (keyframes, transforms). These are GPU-composited
  and already cheap. The 7-point playbook is for WebGL/Canvas2D heat.
- **Three.js scenes with real geometry.** `antialias: false` is wrong there —
  edges actually need AA. dpr cap still applies.
- **Effects where DPR matters visually** (text, hard edges, fine line art).
  Cap higher (1.75 or skip the cap), or use canvas2D `imageSmoothingQuality`.

## Class lesson

When the operator says "the site feels laggy," the answer is almost never
"rewrite the framework." Astro is fine. React is fine. The pattern is:

1. **Measure pixel count × frame rate × shader complexity** — that triangle
   is where 95% of perceived lag lives on a marketing site with WebGL.
2. **Cap each axis to what the human eye can actually use** — 60 fps,
   1.5× DPR, IntersectionObserver-paused offscreen.
3. **Don't rebuild the GL context on runtime tweaks** — that's a React
   hooks-mental-model bug, not a graphics problem.

The Lightfall rewrite (2026-06-21) hit ~5–8× faster end-to-end with
zero visual change, no shader-design changes, no library swap.

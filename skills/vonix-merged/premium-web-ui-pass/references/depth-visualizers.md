# Hand-written 3D visualizers (galaxy / knowledge graph)

When the owner sends a reference of a **3D node galaxy or force field** and asks for
"galaxy like 3D visualizers," the deliverable is a real projected 3D scene, not a
2D graph with a vignette behind it. This is the build that reads as depth.

## Choose canvas 2D first

If the project has no bundler, WebGL is the wrong first move: it is the only thing
in the tree that would need a shader build step, and the visual quality difference
at a few hundred nodes is marginal. Canvas 2D with a **cached radial-gradient
sprite composited with `globalCompositeOperation = 'lighter'`** gives the glow and
the bloom, and a few thousand quads sit comfortably inside its budget.

Pre-rasterise the glow once per colour into an offscreen canvas and scale it down at
draw time. Building a `createRadialGradient` per node per frame is the dominant cost
at high node counts, and it is pure waste because the gradient never changes.

```js
var SPRITE_PX = 64;            // large enough that scaling down never bands
var sprites = Object.create(null);
function spriteFor(colour) {
  if (sprites[colour]) return sprites[colour];
  var c = document.createElement('canvas'); c.width = c.height = SPRITE_PX;
  var g = c.getContext('2d'), h = SPRITE_PX / 2;
  var grad = g.createRadialGradient(h, h, 0, h, h, h);
  grad.addColorStop(0, colour);
  grad.addColorStop(0.22, withAlpha(colour, 0.85));
  grad.addColorStop(0.5, withAlpha(colour, 0.22));
  grad.addColorStop(1, withAlpha(colour, 0));
  g.fillStyle = grad; g.beginPath(); g.arc(h, h, h, 0, Math.PI * 2); g.fill();
  return (sprites[colour] = c);
}
```

## The camera maths that actually works

Yaw then pitch, then a focal-length projection. Three details decide whether it
looks right or breaks:

```js
function project(p, cam, w, h, focal) {
  var cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
  var cx = Math.cos(cam.pitch), sx = Math.sin(cam.pitch);

  var x1 = p.x * cy + p.z * sy;      // yaw about Y
  var z1 = -p.x * sy + p.z * cy;
  var y2 = p.y * cx - z1 * sx;       // pitch about X
  var z2 = p.y * sx + z1 * cx;

  var depth = z2 + cam.dist;
  if (depth < 0.06) return null;     // NEVER divide by a small/neg depth

  var k = focal / depth;
  var m = Math.min(w, h) * 0.5;      // keep the projection isotropic
  return { x: w * 0.5 + x1 * k * m, y: h * 0.5 + y2 * k * m, depth: depth, k: k };
}
```

- **Clamp `depth` and skip the node.** Without the guard, a node behind the camera
divides by a near-zero or negative depth and flings across the canvas.
- **Multiply by `min(w,h) * 0.5`, not by `w`.** Using width alone stretches the scene
horizontally in a wide pane.
- **Derive size from depth, clamped.** `near = clamp(2.4 / depth, 0.18, 2.6)`; then
`dot = base * near` and `glow = dot * 7.2`. Clamping stops the core becoming one
white smear when the camera is close.

## Painter's algorithm, and the two-pass glow

Project every node once per frame into an array, then sort indices by depth
descending and draw far-to-near. Two separate passes matter:

1. **Edges first**, all of them, in one `'lighter'` pass, with alpha and line width
scaled by `1/depth`. Fade with something like `clamp(1.25 / (avg*avg), 0.04, 0.5)`
so distant edges almost vanish.
2. **Nodes** in depth order, each as sprite-then-dot, both in `'lighter'`.
3. **Labels last**, and only for the nearest ~14. Labelling every node is noise; the
owner reads this as a shape first. Draw a dark rounded backing rect under each label
so text survives sitting over a bright arm.

A midpoint lift on edges (`quadraticCurveTo` with a few px normal offset) is what
separates a field from a wireframe.

## Layout must be deterministic, or the view is unnavigable

A galaxy that rearranges on every reload cannot be discussed, compared, or reviewed.
Derive jitter from a **hash of the node id**, never `Math.random()`:

```js
function hash01(str) {           // FNV-1a, returns [0,1)
  var h = 2166136261;
  for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = (h * 16777619) >>> 0; }
  return h / 4294967296;
}
```

Logarithmic spiral, four arms, radius from normalised index, degree pulling nodes
inward so the most-connected sit bright at the core:

```js
var ARMS = 4;
var t = n === 1 ? 0 : i / (n - 1);
var pull = degree / maxDegree;                  // 0..1
var radius = (0.10 + Math.pow(t, 0.55) * 1.02) * (1 - pull * 0.28);
var angle = (arm / ARMS) * TAU + radius * 3.15 + (j2 - 0.5) * 0.42;  // the twist
var x = Math.cos(angle) * radius, z = Math.sin(angle) * radius;
var y = (j3 - 0.5) * 2 * (0.075 * (1 - t * 0.72));   // disc tapers outward
```

Three arms reads as a triangle; five collapses arm separation at the core where
most nodes sit. Four is the value that works. Taper the disc thickness outward or
the rim reads as a blob rather than a disc.

## Prove it is 3D and not a still image

A screenshot of a galaxy proves a galaxy was drawn once. To prove it is a live 3D
scene, drive an orbit gesture and compare the two captures by hash:

```js
c.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, clientX:r.left+200, clientY:r.top+200, pointerId:1}));
c.dispatchEvent(new PointerEvent('pointermove', {...opts, clientX:r.left+300, clientY:r.top+230}));
c.dispatchEvent(new PointerEvent('pointerup',   {...opts, clientX:r.left+300, clientY:r.top+230}));
```

Identical hashes mean the view did not move. Also assert painted ink, not just
presence — read `getImageData` alpha for a bounded region and require a non-trivial
count (a canvas element with zero painted pixels passes every DOM check):

```js
var d = ctx.getImageData(0, 0, Math.min(cv.width, 500), Math.min(cv.height, 500)).data;
var ink = 0; for (var i = 3; i < d.length; i += 4) if (d[i] > 0) ink++;
```

## Accessibility and one-handed control are part of the spec

- `canvas.setAttribute('tabindex', '0')` and a key map: arrows orbit, `+`/`-` zoom,
  `0` reset, space toggles auto-orbit. Every pointer gesture needs a key equivalent.
- Under `prefers-reduced-motion: reduce`, disable auto-orbit and set the camera ease
  factor to 1 so transitions snap rather than glide.
- **Auto-orbit must stop the instant the user interacts.** A drag fought by an
  animation feels broken. Set `auto = false` on pointerdown, wheel and any key orbit.
- Pointer capture on drag, released in `pointerup`, so a drag that leaves the canvas
  does not stick. Wrap `releasePointerCapture` in try/catch — it throws when the
  pointer already released.

## Node count is data, not a defect

A sparse galaxy beside a 991-node reference is a data-volume difference, not a
renderer failure. Say so plainly and name the knob (the graph root the server scans)
rather than tuning the layout to fake density.

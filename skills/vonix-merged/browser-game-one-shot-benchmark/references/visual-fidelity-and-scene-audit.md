# Visual fidelity and scene auditing

Why a procedurally-built 3D scene looks wrong even when every module works, in
the order the fixes actually move the needle. Read this when a render is judged
"broken" or "too bright" rather than when a build fails.

## Render pipeline traps

These are the ones that produce "nothing I change has any effect".

### Tone mapping is silently disabled by rendering into a float target

`renderer.toneMapping = ACESFilmicToneMapping` applies during the **final output
encode**. Render the scene into a `HalfFloatType` WebGLRenderTarget (required for
bloom to have range) and that encode never happens, so `toneMappingExposure` is
inert: 0.82 and 1.25 produced byte-identical luminance. Apply ACES and the linear
→ sRGB conversion **inside the composite shader**, and set
`renderer.toneMapping = NoToneMapping` plus
`outputColorSpace = LinearSRGBColorSpace` so it is applied exactly once.

```glsl
vec3 aces(vec3 x) {            // Narkowicz fit
  return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0);
}
```

Symptom to recognise: you change exposure and the measured luminance does not
move. That is not a subtle grading difference, it is the pipeline not running.

### `MeshBasicMaterial` ignores tone mapping entirely

Five ceiling fixture discs in `0xfff6e0` unlit pinned themselves to pure white
and bloomed the room to **38% blown-out pixels**. An unlit material is literally
"this colour, always" — no exposure, no tone curve, no grading. Ceiling fixtures,
lamps, lit windows and neon all belong on an **emissive** Standard material
(`emissive`, `emissiveIntensity`), which participates in the pipeline and glows
without clipping.

### Bright albedo is the real cause of a "washed out" floor

A floor authored at 238/255 white under hemi 3.4 + sun 3.6 + ambient 1.15 reads
as a light source. Fix the **albedo at the source**, not the lights: restaurant
tile belongs around 74–104 base, asphalt 88, plaster 150. Add per-tile checker
variance (`(tx+ty)%2 ? 0.88 : 1.04`) — a uniform field looks flat AND reads
brighter than the same value with variation.

### A colour-keyed surface map breaks when the palette changes

A hardcoded `if (c === 0xd8d6cd) return 'tile'` silently dropped the pizzeria
floor out of texturing when the palette value was retuned for exposure, and the
surface reverted to flat paint with no error. **Derive the colour→surface lookup
from the palette object itself** at module load:

```js
const PALETTE_SURFACE = (() => {
  const m = new Map();
  const add = (keys, surface) => keys.forEach(k =>
    PALETTE[k] !== undefined && m.set(PALETTE[k] >>> 0, surface));
  add(['tile'], 'tile');
  add(['sidewalk', 'concrete'], 'concrete');
  add(['grass', 'grassDark'], 'grass');
  return m;
})();
```

A palette edit then cannot untexture a surface, and `sidewalk` cannot be mapped
to the bright interior tile surface (which is how an outdoor spawn rendered as a
glaring white forecourt).

## The camera was the "empty room"

"The room looks like an empty void" was not missing geometry — every prop was
placed. The third-person camera orbited **11 m back and 6.4 m up in a 5.6 m
room**, so it sat above the roofline looking down at bare floor. Interior scale:
~7 m back, ~4.1 m up, aimed 2.5 m ahead at chest height. Symptom to recognise:
you can see lots of floor and almost no props, and the UI reports the room is
full of customers.

Also check the **spawn point** against the walls: a player spawning at `z=26`
for a building whose front wall is at `z=20` is standing in the street. Server
and client defaults must both match the intended interior.

## Detail passes that pay for themselves

- **Procedural albedo + normal + roughness**, generated into canvases and
  Sobel-differenced from a height field. This is where "greybox" becomes
  "material": brick mortar, wood grain, brushed steel, tile grout, fabric weave,
  crust char, corrugated cardboard.
- **PBR presets by surface kind**, not one material for everything: paint is
  rough/non-metal, steel is smooth/metal, glass is smooth/transmissive.
- **Skeletal animation over pivot rotations.** Boxes rotated on pivots read as
  programmer art regardless of lighting quality. A 7-bone humanoid with
  authored `AnimationClip`s (idle/walk/run/carry/drive/use), cross-faded by
  speed, is the single biggest "feels like a real game" step after lighting.
- **HRTF positional audio**: `PannerNode` with `panningModel='HRTF'` plus a
  generated convolution reverb, and an `AudioListener` whose forward vector comes
  from the camera yaw. A `StereoPanner` balance knob does not move the field when
you turn.

## Measure brightness, do not argue about it

A repeated "floor too bright" argument across several rounds was settled by
sampling a band of the screenshot and reporting mean/median/p90/blown-percent.
Targets for a well-lit interior floor: **median 70–120, blown <1%**. Keep the
sampler as a tool so every subsequent change is a number, not an impression.

Beware the reverse error: after fixing the real cause, luminance fell to 57 and
the scene was merely dark. Exposure belongs at a value driven by the *enclosed*
(brightest) case, with the grade's soft shoulder doing highlight protection.

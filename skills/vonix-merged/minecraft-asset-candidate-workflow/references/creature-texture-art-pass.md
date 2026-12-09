# Creature texture art pass — closing the "soulless" gap after the gates are green

A creature model can pass every geometry gate (attachment volume, membrane coverage, isolated cubes, wingspan
ratio, spread, pitch, core luma) and still read as a soulless toy. That gap is almost always **texture and surface,
not geometry** — and no gate in the harness measures it. Run this pass on a **fork** of the shipped candidate; it is
pure repainting plus, at most, small feature edits.

## Diagnosis axis: compare against a commercial reference model

Put the candidate in-game screenshot beside a reference creature (a commercial dragon mod, a shipped boss) and score
these five, because they are what separates "designed" from "assembled":

1. **Value zones.** A designed creature has **four** distinct values plus a complement (e.g. cream belly, lit head,
   mid body, dark pattern, plus a complementary accent). A failed one has two tones close enough that the whole
   silhouette collapses into grey-brown mud at 40 blocks. Count the zones; if it is two, that is the bug.
1a. **Noise frequency, not zone count, is what actually produces the mud.** Procedural per-pixel speckle is the
   usual cause when the palette looks fine on paper: at 16-32 texels per limb, mip-mapping averages it into one flat
   grey before the player is close enough to see the detail. Quantise the noise to a 4x4 cell (one value per cell,
   `hash(x//4, y//4)`) and keep the dark/mid/light bands far apart; then the survivor at distance is the value
   hierarchy, which is what you designed. Diagnose by measuring luma bands in the atlas quartiles — three or more
   distinct bands is the floor for a boss texture, and a two-tone atlas will read as mud no matter how carefully it
   is painted.
2. **Pattern.** Commercial assets carry wing venation and irregular spots, banded belly, mottled head scales. Failed
   ones are **one flat fill per material** — and any identity word in the name (ash, ember, frost) is absent from the
   surface entirely.
3. **Silhouette rhythm.** head → arched neck → deep chest → narrow waist → heavy haunch → whip tail. A failure is a
   **tube**: neck, torso and tail on one axis at one thickness. At thumbnail size that reads as a log with fins.
4. **Pose.** Head oriented at the player, weight forward, legs gathered. "Model standing in the world" vs "creature
   reacting to you".
5. **Surface response.** Edges charred, worn faces lighter, contact shadow under feet, glow falloff around the core.
   Flat per-face fills with hard voxel edges are the tell.

## Pass order (highest value first, render and look after each)

1. **Texture only (~80% of the perceived gap, zero geometry risk).**
   - Belly/back split with a **deliberate** seam line along the flank (light cream/ash underside, dark slate back).
   - Scale rows along the body and tail: alternate row value by >=12 luma, dark seam between rows, short vertical
     ticks offset per row so it reads as grain rather than stripes.
   - Membrane: veins fanning from the leading edge with **varying slope per column** (parallel lines read as print),
     irregular lighter blotches, a rim-light on some blotches, darker rim where skin meets the strut.
   - Plates/horns: char feathering in the 1-2 px at every edge, brighter worn face, soot darkening on up-faces.
   - Ember flecks near the spine, and a **quadratic glow falloff on the chest plates around the core** (bright centre
     plus two dimmer rings), so the core reads as a light source rather than paint.
   - Keep the gates honest: membrane luma >= 1.30x strut luma, core still >= 1.6x every non-bone surface.
2. **Head.** 1.6-1.8x torso width, brow ridge over each eye, jaw line with teeth, dark socket + bright pupil,
   segmented horns. The face is the last thing to read and the first thing a viewer looks for.
3. **Silhouette rhythm.** Arch the neck, narrow the waist, widen the haunches, thin the tail tip. Re-check the ratio
   and pitch gates afterwards — these edits move them.
4. **Pose.** Head toward the viewer, legs gathered, 6-10 degrees of left/right wing asymmetry so it is not a mirror.

## UV traps that make texture work look like nothing happened

- **A shared UV swatch makes per-cube painting impossible.** Builders often point every membrane cube at one uv
  origin (e.g. `(0, 0)`) and reuse a small swatch to save atlas space. Consequences: all membrane samples the same
  corner patch, the wing reads as one flat colour, and an art pass that paints per cube overwrites itself 110 times
  and changes nothing visible. Detect it before painting:
  ```python
  from collections import Counter
  c = Counter((c['uv'][0], c['uv'][1], *c['size']) for b in geo['bones'] for c in b.get('cubes', [])
              if tag(b, c) == 'membrane')
  print(c.most_common(5))     # one island used by many cubes == shared swatch
  ```
  Fix by allocating a **distinct UV island per membrane cube** in the builder (a shelf packer over `2w+2d` by `d+h`
  footprints, 1024x1024 is usually enough), then paint each island once. Painting the single shared island works only
  if the whole membrane is meant to share one gradient.
- **1-unit-thick cubes are seen from their up/down faces.** For a membrane cube of size `4 x 1 x N`, the side faces
  are `1` px tall — a painter that skips faces shorter than 2 px silently skips the entire visible surface. Paint the
  `up`/`down` faces (`w x d`).
- **Rim-light the plates or they will not read as plates.** A single lighter texel row on each plate edge is what
  separates armour from a slab; without it a dark plate material is indistinguishable from dark hide at any distance.
- **Do not trust the renderer's face order blind.** Verify which rect a face name maps to by painting one face a
  screaming colour and rendering once; a whole pass aimed at the wrong rects looks like a paint failure.

## Variants are not art

Colour-shifting a flat texture yields six flavours of the same soullessness. Ship a variant set only after the base
texture carries zones and pattern; otherwise the variants just multiply the failure and cost review time.

## Safety rails for the pass itself

- **Fork, do not mutate.** Copy the accepted candidate to `<name>-art-<author>` and work there; the shipped
  `models/.../preview` and asset hashes must stay byte-identical so a bad pass costs nothing.
- **Tag a rollback point first.** Commit the shipped state and tag it (e.g. `rollback-pre-art-pass`) before the first
  experimental edit, and commit the forks early. The owner will ask whether a rollback exists — answer with the tag,
  the commit hash and the hash comparison, not with reassurance.
- **Never install a pass into the mod/pack before the owner has seen it rendered.** Texture passes stay in the fork
  until approved; the shipped jar keeps the accepted texture hash.

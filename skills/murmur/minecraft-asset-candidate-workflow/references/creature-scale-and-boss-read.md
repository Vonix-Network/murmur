# Scale, boss-read and procedural authoring for blocky creatures

Depth for the creature-model section. Read this before authoring a creature generator yourself, before declaring an
entry "passing", and whenever an owner says a model "doesn't read as a boss".

## 1. Scale is a gate, and it is the one everybody skips

A creature can pass every geometry gate and still be a mob: the best entry of a seven-model bake-off measured
**76 model units = 2.38 blocks tall** next to a 2-block player. Nothing about wingspan ratios reveals that.

Fix the conversion in the brief: **16 model units = 1 block**, player reference **10 wide x 32 tall x 10 deep**.
Size an endgame boss so a player is visibly dwarfed:

| quantity | blocks | units |
|---|---|---|
| shoulder height (top of withers) | 5.5 | 88 |
| belly clearance (player walks under) | 2.25 | 36 |
| top of head, and horns | 7.5 / 8.75 | 120 / 140 |
| body length nose-to-tail, non-wing cubes | 13.4 | 214 |
| wingspan | 25.75 | 412 |
| head width | 3.9 | 62 |

## 2. Render the reference next to the model — do not argue about size

`scripts/render_with_scale.py <entry>` writes a temporary `.geo.json` containing the entry's bones plus a synthetic
`scale_reference_player` bone (32 units tall, humanoid, grey so it never competes with the creature's colour
hierarchy) and lets the untouched renderer auto-frame both. The result is true relative scale with zero edits to the
entry.

Two traps in that script, both already handled — keep them handled if you rewrite it:

- **Renderer defaults are bound at definition time.** `def load_geo(path=GEO)` captures `GEO` at import, so assigning
  `render_model.GEO = tmp` afterwards does nothing; rebind the function (`R.load_geo = lambda path=None: _load(tmp)`).
- **The renderer parses `sys.argv`.** Clear it (`sys.argv = [sys.argv[0]]`) before calling `R.main()` from a wrapper,
  or your own CLI arguments are rejected by argparse.

The script also prints the creature height in players (`units / 32`); quote that number in reports, because it is the
figure an owner can check at a glance.

## 3. What "reads as a boss" is made of

- **Mass share beats detail.** Boss read comes from the body: torso, withers hump, pauldrons, four pillar legs ("the
  Bulwark") must be the heaviest mass in every view. Every failed attempt had wings carrying more silhouette area than
  the body. Rule: **if a mass gate fails, thicken the body — never shrink the wings.**
- **Legibility has a pixel budget.** At 40 blocks, 1080p, ~70 deg FOV, 1 unit is about **1.2 px**. Any cube carrying a
  silhouette or identity feature needs **min dimension >= 4 units**; 1-unit teeth are literally ~1 px and must be
  deleted, not merged.
- **Subordinate detail is not quality.** 160 small cubes of even texture read as voxel noise. 3-4 big masses (body,
  crowned head, wing pair) plus one focal glow read at distance; everything else is subordinate and gets a share cap.
- **Threat read:** head thrust forward and aimed down at the player, wings spread beyond the body, rear legs trailing,
  chest over the ground — never a level torso with legs straight down like a table.
- **Horns swept back and outward.** Vertical horns read as rabbit ears; both an owner and a vision pass said so
  independently.
- **Region differentiation is what stops the rear reading as mud.** A body where chest, mid and hips all use one
  material with one pattern reads as a single undifferentiated mass from any angle past the shoulders. Give the
  hindquarters their own darker hide and add armour plates over the hips so the rear reads as its own mass; the same
  rule puts a warm belly colour under the chest so the underside is not the same value as the flank.
- **Proportion floors for a hunched quadruped** (the bear/boar plan): neck width **>= head width** — a thinner neck
  reads as a crane strut holding a balloon; torso width **>= leg outer span** — legs outside the torso silhouette
  make the front view read as a biped; eyes on a **front-facing** surface above the snout and under a brow overhang
  — an eye cube at the skull's half-width sits exactly on the side face and contributes zero front pixels.
- **On the bear/boar plan, individual tooth cubes read as a puppet, not a predator.** Small rectangular tooth rows
  and short vertical fang dowels graded as nutcracker/wooden-jaw across three review rounds on a ground boss whose
  every proportion gate passed. The approved face used zero tooth cubes: a pale tooth strip painted on the jaw's
  front face only (`face_materials={'north': 'horn'}` — the horizontal banding draws as interlocked teeth at no
  geometric cost), an angry brow of two short angled struts converging on a dark nose-bridge ridge, large slit eyes
  proud of the skull front and tucked deep under the brow, and a narrow jaw (~0.6x skull width) slung under the
  snout so the upper skull dominates the side profile. The 1.1x-wide underbite rule belongs to the reptilian plan;
  do not carry it across.
- **One focal glow — and brightness is not visibility.** A chest core as focal point *and* weak point gives the eye a
  landing place and gives design a purpose; dark body on dark ground with no glow is a failed value structure. But a
  core measured at 2.31x the luma of every non-bone surface still failed the read because the lowered head and jaw
  covered it. Judge occlusion as well as luminance: sample the core from **front and three-quarter**, require it
  unoccluded in both, and either raise the head or lower the core until nothing hides it. A framed panel (bright
  centre inside a contrasting border) reads at distance in a way a bare bright cube does not, and the head may stay the
  brightest bone surface without competing, because the core wins on hue. The recessed-furnace recipe that carried a
  ground behemoth to APPROVE: bright window 22x16 units inside a dark plate ring with >=4-unit side borders, glow
  front ~3 units proud of the ring front, ring overlapping the chest by ~2 units in depth — a ring set 2 units off
  the chest face turns the whole furnace into its own contact island (the connectivity gate is what catches it);
  keep most of the window's height clear of the jaw's projected band from the front.

## 4. Authoring a generator: four traps that cost five rebuilds

1. **Pivots are parent-relative in the renderer/GeckoLib composition** (`T(pivot) R T(-pivot)` under the parent). Author
   absolute joint positions if that is how you think, then convert once at emit: `pivot_rel = pivot_abs - parent_abs`.
2. **Never author final posed coordinates AND bone rotations.** The bone matrix re-applies the pose, so the pose is
   applied twice and parts fly apart. Only two bones may carry rotation — `root` for whole-body pitch and
   `wing_arm_l/r` for spread — and every other angle must be baked into coordinates.
3. **Mirror by extent, not by origin.** For the right side, `origin = -(x1)` with the same width. Using `-x0` with a
   positive width grows the part inward and detaches it.
4. **One sheet per membrane.** Slicing the wing into chord slabs along the span, with the chord interpolated between
   the leading and trailing finger at each slab, makes consecutive slabs share a face — no seams. Per-finger-pair
   panels put their seams exactly under the struts, and the wing reads as floating planks; a separate propatagium
   sheet reads as a second pair of wings.

Two rendering corollaries: sit struts **1.5-2.5 units above** the membrane so they read as bones over skin, and never
use per-pixel dither on a membrane — at this scale it reads as perforation (a solar panel), not skin.

## 5. Split spec authorship from build

When builds keep failing on judgement rather than mechanics, have a **different model lineage write the spec** and the
builder execute it. The spec that finally worked contained: the scale table above, the silhouette law with named
masses and a mass-share cap, the threat read, boss identity (crown, core, plating, trophies), colour hierarchy,
animation beats (wind-up / impact / recovery), the machine gates, the four authoring traps, and a **build order that
demands the silhouette at spec scale first and detail only after**. The builder then renders and looks at its own
output between passes.

Ask the spec author to list where the spec conflicts with the standing grading rules instead of silently diverging —
for example, a head/body ratio that only passes because pauldrons are separate bones, or finger counts that need
rotated finger-root bones. Those conflicts are decisions for the owner, not for either model.

## 6. When it passes every gate and still reads as a statue: the anti-golem geometry ruleset

Every measurement can be green while the silhouette says "upright boxy golem". The tell is the **side profile**: a
statue stands with a short flat back, a stub neck and pillar legs. Rebuild the skeleton, not the texture:

| rule | number |
|---|---|
| horizontal reptilian spine | body length (Z) >= **3.5x** torso height (Y) |
| three tapered torso masses | `chest` (broadest, deepest, ~-6 deg X) -> `torso_mid` (sleeker waist) -> `hips` (narrower, ~+8 deg X), each overlapping the previous by ~**2 units in Z** |
| S-curve neck | **5** nested segments, rest X pitches about **-22 / -28 / -12 / +14 / +22**, head ~**+8**, tapering ~1 unit per segment, each overlapping its parent ~**1.5 units** |
| predator skull | wide rear cranium -> nasal bridge with a roman-nose arch and nasal horn; angled brow ridges over recessed slit eyes; **two pairs** of 3-segment horns swept back and out |
| underbite jaw | lower jaw **1.1x wider / 1.15x longer** than the upper snout with a chin keel, plus 8-12 individual rotated tooth cubes that interlock closed |
| digitigrade legs | 3-bone crouch, never a vertical pillar: thigh ~**+32 deg** X, shin ~**-48 deg** X, foot ~**+16 deg** flat, with 3 splayed clawed toes |
| whip tail | **8** segments off the hips with a gentle counter-curve and a spade/fin on the last segments |
| dorsal spines | jagged, **>= 0.5 unit thick**, shrinking shoulders -> hips, deliberately off-centre so the spine is not a symmetrical zip |
| surface | cellular 2x2/3x2 scale clusters with ~**+-12** per-pixel luminance jitter, ~**25%** high-contrast mottle on dorsal/side faces, belly scutes in a lighter desaturated tan with 1 px grooves every ~4 px |

Adapting a ruleset written for Bedrock does not mean adopting it wholesale: **drop 0-width alpha-cutout planes** (a
0-width axis gives degenerate faces, trips the isolated-cube gate and reads as nothing in the software renderer — use
>= 0.5 unit thickness instead), keep this project's **parent-relative pivots**, and keep the geo identifier, the two
animation names and the bone-name parity contract.

**Check the rule against the ratio gate before believing it.** Lengthening the body to reach 3.5:1 lowers
wingspan/body and can break the 1.8-2.2 gate while the wings are frozen. Tell the builder to satisfy the gate and
report both numbers rather than silently choosing; if the two rules are genuinely incompatible, that is an owner
decision, not a builder one.

**The table above is for the long-bodied reptilian plan.** A hunched quadruped (bear/boar plan — Ravager, Warden,
ground bosses) legitimately runs **1.5-2.5x** length/height; applying the 3.5x gate to it distorts the design into a
worm. Measure the ratio as nose-to-tail over **torso height only** (chest+mid+hips), not over the head-to-tail-club
extent — including the head and tail in the height divisor measured 2.62 on a model whose true torso ratio was 4.5
and failed it. Scope every ratio in this table to the plan it was derived from before reusing it on another.
The head/width ratios are plan-specific too: the ground behemoth approved at head ~**0.62x** torso width (24-unit
skull on a 40-unit barrel, with front flanks visible around the head), where the wyrm plan's gate demanded 0.9x.
And give every ratio gate its **own** cube-prefix list — one shared `ext()` helper between the length and height
ratios silently redefined both gates at once when the prefix list gained head/neck/tail.

**Verify the rebuild on the side view only.** Three-quarter flatters any model. Say explicitly: long horizontal
S-curve, jutting lower jaw, crouched Z-bent knees, visible dorsal spines — or it is not fixed. This ruleset took a
model from "upright boxy golem with a sail glued on" to a sinuous dragon in one pass after several texture-only
passes had failed to move the read.

## 7. Owner approves parts, not whole models

Owners routinely accept one region and reject another ("the wings are excellent, the body and head are not"). Handle it
as a surgical contract:

- **Fork again** rather than editing the approved candidate, and state in the brief exactly which bones/textures are
  frozen and that they must stay byte-identical.
- **Prove the freeze, do not assert it.** Diff the frozen bones' `pivot`/`rotation`/`cubes` JSON across the two trees and
  report `identical=N, changed=0`; sample the frozen texture regions through their UVs and report identical pixels
  (e.g. 8/8 membrane samples). A whole-texture hash will differ legitimately because the rest of the model was
  repainted.
- Only the frozen region may be claimed as preserved; everything else in that pass is a new, unapproved candidate.

## 8. Reporting: UNPROVEN is not a pass

A gate that cannot be measured (`UNPROVEN`) is a blocker for the claim, not a silent pass. The false comfort to
avoid: reporting "zero hard gate fails" while the attachment and coverage gates were advisory. Both are now hard and
measured:

- **Attachment** = AABB overlap **volume in cubic units** between each wing-root cube and the torso cubes, after bone
  rotations; must be > 0, and left/right should be symmetric (577 vs 3551 u3 is itself a defect).
- **Coverage** = `max|X|` of membrane cubes over `max|X|` of strut cubes, must be **>= 0.95**; 0.92 is the exact
  signature of struts running past the last panel, which an owner reads as "the wings aren't even attached".

Report the tally as `N pass, M fail, K unproven` — never as a pass count alone. And say plainly when measured
attachment disagrees with the render: geometry can prove 4086 u3 of overlap buried inside the chest while the wing
still *looks* detached, because a hidden joint is not a visible joint. That gap is a design defect the owner must see,
not something a gate can close.

## 9. Running heterogeneous build lanes on one spec

When several models build the same spec, the mechanics of the lane decide as much as the model.

- **Give each lane its own directory, its own tools copy, and the same three documents**: the numeric spec, the
  numbered fixlist with acceptance measures, and the previous failures' authoring traps. Same renderer, same parent
  verifier, same scale render — otherwise the comparison measures your briefing, not the models.
- **Print-mode CLIs buffer everything.** A `claude -p` run shows a 0-byte log for its entire life; progress is visible
  only as files in the workspace (geo/bbmodel/previews, mtimes). Never call such a run stalled from its log, and never
  call it finished until the process exits.
- **Wall-clock timeouts kill mid-iteration.** A premium lane capped at 3000s died with a gate-passing candidate that
  had not yet reached its own hardest two fixes. Relaunch on the **existing files** with a longer budget and an
  explicit four-item carry-over list — "continue your own work, do not start over" — rather than restarting the build
  and paying for the same exploration twice.
- **Ask for a one-line "fixing X next" per render pass** so progress is legible from the transcript instead of guessed
  from file timestamps.
- **Strip tool-written source damage before committing.** A build script rewritten through PowerShell arrives with a
  UTF-8 BOM and CRLF line endings: it runs, but every line shows as changed. Strip both (`raw.lstrip(b'\xef\xbb\xbf')`,
  `raw.replace(b'\r\n', b'\n')`), rebuild, and confirm the generator still reproduces the same artifacts.
- **Cost the lane, do not assume it.** Extract the four buckets from the CLI transcript (see
  `provider-usage-accounting-investigations`) after each run. One single-shot lane reached a gate-passing boss for
  ~94k tokens while an iterating premium lane spent millions of cache-read tokens and was still mid-loop — quality
  decides the winner, but only after both are measured.

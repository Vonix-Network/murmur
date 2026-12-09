# Creature-model grading: measured gates vs owner judgement

Depth for the "Spec and grade a creature model on cohesion" section. Use when running a multi-model bake-off,
regrading existing entries, or patching an owner-selected model.

## Two layers, never mixed

| Layer | Who computes | Output | Can rank? |
|---|---|---|---|
| A. Machine gates | a parent-owned reference verifier | PASS / FAIL / UNPROVEN per line, with the measured number printed | No — eligibility only |
| B. Judgement (J1-J7) | the owner | 0-5 per criterion, weighted to 100 | Yes — the only ranking input |
| C. Vision pass | any vision model | defect list | No — never a score, never a rank |

Rules that follow:

1. Any hard gate FAIL makes an entry **ineligible**; it is shown labelled "gate failures: N", not ranked.
2. Gate pass count is never added, averaged, or converted into a judgement score.
3. `VERIFIER RESULT: PASS` means "eligible for the owner's eyes", nothing more.
4. The winner is the owner's pick. Weighted totals record the owner's scores; they do not choose.

## Layer A gate set that actually catches the failures

File consistency: all three artefact types parse; bone **names and pivots** identical between `.bbmodel` and
`.geo.json`; cube count per bone identical; texture valid at the declared size and every face UV inside bounds;
every animation channel names an existing bone and both `idle` and `attack` exist; three 512x512 previews with pixel
variance above ~25; **previews newer than the geo and texture** (a stale render is a FAIL, not a nit); the model's own
notes match the verifier's numbers.

Geometry: wingspan / body length inside 1.8-2.2; membrane cubes per wing; every membrane cube exactly 1 unit thick;
membrane face luminance at least **1.30x** the strut face luminance; membrane reach — `max|X|` of membrane cubes over
`max|X|` of strut cubes at least **0.95**, which is what catches spars protruding past the last panel.

Cohesion: no floating parts, measured rather than assumed — AABB overlap **volume in cubic units** between each
wing-root cube and the torso cubes after bone rotations, must be > 0 and roughly symmetric left/right (a 6x asymmetry
is itself a defect); pose — wing roots at least **30 degrees** above horizontal, body pitched
**10-15 degrees** nose-down with trailing rear legs.

Keep `UNPROVEN` distinct from pass. A gate the verifier cannot compute (animation quality from stills, membrane
legibility in a render) is a blocker for an unqualified verdict, and the tally in every report is
`N pass, M fail, K unproven`.

Judgement weights used: silhouette 25, wing-as-a-limb 20, head focal point 15, boss presence 20, cohesion 10,
texture 5, animation 5. Ship threshold is 70/100 **and** silhouette, wing, cohesion each at least 3/5.

## Measure with fixed definitions or the numbers are fiction

Define each ratio once, in the rules, and let no verifier substitute its own divisor. The failure this prevents: the
same 1.8-2.2 wingspan gate passed across four entries that divided by four different "body lengths" (83.7 nose-to-tail,
16 and 14 torso Z-extents, and an "18-unit torso reference"). Under one fixed definition only one entry was actually
in range.

Fixed definitions that work:

- *Torso* = cubes under the bone named `body`. *Torso length/width* = its Z/X extent.
- *Body length* = nose to tail tip over **non-wing cubes** (the strictest reading). Print the torso-length ratio
  beside it for transparency.
- *Contact* = two cube boxes share a face area > 0 with gap <= 0.001 after bone rotations.
- *Luma* = 0.2126 R + 0.7152 G + 0.0722 B sampled through the face UVs of the named cubes.

A gate with no printed measured value is a FAIL. The numbers are the audit trail.

## Bedrock/GeckoLib geometry semantics — the bug that ruins every measurement

**Pivots in `.geo.json` are model-space absolute, not parent-relative.** Composing them as offsets accumulates the
chain and explodes the model: treating pivots as relative produced a 177-unit wingspan and a 219-unit body length on
models that are ~30 units long, and the ratios were garbage. Correct per-bone transform:

```
world_rot[bone]  = world_rot[parent] @ R(bone.rotation)
cube_corner      = pivot + world_rot[bone] @ (corner - pivot)
```

Other parsing traps in the same family:

- A bare string in a Blockbench `outliner` is a **bone name in some exports and an element UUID in others**. Collect
them, then keep only those that exist as bones in the `.geo.json`; otherwise every bbmodel comparison is a false FAIL.
- Entries often keep the texture and animation under `src/main/resources/assets/<mod>/...` while the geo sits at the
  entry root. Glob recursively for `ashcrown_wyrm.png` / `*.animation.json` before declaring a missing artefact.
- Wing struts are not always named `strut`: `wing_l_arm|mid|tip`, `wing_left_strut_1_1`, `finger1_seg1_l` all occur.
  Match on `finger|strut`, and treat the root-most wing bone (one whose parent is not itself a wing bone) as the wing
  root for the spread gate.

## Vision passes: use them for defects, never for ranking

A vision model can genuinely see pixels — but prove it before trusting the output. Probe with a question that
distinguishes seeing from filename guessing ("describe the creature and say whether you see pixels or only a
filename"). A truthful answer names colours, horns, wings, glow accents.

Then constrain the pass: cite which view shows each defect; ban bone count, cube count, strut count and
"verifier PASS" as evidence; require `UNPROVEN` where it cannot see (animation from stills is the common case);
require the literal line `ADVISORY ONLY - not a rank, the owner decides` on every entry.

What a vision pass is good at: "the long dark spars extend well beyond the membrane panels", "the head is oversized
against the neck", "the pose is flat, no dive". What it is bad at: ranking appeal. An automated 4/10 that the owner
calls the best of the set is a scoring failure, not an owner error.

## Owner overrule protocol

When the owner disagrees with an automated or vision score, the owner wins. Record it durably, in this shape:

```
OVERTURNED: <source> said <X>; owner said <Y>. Reason: <why>.
```

and write the consequence into the next round's rules: vision analysis detects defects, it does not pick winners.
Do not re-score the owner's pick afterwards, and do not present a later "improvement" as a replacement — show it as
an improvement to their pick and let them choose again.

## Regression rule

A later round may not lose a cohesion gate, or drop the owner's silhouette/cohesion score, to gain a feature. New
anatomy that detaches wings from the body is a regression even if the new part is more detailed. Say which spec change
drove the improvement between rounds, and gate the regression explicitly.

## Patch an owner-picked model in a copy, then re-measure everything

1. `cp -r` the chosen entry to `<entry>-patched`; the original stays byte-identical for the owner's eye and for the
   record.
2. Brief the patch worker with the **specific defects** and nothing else, the exact numbers to reach (membrane
   reaching the last strut, luma 1.30x, spread >= 30 degrees, pitch 10-15 degrees), an explicit ban on editing the
   renderer, and the requirement to update the generator script so the change is reproducible rather than hand-edited.
3. Require a re-render **after** the last geometry/texture edit (otherwise the freshness gate fails), and require it
   to look at its own render and iterate.
4. Re-run the **parent** verifier on the patched tree; never accept the worker's PASS line.
5. Expect collateral: raising and lengthening wings to close tip gaps pushed wingspan/body from 2.10 to **2.32**, over
   the 2.2 ceiling — three hard fails became one, but the fix introduced the new one. Re-measure every gate after any
   geometry change; a local fix is not a global pass.

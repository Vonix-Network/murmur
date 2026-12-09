---
name: gemini-model-builder
description: Iteratively edit a Python-built GeckoLib Minecraft creature from a numeric art brief, using renders and measured checks.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:gemini-model-builder sha256:1458147a9bd5cc37; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Gemini Model Builder

## First step: inventory
- Read the brief, Python builder, geo JSON, bbmodel, texture map, and current renders before editing. Reason: source descriptions may omit whole limbs.
- Count all legs and complete upper/lower/foot chains; count wing arms, fingers, struts, membrane slabs, and all named bones. Print the exact names and counts. Reason: a quadruped must never become a biped.
- Confirm every limb and body part named in the brief exists in the current model. Resolve any mismatch before changing geometry. Reason: implementing only a described hind-leg chain can silently remove front legs.
- Record initial wing cube records, UV rectangles, approved texture hashes, pose ratios, and screenshots. Reason: later rounds need a trustworthy baseline.

## Numeric brief
- Convert each request to `bone name; cube count; origin/size in model units; pivot/rotation in degrees; RGB; measured acceptance range`. Reason: precise values survive CLI delegation.
- State axes and units: +Y up, -Z forward, 16 units per block unless the project specifies otherwise. Reason: signs and scales are easy to reverse.
- Specify whether a dimension is local or post-pose, and whether a texture value is an exact RGB or a luma band. Reason: the two spaces cannot be compared directly.
- Name every existing limb chain that must survive, including both front legs and both hind legs. Reason: singular examples are not a complete inventory.
- Write preservation clauses for approved geometry and pixel regions as exact hashes or structured-record equality. Reason: "keep it" is not a machine-checkable instruction.
- Keep each round to one focal defect and its dependencies. Reason: broad rebuild prompts can produce no usable output.

## Mandatory render-look-fix loop
- **Validate the preview harness before believing any render.** A wrong renderer sends every later round chasing a defect that is not in the model: a painter-sorted depth sort draws far geometry over near geometry on intersecting thin panels (use a z-buffer), applying shade to the alpha channel makes every face translucent, a camera `back` vector pointing at the viewer means yaw 0 renders the rear, and framing off the largest extent leaves a winged creature at ~10% frame occupancy, which reads as "unrecognizable blob". Assert occupancy and a per-view fitted camera before the first review.
- **Accept silhouette and solidity in the REAL Blockbench viewport, not only the homemade mirror** (headless recipe, SwiftShader flags and the scaled-copy rule: `minecraft-asset-candidate-workflow/references/blockbench-headless-verification.md`). A double-sided painter hides backface-culled holes the editor shows, and it can counterfeit defects reality lacks - re-shoot any claimed gap through the editor before editing geometry.
- Snapshot the current best builder, geo, bbmodel, texture, verifier report, and renders before each round. Reason: later rounds can regress.
- Edit builder parameters, run the builder, run the parent-owned verifier, and render side, front, three-quarter, and true-scale player views. Reason: a build alone says nothing about visual quality.
- Open every fresh render with vision; list visible defects by body part and view, then change the smallest relevant numeric parameters. Reason: vision is good at spotting palette and silhouette mistakes when prompted to look.
- Repeat render-look-fix until measured gates and visible anatomy agree. Reason: a green verifier is never proof that the render is right.
- Keep the best passing snapshot, not automatically the latest. Reason: a later iteration can improve one feature while damaging another.

## Consuming an expensive reviewer's fix list
- Treat a review document's HANDOFF BRIEF as the round brief verbatim; do not re-interpret it. Reason: the reviewer already converted taste into numbers.
- Implement items in the order given (impact per effort), rendering and inspecting between items. Reason: a later item can undo an earlier one and the render shows it first.
- Check each item's own acceptance measure yourself before moving on, and print the measured value. Reason: the review was written so a script can settle it.
- Report the preservation hashes (approved texture, frozen bone records) before and after. Reason: a review that forbids touching approved parts is only honoured if it is proven.

## Forbidden
- Do not rebuild approved parts or alter frozen wing geometry or membrane texture. Reason: accepted work is a constraint.
- Do not iterate a shape that a reviewer has called the same name three times. Change the primitive, not the parameters: rebuild that part from a different construction (one big plane instead of stepped cells, a real mass at the joint instead of a longer panel) or stop and report the open visual gate. Reason: eight rounds of parameter tweaks on a 72-cell stepped membrane never stopped reading as slats.
- Do not treat a mesh triangle as a box. Passing four corners where two coincide collapses a basis vector and silently produces a sliver: struts draw, fill does not, and every count-based gate passes while the render shows bare rods. Reason: the defect survives file validation and only appears in pixels.
- Do not invent geometry, extra limbs, new bones, or decorative detail absent from the brief. Reason: unsolicited shapes break rig and scope.
- Do not delete a limb chain while changing another. Reason: the leg count is a hard anatomical invariant.
- Do not claim success from builder output or your own verifier alone. Reason: visible failures can pass incomplete checks.
- Do not leave straight, isolated mechanical wing struts or a barrel torso when the render shows them. Reason: both defeat the creature silhouette.

## Anti-golem geometry
- Keep the spine horizontal and the body length at least 3.5 times torso height, with 10-15 degrees of body pitch when specified. Reason: upright stacks read as golems.
- Give the head a broad, softened silhouette and prominent eyes; when specified, target head width/height 1.40-1.60. Reason: an undersized mask cannot carry expression.
- Preserve four digitigrade legs with visible bent upper/lower/foot chains, planted feet, and separated fore/hind pairs. Reason: pillar legs or a biped change the species read.
- Keep chest, waist, and hips tapered rather than one constant-width barrel. Reason: changing cross-section creates organic mass.
- Use connected, backward-raked dorsal spikes with a decreasing size rhythm along neck, back, and tail. Reason: a continuous spike language links the silhouette.
- Measure wing-root attachment and membrane coverage in posed space. Reason: straight rods and detached-looking sheets can pass file validation.

## Done
- Deliver builder-produced geo, bbmodel, texture, and fresh renders with matching bone names and no floating cubes.
- Show the parent verifier's measured results, four leg-chain count, locked-asset hashes, and ratio bands.
- Confirm side, front, three-quarter, and player-scale renders show the requested anatomy, color, eyes, and attachments; fix any visible conflict before declaring done.
- Prove eye and core visibility with a material-ID render (only that material drawn, non-background pixels counted), not a brightness test. Reason: an emissive part is bright even when occluded, and an eye at the skull half-width sits on a side face and contributes zero front pixels.
- Report a passing build with an unresolved reviewer verdict as `CANDIDATE_COMPLETE` with the open visual gate named, never as approved. Reason: measured gates decide eligibility, the external review decides the visual read, and conflating them is how an unapproved model ships.

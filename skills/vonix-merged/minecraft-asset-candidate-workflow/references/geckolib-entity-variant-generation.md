# GeckoLib 3 entity variant generation (Isle of Berk Variant Loader and similar)

Use when the owner wants new creature variants (new geometry + textures) that ride on an existing GeckoLib 3 / Bedrock-geo entity, built by procedural code rather than hand-modelled or delegated to an image/CLI worker. When the owner says to build the 3D models yourself, do exactly that: no Grok/CLI worker for the model work.

## Fidelity and size decision (settle with the owner BEFORE building)

- Ask or confirm up front whether the owner wants a reskin-level variant or a faithful clone of the source design (film/show model). A faithful clone changes the answer on size and rig: stock-skeleton-plus-ornament reads as 'the base dragon with armour' and gets rejected. Compare the creature's real size against the base species first; a much larger creature (titan-class) on a small base is the usual miss.
- The loader has NO per-variant render scale (scale is fixed per base species in its model-size table) and no scale-driven animation. Per-variant size comes only from (a) scaling the geometry yourself and (b) the `hitbox_redirects` data (hitbox, attack_box, attack_box_position, passenger_positions).
- The model/animation redirect fields let a variant point at its own `.geo.json` and `.animation.json`, so the rig does not have to be the base rig when the owner wants a clone; but the mod's code still drives bones by name (head, wings, legs, tail chain, saddle, `getMainBodyBone` = `rotation`), so a custom rig must keep or alias those names and ship matching animations. Read the base entity's animation file and model class for the driven names before designing a new rig.

## Compatibility contract (default for reskin-level variants)

- A variant is a model redirect on an EXISTING entity, so the new `.geo.json` must keep every base bone name, parent, pivot and rotation byte-identical and only add/remove/restyle cubes. Animations, saddle layer, riders and glow layer address bones by name; a missing bone is silently skipped by GeckoLib, so a renamed bone just stops animating. Gate this with an automated invariant diff (names, order, parent, pivot, rotation, texture size) against the base geo.
- Map each requested creature to the closest base species by silhouette (stocky quadruped -> Gronckle, tiny plump -> Terrible Terror, eel/serpent with short wings -> Night Fury, spiked wyvern -> Skrill, spear-tail wyvern -> Monstrous Nightmare). Client species id for Monstrous Nightmare is `nightmare`, server id is `monstrous_nightmare`; model_redirect file name uses the client id.
- Saddle/Bags bones are rendered a second time with the stock `equipment.png` over the same geo, so their cubes must keep stock UVs and the stock equipment texture must be shipped alongside (padded to the new atlas size if the atlas grows).

## Geometry math (GeckoLib 3.0.57, verified from source)

- Render x = -bedrock x. Cube corners: lo.x = -(origin.x + size.x). Bone/cube rotation = Rz(rz)·Ry(-ry)·Rx(-rx) about the mirrored pivot. Blockbench import negates rotation x/y and origin x only.
- Place new parts in WORLD (rest-pose design) coordinates, then convert into the host bone's local cube (origin/size/pivot/rotation) by inverting the bone's accumulated rest transform. Round-trip test every helper: centre, extents and limb axis after conversion must equal the request (done to 1e-3 before building any species).
- Box UV layout per cube (u,v offset, sizes truncated to int): east(0,z) north(z,z) west(z+x,z) south(2z+x,z) up(z,0) down(z+x,0), footprint (2x+2z) by (z+y). A cube with `mirror: true` swaps the west/east face vertex sets and uses mirrored UV corners; mirrored left/right pairs can share one UV block.
- Zero-thickness cubes (membranes, fins) are legal; size 0 faces have no UV area.

## Uniform scale of a base rig (k)

- Scale every bone pivot, cube origin, cube size, cube pivot and inflate by k, leave all rotations alone, and reset cached bone world transforms; the invariant diff must then compare against the equally scaled base. Scale new-part world coordinates and sizes by k inside the part-placement helper, rounding sizes to 0.5.
- Also scale `visible_bounds_width`, `visible_bounds_height` and `visible_bounds_offset` in the geo description, or the large model is culled at the screen edge.
- Scaled cubes need larger UV blocks, so the atlas must grow (e.g. 256x128 -> 384x320); pad the stock equipment PNG to match.
- Known side effects to report, not hide: stock Saddle/Bags cubes change size so the stock equipment texture no longer lines up exactly; position-keyed animation channels (body bob, thigh and head translation) are tuned for the small model and look off at large k; hitbox and rider seat need separate redirects.

## UV atlas

- Stock layouts overlap by design and are dense (Night Fury/Skrill/Nightmare are 70-100% full if every cube is counted separately), so never re-pack the whole model. Keep surviving stock cubes at their stock UVs (mark them occupied, include the stock equipment alpha as occupied), and pack only NEW cubes into free space with a 1px gutter, largest first, sharing one block across mirrored pairs.
- If new parts do not fit, enlarge the atlas (set `texture_height` in the geo description) rather than shrinking details; pad the stock equipment PNG to the new size. Whether the game accepts a larger-than-stock texture on the entity is not proven by file generation: test it first in a client load.
- Check the stock texture files you use as references: a stock PNG can have a different size from its geo description (one Nightmare texture is 448x299 while its geo is 384x256).

## Texture painting and previews

- Paint procedurally per face with numpy/PIL: scale rows, belly gradient, stripes/spots, plate bevels and rivets, horn tip gradients, membrane veins, eye iris+slit. Glow layer is a sibling `<texture>_glowing.png` (the loader derives the name by replacing `.png`), used with eye render type; put only emissive pixels in it.
- With only PIL+numpy available, a ~200-line z-buffer software rasteriser over the quads (UVs sampled from the final PNG, simple lambert) is enough for six-view contact sheets and an ASCII side-silhouette. Without an image-viewing tool the agent cannot judge the previews: ship them (convert the contact sheet to JPEG and attach with MEDIA: when the owner asks to see images), report numeric gates only, and ask the owner for the visual verdict instead of claiming visual acceptance. An owner reply of a vision-model text description is not a visual verdict on proportions; ask what looks wrong.
- Export `.bbmodel` (format 4.10, animated_entity_model, box_uv true) with the texture embedded as a data URI; groups carry origin (-pivot.x, y, z) and rotation (-x, -y, z); cube faces can be left zeroed because box UV regenerates them. Not opened in Blockbench unless actually done.
- When Blockbench refuses a delivered `.bbmodel` with "created in the `animated_entity_model` format, which is not available in the current installation", the file is fine and the install is missing the GeckoLib plugin. Do not convert or re-export the delivered `.bbmodel` to a plainer format to make it open: the GeckoLib format is what carries the bone hierarchy, parents and pivots, so re-saving it through `bedrock`/`java_block` silently drops the rig. Fix the install instead, or regenerate from source. The shipped `.geo.json` remains the runtime-authoritative file and needs no Blockbench at all.
- Match the plugin to the Blockbench major version and say which one you are sending. The current `GeckoLib Models & Animations` plugin declares `min_version 5.0.0`/`max_version 6.0.0`; on Blockbench 4.x it will not load and the deprecated `GeckoLib Animation Utils` (max 5.0.0) is the compatible one. Prefer the in-app route (File > Plugins > Available > search GeckoLib > Install) over a hand-delivered `.js`, since the plugin registry resolves the version for the user's install; only send the file when the owner wants one, and include the plugin version, byte count and SHA-256 so the artifact is checkable.

## Loader packs (Variant Loader 2.x format)

- Resource pack: `assets/<ns>/model_redirects/<client_dragon_id>.json` with `redirects[]` entries {name, texture, model, animation, saddle, egg_*, dragon_name, nametag_accessible}; resource ids use `<ns>:geo/...`, `<ns>:textures/...`, `<ns>:animations/...`. Reuse the stock animation by pointing at the base entity's animation file id. `pack_format` 8 (resource) / 9 (data) in the examples; match the target MC version.
- Data pack: `variant_collections/<name>.json` ({variant_lists:[{dragon, variants}]}), `breeding_lists/`, `dragon_variants/<dragon>.json` (name/collections, weight, breeding_weight, allowed_biomes), optional `extras/`. Namespace must be unique (`a-z0-9_`).
- Lang keys: `entity.iobvariantloader.<dragon>.<name>` and `entity.iobvariantloader.egg.<dragon>.<name>`; variant name is lowercase with underscores.

## Multiplayer delivery and local testing

- Keep the roles explicit: the data pack controls server-side variant registration/selection (including spawn and breeding weights); the resource pack carries client-rendered models, textures, and redirects. The client still needs the relevant entity/variant-loader mods; a server resource-pack offer can deliver assets but cannot replace those client mods.
- For local appearance testing, first make a private resource pack and summon each variant by its exact `VariantName`; only add a data pack when testing natural spawn or breeding. Use a disposable world, reload resources, and inspect the client log for redirect/asset errors.
- For multiplayer, choose and test one asset delivery path: bundle the resource pack in the modpack for every client, install it separately, or provide it through the Minecraft server resource-pack mechanism. Verify client and server with the exact same modpack/loader versions before calling the setup complete.
- Before presenting path snippets as an installation guide, compare them with the target loader's example packs and validate namespaces, resource locations, pack metadata, entity IDs, and all variant names. If no complete pack has been built and loaded, call the document a test recipe/template rather than an install-ready pack.

## Fan-content release and rewards

- Treat public distribution and monetization of franchise-derived models, names, textures, or characters as a separate rights/platform-policy gate. Check current official rightsholder and hosting terms; a platform accepting an upload is not rights clearance.
- "Other projects like this exist without permission, so it must be safe" is the false premise to refuse explicitly. Another party's likely infringement is neither a defence nor clearance, and the base mod's own legal position does not transfer to your derivative of the underlying property. Correct it instead of agreeing with it.
- "In theory safe?" is not a yes/no you may answer: unresolved is not permitted. Say plainly that it cannot be called cleared without written permission from the rights holder or a qualified legal opinion on the exact assets.
- Separate the risk profile from the permission. Fan derivations most often draw a takedown or an account action rather than anything worse, but that is a likelihood and must never be phrased as approval. Never let the absence of a complaint, a quiet period, or a platform's tolerance stand in for permission — one contradictory conclusion inside a single answer is worse than a clean "unresolved".
- Check the primary sources yourself before quoting them (the rightsholder's terms of use, the official definition of a derivative work) rather than paraphrasing an impression; expect the terms to be restrictive and to grant no implied licence. Be precise about what actually carries the risk: a creature's name and a generic archetype are weak, while a recognizable silhouette and derived textures are the copied expression.
- End with the concrete unblocking paths rather than a bare no: draft the written permission request to the rights office, scope a legal review of the exact assets, or redesign so only the mechanics imitate the source and the creature designs are original.
- When asked about income, verify the platform's current official rewards FAQ/terms. Explain that popularity/reward thresholds and reward pools may vary, and distinguish that program from a negotiated commission; do not convert downloads to guaranteed earnings.

## Delivery order

Build one species end-to-end first (geo, 2+ palettes, glow, bbmodel, previews, invariant report), commit, then repeat for the rest with the same builder; then packs, headless client load, and the private repo. Report which species are done and what is unverified (visual review, Blockbench open, in-game load) at each step.

## Variant-set verification and export

- A variant set is a shared geometry plus N texture/palette assets, so a verifier written for the first batch silently stops covering the set when more variants are added. Build one combined gate over all IDs: union the per-batch reports, assert the ID count and uniqueness, and require the later report's preserved-ID list to equal the earlier report's exact ID list so no existing asset was overwritten. When a set-level preview sheet is part of the deliverable, regenerate it after the last generator run — a sheet rendered before a correction is a stale preview that will contradict the report you ship with it.
- Freeze a per-file snapshot manifest at export: exact path set, size, SHA-256, asset counts (models / base / glow / saddle), source commit, and explicitly excluded unfinished candidates. Verify it by recomputing every hash from disk and diffing the path set both directions, not just by re-reading the manifest. Keep the manifest out of its own digest scope (see the circular-hash rule in SKILL.md), and keep the hash manifest outside any archive whose digest it records.
- Sweep committed generated trees before staging anything derived from them. Build and repo logs (`build.log`) and superseded preview images get committed early and then ride along into an export or a snapshot; an explicit exclusion list is cheaper than binding a snapshot manifest to a file nobody wants.
- Rebuild an archive rather than patching its entry names: removing a path prefix from an existing zip by writing new names yields a file that looks right in a listing while every verification path misses, so the checks report "missing" against a complete archive. Construct archives with a dedicated writer (or an API that strips the parameter name) and then verify hashes against the source bytes.

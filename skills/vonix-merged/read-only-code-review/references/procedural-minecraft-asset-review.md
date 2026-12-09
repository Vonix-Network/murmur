# Procedural Minecraft Asset-Generation Review

Use this reference when reviewing generated `.bbmodel`, Java resource-pack model JSON, textures, manifests, or procedural model generators for cosmetic Minecraft content.

## Core review principle

Treat the deliverable as multiple contracts, not one JSON tree:

1. **Catalog contract** — exact source entries, immutable IDs, display names, families, and stable aliases.
2. **Authoring contract** — actual Blockbench project schema, typed fields, UUIDs, outliner membership, texture indices, embedded/relative texture behavior, and pinned format version.
3. **Runtime model contract** — Minecraft version, resource-pack format, model-parent semantics, UV convention, texture namespace, item/display-entity/plugin consumer, and model-selection wiring.
4. **Reference contract** — every manifest path resolves, references stay inside the repository, embedded and external textures agree, and a clean package contains no stale or duplicate paths.
5. **Cosmetic-only contract** — assets and the eventual runtime binding cannot create health, damage, AI, collision, pickup, drops, buffs, interaction authority, or gameplay advantage.
6. **Art/performance contract** — silhouette matches the concept, scale/anchor is correct, effects are supported or explicitly declined, and concurrent-pet budgets are defined.

A validator that merely checks its own generated keys proves only internal consistency.

## High-value adversarial probes

### Format separation

- Do not assume `.bbmodel` and Java model JSON share field types.
- In Blockbench project data, element face texture references are commonly indices into a texture array; Java model JSON uses string references such as `#layer0`.
- Check Boolean fields by type. A value that is truthy in JavaScript may still be schema-invalid.
- Check whether extra UUID/name/metadata fields are authoring-only, tolerated unknowns, or rejected by the target loader.
- Verify texture resolution and UV coordinates together. A 32x32 source texture with `[0,0,32,32]` UVs needs an explicit, target-supported texture-size convention or normalization.
- Pin the Blockbench format version and test with the same importer/exporter family. “JSON parses” is not equivalent to “Blockbench imports.”

### Runtime reachability

- Freeze the actual consumer before accepting a “resource-pack model descriptor.” The correct path differs for vanilla item models, custom model data, item-model definitions, display entities, ModelEngine-style plugins, and custom renderers.
- Search for a real selector/binding: `pack.mcmeta`, item definitions, overrides/custom model data predicates, plugin configuration, or code that loads the exact namespaced model path.
- A directory containing 183 model files and textures is not an installable or reachable resource pack without its pack metadata and consumer wiring.
- Require a clean target-client or authoritative loader test, not only a Python JSON validator.

### Identity and versioning

- Derive filenames from immutable IDs, not mutable display names. Slugify collisions must be tested even when current names happen to be unique.
- Record catalog digest, generator version/commit, target Minecraft version, pack format, Blockbench version, and schema version in a manifest.
- Require a rename/alias policy before public or commerce-facing identity is attached to filenames.
- Run generation twice in a clean output tree and compare hashes; also ensure stale files cannot survive a rename.

### Cosmetic-only safety

- Use an allowlist for permitted metadata rather than a denylist of forbidden gameplay keys.
- Static metadata cannot prove runtime safety. Trace the eventual spawn/render path and test interaction, collision, pickup, damage, drops, AI, buffs, and block/entity effects.
- Treat descriptions containing “gravity,” “scan,” “wall-cling,” “orbit,” “around the player,” “pounce,” “flight,” “light,” “fire,” or similar terms as review hotspots. Classify each as static art, client-only visual effect, runtime cosmetic behavior, or unsupported/declined.
- Do not let harmless wording such as “no damage” become a runtime configuration field that a later integration accidentally interprets as an entity capability.

### Geometry and quality

- Compare unique geometry signatures against catalog size. Family-level templates can create 183 files while representing only a small number of actual silhouettes.
- Inspect at least one representative from every family and every special shape class: aquatic, flying, insect, spirit, mechanical, transparent/slime-like, and novelty props.
- Check coordinate limits, zero-thickness cubes, face completeness, UV bounds, z-fighting, clipping, anchor/floor placement, facing direction, and display transforms.
- Separate static texture effects from unsupported animations, particles, emissive materials, transparency, refraction, and orbiting attachments. Do not mark those features complete merely because their prose appears in metadata.

### Performance and packaging

- Define maximum concurrent pets and measure cube count, texture memory, transparency/particle cost, FPS, packet/entity load, and server tick impact.
- Verify texture alpha/render type for translucent concepts; a PNG containing alpha is not proof that the target renderer uses the intended blend mode.
- Build and inspect the final zip on a case-sensitive filesystem and test case-folded path collisions.
- Keep dependency versions pinned for deterministic generation and exclude generated bytecode/cache files.

## Acceptance-gate template

- [ ] Target MC version, pack format, renderer/consumer, and selector are frozen.
- [ ] Catalog count, numbering, immutable IDs, normalized-ID uniqueness, and rename policy pass.
- [ ] All authoring files import in a pinned Blockbench version with no meaningful warnings.
- [ ] Texture types, face references, UUID/outliner links, UV/texture-size contract, and coordinate limits pass.
- [ ] Resource pack has valid metadata and every model is reachable through the chosen runtime path.
- [ ] Manifest, model, texture, and embedded-texture references close exactly; no absolute/traversal/stale paths.
- [ ] Metadata passes a strict allowlist and contains no runtime capability fields.
- [ ] Actual runtime smoke tests prove cosmetic-only behavior.
- [ ] Visual review covers silhouette, scale, anchors, transparency, and effect disposition for every pet/family.
- [ ] Concurrent-load performance budget passes.
- [ ] Clean regeneration is byte-identical and public/package read-back matches the candidate.

## Evidence classification

Report these separately:

- **Verified:** real importer/client/runtime output.
- **Structurally checked:** local parser or validator only.
- **Candidate:** generated but not imported/rendered.
- **Blocked:** missing target contract, missing runtime binding, or failed gate.

Never promote a structural pass to an import or runtime claim.

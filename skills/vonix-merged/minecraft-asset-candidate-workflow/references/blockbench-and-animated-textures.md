# Blockbench and animated texture recipe

## Java Block/Item model checklist

Use a Blockbench Java Block/Item project when the asset must become a vanilla/resource-pack model. Before delivery, verify:

- `meta.model_format` is `java_block`.
- The model uses cube elements and per-face texture references appropriate to the target export.
- Every texture index used by every face resolves to a declared texture.
- Every declared texture resolves to a shipped PNG or an intentionally embedded PNG whose bytes match the shipped source.
- No Bedrock/entity geometry fields (`bones`, `geometries`, `format_version`) are present.
- Named outliner groups describe visual roles such as body, lid, trim, hardware, energy, and core.
- Bounds, rotations, and UVs stay within the intended Java model contract.

A `.bbmodel` is an authoring project, not automatically a runtime resource-pack model. Export the exact Java Block/Item JSON and copy the PNGs into the target namespace/path before claiming client use.

## Animated PNG checklist

For a Minecraft animated texture, keep the base names identical:

```text
assets/<namespace>/textures/item/shadow_key.png
assets/<namespace>/textures/item/shadow_key.png.mcmeta
```

Use a fixed-size frame strip, commonly vertical. If each frame is `W x H` and there are `N` frames, the sheet must be `W x (H*N)`. The metadata must describe a positive `frametime`; if an explicit frame list is used, it must contain exactly the intended frame indices.

A useful structural validator should:

1. Parse the PNG signature, chunks, CRCs, and decompressed image size.
2. Confirm RGBA/RGB depth and the expected sheet dimensions.
3. Confirm the sheet height is divisible by frame height.
4. Confirm metadata frame indices are in range and agree with the frame count.
5. Confirm frames are not byte-identical when animation is required.
6. Confirm the opaque silhouette remains stable enough that the animation reads as energy motion rather than a moving item outline.
7. Measure a declared glow/core region or another intended visual signal to prove that the frames actually vary.

## Video-informed animation requests

Treat a supplied video as a technique reference, not as a complete asset specification. Inspect the title, captions, and the relevant visual segment before choosing the implementation path. When `yt-dlp` is available, a reproducible caption extraction is:

```bash
yt-dlp --skip-download --write-auto-subs --write-subs \
  --sub-langs 'en.*,en' --sub-format vtt \
  --output '/tmp/<topic>.%(ext)s' '<youtube-url>'
```

Then distinguish the mechanism shown:

- **Vanilla-style passive animation:** one fixed-size PNG strip plus a same-basename `.png.mcmeta`; validate frame dimensions, metadata indices, and stable alpha silhouette.
- **State-driven item animation:** model overrides, predicates, CIT, or loader/mod-specific rules; require the exact game/version/item contract and ship those additional files separately.
- **Bow pull/draw states:** do not replace pull-state wiring with a generic looping texture; the video may demonstrate a state transition rather than a timer-based animation.

If the visual motion—not just the spoken explanation—matters, inspect representative video frames or a preview; captions alone cannot prove timing, frame order, glow behavior, or whether a texture is static in one state. Report a texture-only candidate as structural/local-only until the exact client/resource-pack path is loaded.

## Parent evidence pattern

Record exact artifact paths, byte counts, SHA-256 values, validation commands, and unavailable visual/runtime checks in a separate parent-verification JSON or text file. If a ZIP includes the raw assets, do not include the verification file when that file records the ZIP hash; otherwise the ZIP contains a hash of itself through the verification record and cannot stabilize.

When the host lacks a dedicated archive command, use a standard-library archive writer only as a packaging fallback, then test the archive and read back its member list. Do not turn an environment-specific missing binary into a permanent refusal.

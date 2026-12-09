---
name: dolphin-texture-pack-material-pass
description: Use when retexturing a Dolphin HD texture pack.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/dolphin-texture-pack-material-pass sha256:835e937f4d9346fd; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Dolphin HD texture pack material pass

Use when the owner supplies an existing HD texture pack (Dolphin `tex1_*` DDS packs such as ACHD) and asks to retexture it, upgrade it, or "make it <commercial game> quality". Deliver an installable derivative candidate plus real before/after previews; never a plan or a filter stub.

## Interpret the quality request honestly

"Make it NFS Heat quality" is a fidelity/polish reference, not a renderer request. A texture pass can add material detail (grain, weave, aggregate, fibre, brushed metal) and resolution. It cannot supply lighting, reflections, PBR shading, geometry, or post-processing. State that boundary in the deliverable and in the reply; call the result a material-detail pass. Do not imply engine parity.

## Pin the source and census it before touching anything

- Pin URL, filename, byte size, SHA-256. Large Drive files return an HTML virus-warning page; extract `confirm=t` + `drive.usercontent.google.com/download` and download there, then `file`/hash it. A 2 KB "zip" is the warning page.
- Decode **every** image and verify ZIP CRC before designing anything. Report the archive-entry count and the image count separately: entry counts include directories and inflate the number people quote.
- Guard limits must be sized from evidence, not guessed. Real packs contain 3840x5120 stationery and 3072x4096 font atlases; a naive 4096-px or 8-megapixel cap aborts at image 16,000 of 19,078 after several minutes. When a guard trips, record it as a **guard false positive**, widen it once, re-run the full census, and keep the reconciliation note. Do not report "all images decoded" from the aborted pass.

## The binding-ambiguity trap that decides the whole design

Dolphin keys custom textures on the `tex1_...` **basename stem**, and one stem can legitimately appear under many folders (a chess piece's map reused by its queen; a particle reused as a shadow; a face shared by two player face groups). In a real pack, hundreds of paths share stems and dozens of those stems hold **genuinely different pixels**.

- Never deduplicate, canonicalise, or pick a "winner" for a conflicting stem. That is binding arbitration: the game's intended texture for that stem is unknowable from the archive alone, and choosing wrong silently changes art.
- Preserve the inherited multimap exactly: every original path present, every alias byte-identical, extension and stem unchanged. Disclose the conflicts and their count in the manifest and README.
- Exclude all duplicate-stem paths from any artistic modification set. Their presence in the pack is not permission to repaint them.
- A parent gate must assert `stem -> sorted(paths)` multimap equality against the source. Path-set equality and file-count equality both pass while a silently renamed or merged alias slips through.
- Get an independent classifier opinion when unresolved ambiguity makes correctness uncertain; expect (and accept) that it raises the risk class even though the work is local and reversible, and that it forbids "conflict-free" or "resolved" claims.

## Format decisions

- Prefer BC7 (`DX10` header, DXGI `BC7_UNORM`=98, 2D, 1 array layer) for size and load speed; Dolphin decodes it on the GPU.
- **BC7 flattens partially-transparent alpha.** A source with alpha min 251-254 comes back as 255 and any "alpha must match source" gate fails. Detect this class early: any source image whose alpha minimum is not 255 needs alpha-aware handling.
- Fix by reconstructing enhanced RGB with nearest-neighbour-expanded source alpha, then encoding a BC7 `alpha_*` profile. Many packs still fail a tight `max<=2 / mean<=0.5` alpha tolerance; fall back to **lossless uncompressed RGBA8 DDS at the same `.dds` path** rather than weakening the tolerance or adding a duplicate PNG. Probe the lossless writer round-trip before committing to the format.
- Composite/alpha-aware handling only for the images that need it; keep the rest BC7 so VRAM and load time stay reasonable.
- Every output must preserve aspect ratio, use integer uniform scaling (1x/2x), and cap the longest edge. Source DDS headers are often 8x the filename's stated native dimensions; report header dimensions and output dimensions so "4K" claims stay honest.
- Only upscale material/surface images. Blanket-upscaling UI, faces, text, particles, shadows and flat-colour icons adds nothing and breaks silhouettes.

## Freeze the high-risk categories

Byte-identically retain `UI Elements`, `Localisation`, `Shadows`, `Stationery`, the original `Readme.txt`/attribution, all duplicate-stem aliases, and anything transparent, animated, facial, or silhouette-critical. Prove it by hash, not by instruction.

## Material donors

Poly Haven is CC0 with a free API and no key. Use `GET /search?q=...&t=textures` for slugs and `GET /files/{slug}` for exact URLs; download the 1k/2k diffuse, verify declared `md5` and `size`, and credit "Powered by Poly Haven" (API condition, not licence condition). Reject any download host that is not `dl.polyhaven.org`. Apply detail as high-frequency transfer modulated inside the original albedo's value zones and masks, suppressed at tile edges, never as a full photographic overlay.

## Verification that actually catches the defects

Parent-owned, fresh, from the archives only:

1. Source SHA-256.
2. Path-set equality for every image.
3. Stem multimap equality.
4. Protected-category and alias byte-identity.
5. Per-file decode and manifest hash reconciliation.
6. Aspect ratio, integer uniform scale, dimension cap.
7. Alpha: exact `>=128` silhouette equality, zero-alpha preserved, **and** numeric error bounds. A silhouette-only check passes the BC7 flattening defect.
8. Every changed file genuinely differs (mean RGB delta floor) so a no-op is not counted as work.
9. Full and sample ZIP CRC; sample is an exact subset of the final candidate.

Then an independent read-only verifier on a **different model family** from the implementer, briefed to recompute from the archives, forbidden to read the parent's reports, and required to report `read_any_parent_report` and `mutations_made`. A same-family verifier is not independent.

## Delivery to chat

Full packs run 250-300 MB. Discord caps attachments around 20 MB (boosted guilds higher), so a full ZIP cannot be attached. Ship:

- a full pack ZIP kept on disk and cited by path/hash;
- a small sample ZIP of meaningful, material-bearing textures (a few MB);
- optional `<18 MB` delta volumes, each an ordinary ZIP of whole files (never raw split chunks), covering every changed path exactly once with bytes equal to the full pack.

Verify volume union == changed set, each path exactly once, each <= cap, each volume CRC, and byte-equality against the full pack. Give copy/replace instructions and say plainly that a delta must not be merged next to another pack with the same stems.

### Previews are part of the deliverable, not an optional extra

Attach the before/after, detail crop, 3x3 tile sheet and alpha panel in the **same message** as the acceptance summary, as trailing `MEDIA:` lines, before the owner has to ask. The owner judges this work visually; a report of hashes without pixels reads as no result. Keep the preview files pinned and read-only so a re-send is byte-identical.

When the owner replies with a bare `images?`, `pics`, or similar, re-attach those same pinned preview paths immediately. Do not regenerate renders, do not re-derive the preview, and do not answer with paths or descriptions instead of files.

### Attachment batching

A message that announces `batch 1 of N` must finish that batch in the same turn; an announced plan that stops after the first batch leaves the owner holding a partial pack with no signal. Send at most the number of files one message reliably carries, state the exact range, and continue with the next range in following turns under the same already-granted delivery authority. Never re-ask permission between batches when the owner already chose the full-delta option.

### Terse option selection

A one-letter or one-number reply (`B`, `2`, `yes gemini`) selecting from your own enumerated list is a complete instruction. Act on it without asking the owner to restate it.

## Pitfalls

- A worker's self-report is provenance, not evidence. Re-run the gates on the exact frozen bytes; the alpha defect in this workflow was found by the parent, not the worker.
- Version evidence paths per attempt (`PARENT-VERIFICATION-ATTEMPT-01.json`); never overwrite an earlier verdict.
- Freeze candidate bytes read-only (0444) after the writer exits, then re-hash after review to prove the review still applies.
- Stage durable copies and the pinned source into the profile's `work/artifacts/<pack>/` tree; scratch is prunable.
- Do not claim in-game or emulator compatibility without running the game. Texture-space validity is not rendering proof.
- Fan-derived derivative packs need rights clearance before any public repository or host upload; local delivery to the owner is not publication.
- `hermes chat --oneshot --image` is rejected by the gateway CLI; for a headless vision check, post the image to the approved provider's `/chat/completions` as a base64 `image_url` part and assert the returned model id and `finish_reason`.
- Do not silence-selecting a reviewer by relabelling it: an independent verifier must run on a different model family from the implementer, in its own execution, recomputing gates from the archives. Expect it to independently reconfirm the multimap, protected bytes and alpha the implementer already claimed — that redundancy is the value, not waste.
- Long verifier runs on a many-file pack take 10+ minutes of tool calls. Start it as a watched background job and poll the verdict file rather than the transcript; a growing `stream-json` event count is activity, not a verdict.

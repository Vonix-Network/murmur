# Logo / image-asset generation on servercheap (3D-quality marks)

When asked to produce or replace a Vonix logo / branded image asset, read this
first. It captures the *verified* reality of what image generation is available
and the decision tree for matching the existing 3D chrome marks.

## G0I image-model reality (verified, do not re-guess from scratch)

List models: `GET https://api.g0i.ai/v1/models` (Bearer = the custom_provider
api_key from `/root/.hermes/config.yaml`). ~57 models. Image-capable candidates
are anything matching image/sdxl/flux/gemini-*-image/nanobanana.

**Path shape (verified 2026-07-05): use `/v1/images/generations`, not
`/images/generations`.** The bare `/images/generations` path returns nginx 404;
`/v1/images/generations` returns 200. Do not strip `/v1` even though the base
URL is `https://api.g0i.ai` and the models endpoint accepts either form.

Probe results (verified this session):

| Model | Endpoint | Result |
|---|---|---|
| `sdxl-turbo-v3` | `/v1/images/generations` | ✅ 200 — ONLY working image model. Use `response_format:"b64_json"` (relative image URLs 404 — Pollinations-backed, ephemeral). |
| `nanobanana` | both | ❌ 500 "No images generated" (×2 retries) |
| `gemini-3.1-flash-image` | both | ❌ 500 |
| `gemini-2.5-flash-image-vision` | both | ❌ 500 |
| `gpt-image-2`, `gpt-image-2-high` | `/images/generations` | ❌ 404 (don't exist) |

The gemini-image / nanobanana 500s are an **upstream backend break**, not a
local config or auth problem — nothing fixable from the host. Re-probe before
relying on them; treat "broken" as the current default, not permanent.

### SDXL-Turbo limitations
- **Cannot spell** — never use for wordmarks / any legible text.
- **Cannot render clean flat-on inset 3D plaques** — it produces dramatic
  angled objects with lens flares and uneven lighting. Useless as a blank
  plaque background for compositing.

## Why Pillow can't match the original 3D marks

The original Vonix V badge is a true 3D render: environment-mapped chrome
(multi-light HDRI reflections, vertical light/dark bands), **chamfered extruded
bevels** (~2-4px chamfer, distinct front/side faces), a glossy violet-to-indigo
base with its own rim highlights, and an **inset well with ambient occlusion**
where the V sits. Flat 2D Pillow gradients cannot reproduce any of this — the
output looks cheap and dated ("Web 2.0 gel button") next to the source. Don't
ship a Pillow gradient as a "match" for a 3D-rendered brand mark.

### Source palette (sampled from vonix-logo.png, 328×328 RGBA)
- Purple base: `#7B3FE4`/`#8B4FF0` (top) → `#5A2EC8` (mid) → `#3A1F9E`/`#2A1670` (deep inset)
- Chrome V: `#E8EBF0`→`#C5CDD8` (top highlight) → `#8A95A8` (steel mid) → `#2A3550`→`#1C2438` (navy bottom)
- Lighting: key upper-left, fill right, bright ambient from above, dark navy floor reflection below.

## The right path: Blender headless (CPU-only)

Only a real 3D renderer matches the source. Blender works on this GPU-less box:
- `apt-get update -qq && apt-get install -y blender` (~400 MB; v4.0.2 verified).
- No GPU and **no reboot** needed. The post-apt "kernel 6.8.0-NNN, consider
  rebooting" message is a stock Ubuntu kernel-update nag, **unrelated to Blender**
  — Blender runs immediately (`blender --version`).
- Render headless: `blender -b scene.blend -P render.py` or build the scene
  entirely in a `-P` Python script (`bpy`). Use Cycles/Eevee on CPU.
- For chrome: a glossy/metallic shader + an HDRI studio environment map (not a
  procedural gradient), small chamfer bevels on the extruded glyphs, glossy
  clear-coat violet base with AO in the recess.

### Non-Blender fallbacks (lower fidelity)
1. **Material transfer** — map the *real* chrome pixels from the existing V
   render onto new letterforms so they inherit genuine 3D chrome. No install,
   no model; lower ceiling than Blender but keeps authentic source material.
2. **Hosted model via MCP** — an image MCP still needs a working backend.
   FLUX.1 or Ideogram (via Replicate/Fal, needs an API key) render 3D product
   logos AND legible text well. Local ComfyUI+SDXL is a non-starter here:
   no GPU → minutes per image on CPU, and SDXL still can't spell.

## Nav brand structure (SiteHeader.astro)

Public site = Astro at `/var/www/VonixNetworkHome-v13-work`, build to `dist/`,
served by nginx. Build:
`cd /var/www/VonixNetworkHome-v13-work && PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build`

Left zone of the header (`.vn-hud-zone-left`):
```
<a class="vn-brand">
  <span class="vn-brand-mark"><img src="/assets/vonix-logo.png" width="30" height="30"></span>
  <span class="vn-brand-text"><span class="vn-brand-name">VONIX</span></span>
</a>
```
So "replace the icon next to the text" = **swap the 30×30 badge image only**;
the "VONIX" HTML text stays. A combined "V + VONIX" plaque image would replace
BOTH the badge and the text — a bigger nav change. **Confirm scope before
building** (badge-only vs combined plaque). It's a PNG `<img>`, not an SVG.

## Verification discipline

- Sample the source mark's palette with Pillow+numpy before matching colors.
- Verify a generated asset's centering with a **hard pixel-bbox measurement**
  (numpy alpha/ink bbox vs plaque bbox), not the vision model's prose. The
  vision model repeatedly misreads small-caps optical weight as "left-shifted"
  even when plaque-center == text-center to 1px. Optical compensation (nudge a
  hero letter slightly right) is a legitimate *separate* choice — but make it
  on purpose, after confirming the geometry is actually centered.

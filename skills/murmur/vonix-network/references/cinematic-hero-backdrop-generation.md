# Cinematic hero backdrop generation (SDXL via g0i)

When you need a website hero backdrop — a landscape/scene painting, not a
logo/wordmark — the existing g0i `sdxl-turbo-v3` model is fit for the job
(unlike the "cannot spell / cannot render 3D plaques" limits that apply to
brand marks). Use this workflow.

## When to reach for this

- Operator asks for a new hero background image for a page
  (e.g. `/minecraft`, `/social`, `/about`).
- No brand-critical letterforms or logos needed in-image — text/CTAs sit as
  HTML on top of the backdrop.
- Target aspect is widescreen (16:9-ish) hero.

Do NOT use this workflow for:

- Logos, wordmarks, brand plaques — see the main
  `references/image-asset-generation.md` for why SDXL fails at those.
- Anything that must contain legible in-image text.

## Endpoint reality

`POST https://api.g0i.ai/v1/images/generations` (NOT `/images/generations` —
that path 404s). Bearer = the g0i custom_provider `api_key` from
`/root/.hermes/config.yaml`. Always pass `response_format: "b64_json"`; the
`url` responses point at ephemeral Pollinations mirrors that 404 later.

Working size for hero backdrops: `1024x576` (16:9). Larger sizes have not
been verified on this backend; upscale locally with Pillow `LANCZOS` instead.

## Candidate-and-rank workflow (2026-07-05, verified)

1. Load the g0i provider structurally from config (don't print the key):

   ```python
   import yaml
   cfg = yaml.safe_load(open('/root/.hermes/config.yaml'))
   provs = cfg.get('custom_providers', [])   # list-of-dict, NOT dict
   g0i = next(p for p in provs if 'g0i' in str(p.get('base_url', '')).lower())
   BASE = g0i['base_url'].rstrip('/')
   KEY  = g0i['api_key']
   ```

2. Generate 3–4 candidates in parallel with slightly different scene prompts
   (biome, time-of-day, subject). Keep each prompt short and stack in the
   "no text, no logo, ultra widescreen" negatives explicitly. SDXL-turbo
   generates a 1024×576 image in ~4–45s per call on this backend; parallelize
   in Python or `execute_code`.

3. Save each PNG under
   `/root/.hermes/image_cache/mc-hero-candidates/hero_<letter>.png`.

4. Compose a 2×2 contact sheet with Pillow, then rank with `vision_analyze`
   (prompt: "Which of A/B/C/D looks most like a cohesive cinematic <domain>
   hero backdrop suitable as a website hero — vibrant, wide composition, no
   text or artifacts? Rank them and briefly justify the best one."). The
   vision model is reliable for coarse "which is more usable as a hero,"
   which is what matters here — it's not being asked to eyeball pixel
   alignment, which is where it fails.

5. Upscale the winner to 2048×1152 with Pillow `LANCZOS` and save as
   `.webp` (quality 88, method 6). Copy to
   `/var/www/VonixNetworkHome-v13-work/public/assets/<page>-hero-showcase.webp`.

6. Reference the WebP directly in the page's `<picture>`/`<img>` and in the
   CSS `background-image` fallback:

   ```astro
   <source type="image/webp" srcset="/assets/minecraft-hero-showcase.webp" />
   <img src="/assets/minecraft-hero-showcase.webp" ... />
   <div class="vn-page-hero-fallback"
        style="background-image: url(/assets/minecraft-hero-showcase.webp);"></div>
   ```

7. Build and verify:

   ```bash
   /root/.nvm/versions/node/v22.22.2/bin/node node_modules/astro/astro.js build \
     && chmod -R a+rX dist
   ```

   Then `browser_navigate` to the page and check
   `document.querySelector('.vn-page-hero-img').naturalWidth` matches the
   upscaled dimensions.

## Prompt seeds that worked for Minecraft (keep as a starting point)

- "wide cinematic minecraft landscape hero image, epic vibrant biome vista,
  sprawling forest mountains waterfall, floating islands, magical purple
  violet sky glow, dramatic god rays, blocky voxel painterly aesthetic,
  atmospheric fog, ultra widescreen, no text, 4k"
- "cinematic minecraft castle mega base on cliff at night, glowing lanterns,
  violet aurora sky, distant mountains, blocky voxel painterly aesthetic,
  dramatic lighting, ultra widescreen, no text, 4k"
- "wide cinematic minecraft village at sunset in mountains with river, blocky
  voxel painterly, warm and violet sky, no text, ultra widescreen, 4k"

Adapt the biome/style keywords for other Vonix products (Social, Network,
About) while keeping the "no text, no logo, ultra widescreen, 4k" tail
identical to suppress SDXL's tendency to hallucinate captions and watermarks.

## Pitfalls

- Do not upload a source URL as the site hero raw — always resave locally
  under `public/assets/` so the deployed dist copy has the file too. Missing
  files under `dist/assets/` show up as broken hero images in production
  because nginx has no upstream to fall back to.
- Never leave `hero-a.png` / temporary candidate PNGs in `public/assets/`;
  they will ship to production. Only the chosen upscaled WebP goes into
  `public/assets/`.
- SDXL-turbo occasionally produces a small figure or Steve-like character in
  landscape prompts. Vision-rank explicitly against that; pick a clean
  scene without characters when the hero has a foreground CTA button.
- `execute_code` output can contain the raw provider dict if you print it —
  always print `bool(g0i.get('api_key'))`, never the value.

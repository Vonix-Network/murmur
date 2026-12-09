# Vonix home-site (`vonix.network`) — frontend editing & verification

Source: `/var/www/VonixNetworkHome-v13-work` (Astro static). Build →
`cd /var/www/VonixNetworkHome-v13-work && PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build`
emits to `dist/`, served statically by nginx. Cloudflare fronts it; the HTML is
served `cache-control: no-cache` / `cf-cache-status: DYNAMIC`, so a rebuilt page
goes live immediately — **no CDN purge needed** for HTML. Hashed assets in
`/assets/` are content-addressed; a same-named replacement (e.g. a logo PNG you
overwrite) is also picked up because the build copies `public/` verbatim into
`dist/` and the reference path is stable.

## Component map (the bits that bite)
- `src/components/SiteHeader.astro` — the **top nav**. Brand mark + VONIX wordmark
  live in `.vn-brand` (left zone). Nav chips are inline-SVG glyphs in the `ICONS`
  record. `data-astro-cid` for this component seen as `ctg3m53h`.
- `src/components/SiteFooter.astro` — the **footer** has its OWN copy of the brand
  mark (`.vn-brand-mark` + `.vn-brand-mark-inner`), `data-astro-cid` `gcn2mc3v`.
  Changing the header brand does NOT touch the footer — they're independent
  components. If asked to change "the logo", confirm whether they mean nav only
  or both.

## Brand mark was CSS-drawn, not an `<img>`
The original `.vn-brand-mark` (30×30) was a pure-CSS icon: a `var(--vn-grad)`
rounded box + an inset `.vn-brand-mark-inner` span + a `::after` pseudo-element
filled with `var(--vn-grad-h)` that drew the "V". To swap in a real image:
1. Drop the asset in `public/assets/` (transparent-PNG logos sit cleanly on the
   dark header — verify true transparency, see pitfall below).
2. Replace the inner `<span class="vn-brand-mark-inner">` with
   `<img src="/assets/<file>.png" alt="" class="vn-brand-mark-img" width="30" height="30" loading="eager" decoding="async" />`.
3. In the scoped `<style>`, strip the gradient `background`, `box-shadow`,
   `.vn-brand-mark-inner`, and the `.vn-brand-mark::after` rule. Keep the 30×30
   box + `place-items:center`; add `filter: drop-shadow(0 0 10px var(--vn-accent-glow, rgba(124,58,237,0.55)))`
   to keep it lit on the dark HUD bar, and a `.vn-brand-mark-img { width:30px; height:30px; object-fit:contain; display:block; }`.

## Verification pattern (DO THIS — the eyeball lies at 30px)
`browser_vision` / `vision_analyze` **repeatedly misread the 30px nav badge** as a
"flat thin purple V" even when the new 3D image was rendering correctly, and kept
conflating it with the footer mark. Do not trust vision alone for tiny chrome.
Trust this ladder instead:
1. **Served HTML references the asset** — `curl -s https://vonix.network/ | grep vonix-logo`.
2. **Asset serves + bytes match** — `curl -sI .../assets/<file>.png` shows `200` +
   `image/png`, and `curl -s .../assets/<file>.png | md5sum` equals the local
   `dist/assets/<file>.png` md5.
3. **Live DOM proof** (most decisive) — `browser_console` expression returning the
   `<img>`'s `complete`, `naturalWidth/Height`, `getBoundingClientRect()` size, and
   computed `display`/`opacity`. `complete:true` + `naturalWidth>0` + non-zero box
   = the image is loaded and painting. This settled the "is it actually there"
   question the screenshots couldn't.
4. Only then a screenshot, and crop tightly (Playwright
   `page.locator('header .vn-brand').screenshot(...)`) — a full-page shot shrinks
   the 30px mark below what the vision model can read.

## Pitfall: "white background" in the chat image preview
A logo PNG that looks like it has a white background in the chat viewer may
actually be fully transparent (alpha 0) — the white is the viewer backdrop.
Confirm with PIL before assuming you need to key out a background:
`python3 -c "from PIL import Image; im=Image.open('f.png').convert('RGBA'); px=im.load(); print(px[2,2], px[im.size[0]-3,2])"`.
Corner alpha 0 → transparent, drops straight onto the dark header.

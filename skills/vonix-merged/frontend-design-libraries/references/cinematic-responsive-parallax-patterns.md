# Cinematic Responsive Parallax Patterns

Reference source inspected with Playwright: `https://playerx.qodeinteractive.com/elementor/parallax-home/` (PlayerX Parallax Home, Qode Interactive).

Use these patterns as design-language inspiration only. Do not copy proprietary template code, art, photos, or assets.

## Core lesson

Modern gaming/community landing pages do not need to be made only from UI cards, SVG grids, gradients, and component-library effects. PlayerX shows a stronger pattern:

> Let full-bleed imagery carry the emotional world; let UI components handle navigation, conversion, and content rhythm.

The page feels memorable because large images establish the vibe before the visitor reads. Background art, cropped character imagery, video thumbnails, and section-scale photography do more brand work than decorative elements alone.

## Verified structure and responsive behavior

Desktop inspection found a compact parallax landing page made of repeating modules:

1. Full-screen hero with a 1920×1100 image background, centered headline, short paragraph, and one CTA.
2. Image-backed parallax row with left-aligned content: “Welcome To Dangerzone!” + two CTAs.
3. Image-backed parallax row with right-aligned media/tab module: “Watch And Learn!” + Twitch/Youtube/Mixer tabs + video thumbnail.
4. Image-backed manifesto section: “Dear Contenders, Fight Fair And Hard!” centered over background art.
5. Newsletter signup section.
6. Image-backed details section: “Game Specifications” + Specs/Trophies/Achievements tabs.

Measured responsive behavior:

- Desktop `1440×1100`: page width matched viewport (`scrollW=1440`), height about `5104px`; desktop header active; parallax backgrounds used `background-attachment: fixed` and `background-size: auto`.
- Tablet `768×1024`: mobile header active; page width matched viewport (`scrollW=768`); parallax backgrounds changed to `background-attachment: scroll` and `background-size: cover`.
- Mobile `390×844`: mobile header active; page width matched viewport (`scrollW=390`); parallax backgrounds stayed `scroll + cover`; section content narrowed to ~`300px` with ~`45px` side gutters; buttons and tabs stacked vertically where needed.
- Only off-canvas side-menu elements sat outside the viewport by design. The document itself did not create horizontal scrolling on mobile.

## Why it feels future-facing/responsive

### 1. Art-directed images, not fragile layout art
The key image layers are allowed to crop. They do not need every pixel visible to work. This makes them robust across desktop, tablet, and mobile.

Pattern:

```css
.cinematic-section {
  min-height: clamp(680px, 75vh, 920px);
  background-image: var(--section-art);
  background-position: center top;
  background-size: cover;
  background-repeat: no-repeat;
}

@media (min-width: 1025px) {
  .cinematic-section[data-parallax="true"] {
    background-attachment: fixed;
    background-size: auto;
  }
}

@media (max-width: 1024px) {
  .cinematic-section {
    background-attachment: scroll;
    background-size: cover;
  }
}
```

Keep the important subject in a safe crop zone, or provide breakpoint-specific art crops.

### 2. Desktop gets parallax; mobile gets stability
PlayerX disables fixed-background parallax on tablet/mobile. This is important: `background-attachment: fixed` is janky or ignored on many mobile browsers.

Rule:

- Desktop: parallax/fixed image can create depth.
- Tablet/mobile: use scroll backgrounds + cover crops; keep the drama with image composition, not scroll trickery.

### 3. One job per section
The page succeeds because every band has a single purpose:

- Hero = emotional hook + CTA
- Welcome = pitch
- Watch = media proof
- Manifesto = values/community tone
- Subscribe = conversion
- Specs = details

This modular rhythm makes the page easier to reorder, A/B test, seasonally reskin, and adapt to different devices.

### 4. Content floats over image worlds
Text/card blocks are placed left, right, or center over cinematic backgrounds. The backgrounds set the mood; the content blocks stay simple.

For a modern community platform, do not put everything inside generic glass cards. Use an image-world as the canvas, then float product/community modules on top.

### 5. Strong typographic compression
The design uses condensed, all-caps headings and large line-height. This is gamer-appropriate and very scannable. On mobile, headings remain large but wrap into dramatic poster-like blocks.

Apply with caution: keep body copy short because oversized display text consumes vertical space quickly on mobile.

## Image use beats element-only decoration

PlayerX’s vibe comes from:

- Full-bleed hero image.
- Repeated section-specific background images.
- Cropped character/world art that can extend beyond the immediate content block.
- Video thumbnail imagery as content proof.
- Minimal accents: red active states, angular buttons/tabs, small dividers.

This is a useful correction when a redesign starts leaning too much on gradients, icons, grids, SVG particles, or component-library cards. Those are accents; the emotional anchor should often be a real image.

## Adaptation for Vonix / social gaming platform

Use this pattern to make Vonix feel more alive and less abstract:

### Homepage image strategy

- Hero: use a real cinematic Minecraft/Vonix world shot or composed community artwork, not only shader/glow backgrounds.
- Platform preview: layer real Social UI cards over the image world, not on a blank abstract gradient.
- Community spotlight: use actual Build of the Week screenshots as large crops.
- Server/world sections: each major server gets one strong background/crop, with a short content card and CTA.
- Social proof: use real feed posts, avatars, rank badges, build screenshots, event banners, and supporter cards.

### Recommended Vonix section flow inspired by PlayerX

1. **Cinematic platform hero**
   - Background: strong Vonix/Minecraft world image.
   - Foreground: “One identity. Every server, post, rank, and memory.”
   - CTA: Create Profile / Explore Servers.
   - Product-real overlay: profile card + feed card + XP/rank/status card.

2. **Welcome / identity section**
   - Left text card: explain Vonix Social as the persistent identity layer.
   - Right or background art: player/world image.
   - CTA: Open Social / Link Minecraft.

3. **Watch / community media section**
   - Tabs: Builds, Clips, Events, Tutorials, Livestreams.
   - Use real thumbnails or screenshots, not generic illustration.

4. **Community manifesto**
   - Big centered statement: “Build fair. Play hard. Carry your legacy.”
   - Brief copy about moderation, memories, friends, ranks, and community history.

5. **Join / account conversion**
   - Email/register CTA or Social account CTA.
   - If newsletter remains, frame it as drops/events/build spotlights.

6. **Details / dashboard preview**
   - Tabs: Profile, Stats, Ranks, Friends, Donations, Security.
   - Preview the real account dashboard surfaces.

## Component/library implications

Use component libraries as supporting craft, not the whole vibe:

- **ReactBits / WebGL shader**: one background accent max, ideally behind the hero only. Do not let shader noise replace real art.
- **Magic UI**: NumberTicker, AnimatedList, Marquee, AnimatedBeam for live proof and connective tissue.
- **Aceternity**: spotlight cards / hover borders for floating product cards over imagery.
- **shadcn/Radix**: tabs, dialogs, dashboard/account controls.
- **Images/assets**: must be planned as first-class design primitives alongside tokens and components.

## Implementation guardrails

- Use licensed/original images only. Do not lift template art.
- Prefer art-directed crops: desktop, tablet, mobile versions when the subject would otherwise crop badly.
- Add dark scrims/gradient overlays for text legibility instead of lowering image contrast globally.
- Disable fixed-background parallax on mobile/tablet; use static `cover` images there.
- Respect `prefers-reduced-motion`; parallax and drift should be optional.
- Keep section content narrow over busy art: 300–600px depending on viewport.
- Validate with Playwright at desktop, tablet, and mobile widths. Minimum checks: `scrollWidth === clientWidth`, header mode switches correctly, key image subject remains visible, CTA remains above/near fold.

## Red flags

- A “modern gaming” landing made only of gradients, glows, abstract geometry, and UI cards.
- Full-page parallax that stays fixed on mobile.
- Important text placed over a busy image with no local scrim.
- Hero screenshots/mockups with no emotional world art.
- Image crops that show empty background on mobile while the subject is offscreen.
- Treating background images as decorative afterthoughts instead of the main mood-setting layer.

## Rebuild pitfalls (learned from real Vonix stage 1–3 rebuild)

Check every one of these before shipping a cinematic-hero rebuild. Each bit us in a real session.

1. **Reveal-on-scroll classes on above-the-fold content stay at `opacity: 0`.** Astro/BaseLayout patterns commonly wire an `IntersectionObserver` for `.vn-reveal` / `.reveal` / `data-animate` with something like `rootMargin: '0px 0px -10% 0px'`. Elements inside the initial viewport can fail to trigger. **Never put reveal classes on hero children that must render on first paint** — the eyebrow pill, headline, CTAs, and any product-preview card row. Symptom: elements are in the DOM with correct `getBoundingClientRect`, visible in the accessibility snapshot, but invisible on screen because computed `opacity: 0`. Reveal is for below-the-fold sections only.

2. **Missing `bgImage` assets fail silently** and the "cinematic" hero becomes an empty gradient panel. Always verify `test -f public/assets/<name>` before wiring the prop. If no real screenshot exists, ship a hand-authored SVG scene (layered voxel islands, orbits, glow filters, gradient horizon) as a controllable placeholder — it beats a flat wash and gives real art direction while a Blender/AI asset is in flight.

3. **Live stat placeholders (`—` / `--`) look broken to users and to vision review models.** For any hero counter that hydrates from an API, mark the wrapper with an `is-loading` class, style child `<strong data-stat>` with a shimmer background, and clear the class from a `finalize()` step that runs on **both** the success and catch branches — never let `try/catch{}` leave the loading state stuck. A missing API is expected in dev; shimmer > em-dash.

4. **Old FUI/HUD hero cards fight cinematic backgrounds.** Frosted `backdrop-filter: blur(20px) saturate(140%)` panels with corner brackets were designed to *contain* WebGL shader content. When switching to an image-led hero, delete the card and its corner brackets — do not stack it on top of the photo. Replace with centered copy over a strong vignette (`radial-gradient(ellipse 90% 60% at 50% 6%, transparent 0, rgba(6,4,16,0.6) 70%)` + a bottom linear fade to page bg) and a subtle grain grid.

5. **Journey/step grids with `auto-fit minmax(180px, 1fr)` orphan the last item** at intermediate widths — a 4-step sequence becomes 3+1 and looks like a layout bug. For fixed-count sequences use explicit `repeat(4, 1fr)` → `repeat(2, 1fr)` at ~1080px → `1fr` at ~560px. Do not trust `auto-fit` for numbered sequences.

6. **Feature-card body copy at `var(--vn-text-soft)` (or generic gray `#8a8a9a`-ish) fails contrast** against very dark platform surfaces (`rgba(8,5,20,0.75)`+). Bump card body text to `#cfc8e6` or lighter. Kicker text on colored accent (violet `#a78bfa`) is fine; body copy is not.

7. **Ticker/marquee full-bleed bands cause `document.scrollWidth > innerWidth`** on narrow viewports even when each band internally uses `overflow: hidden`. Ship a global `html, body { overflow-x: hidden }` guard as part of the same commit. Also stack hero CTAs full-width at `min-height: 48px` under 580px so tap targets meet the 44×44 baseline.

8. **Heavy decorative Svelte/React islands behind cards look dated fast** (MatrixRain, particle rain, generic starfields). When rebuilding for a "modern webapp platform" feel, delete these islands rather than restyling them — the new visual language should carry itself. Also removes hydration cost.

## Image assets: raster-first with SVG fallback (drop-in pattern)

**User preference to embed** (learned from Vonix rebuild sessions): the user wants **actual asset images (PNG/WebP/JPG/AVIF), not SVG** whenever possible. SVG scenes are only acceptable as *placeholders* while real rasters are being sourced. When redesigning image-led pages, do not treat a hand-authored SVG as the finished art — treat it as scaffolding that the real image will replace.

**How real assets get produced on this project**: raster files are hand-authored/rendered externally and dropped into `public/assets/` — that's how `social-preview.png`, `about-hero.png`, `network-hero.png`, etc. were made. The site does not generate assets at build time. Design the code so a raster file appearing in `public/assets/` is enough to swap the visual — no code change needed.

**The pattern that works** — raster-first `<picture>` with SVG fallback layered underneath:

```html
<div class="vn-page-hero-bg" aria-hidden="true">
  <picture class="vn-page-hero-picture">
    <source type="image/avif" srcset="/assets/hero-world.avif" />
    <source type="image/webp" srcset="/assets/hero-world.webp" />
    <img
      class="vn-page-hero-img"
      src="/assets/hero-world.jpg"
      srcset="/assets/hero-world.jpg 1x, /assets/hero-world@2x.jpg 2x"
      alt=""
      fetchpriority="high"
      decoding="async"
      onload="this.closest('.vn-page-hero-bg').classList.add('has-raster')"
      onerror="this.remove()"
    />
  </picture>
  <div class="vn-page-hero-fallback" style="background-image: url(/assets/cinematic-scene.svg);"></div>
  <div class="vn-page-hero-vignette"></div>
</div>
```

```css
/* SVG placeholder shows by default; hidden once raster reports load */
.vn-page-hero-bg.has-raster .vn-page-hero-fallback { display: none; }
```

Why each detail matters:

- **`onload` marks parent `.has-raster`, not the other way around.** An `onerror`-based hide would hide the SVG *before* the raster's 404 fires, briefly showing nothing. `onload` fires only on real image bytes, so the SVG fallback stays visible until then.
- **`onerror="this.remove()"`** strips the `<img>` when the raster is missing so it doesn't consume clicks or a11y focus while the SVG fills the frame.
- **AVIF → WebP → JPG source order** lets modern browsers pick the smallest format and falls back gracefully. Skip AVIF if the pipeline can't produce it — just don't reference a non-existent file.
- **`fetchpriority="high"` + `decoding="async"`** on the hero raster keeps LCP fast without blocking the parser.
- The raster and SVG use **identical `position/inset` and animation** (`vn-hero-parallax`) so the swap is invisible — no reflow, no crop shift, same parallax drift.

**Consequence for design work**: draw the SVG placeholder in the same composition, color palette, and safe-zone as the intended raster. When the real raster lands it should occupy the same visual space and vignette shape — otherwise the swap-in will feel jarring even though the code path is seamless.

**Shared hero shell across pages**: extract `.vn-page-hero` + `.vn-page-hero-bg` + `.vn-page-hero-picture` + `.vn-page-hero-inner` styles into a global CSS scope so every top-level page uses the same shell. Each page references its own asset (`hero-world.jpg`, `minecraft-hero.jpg`, `social-hero.png`, `about-hero.png`) but the shell is one implementation. This is how you unify visual language across `/`, `/minecraft`, `/social`, `/about` without duplicating hero component variants — and it means dropping a new raster into `public/assets/` is the only thing needed to reskin a page's hero.

## Rebuild sequence that worked (rollback-safe, 4 commits)

For any "make our landing feel like a modern gaming/community platform" ask:

1. **Baseline snapshot commit** first. `git add -A && git commit -m "chore: snapshot pre-optimization WIP"`. Captures whatever WIP already exists so every later stage has a clean parent to reset to. Every follow-up commit body includes an explicit `Rollback: git reset --hard <parent-sha>` line.
2. **Stage 1 — reposition in place.** New hero copy + CTA hierarchy (primary = Create Profile, secondary = Explore, demote Discord), add `bgImage` pointing at a hand-authored SVG scene, drop a 3-card product preview row into Hero's `extras` slot (Profile / Feed / Live). Small blast radius, keeps existing `<Hero>` component.
3. **Stage 2 — additive platform sections.** New pillar grid (4 cards: Identity Graph / Community Timeline / Live Ops / Commerce+Perks), orbit visual, player journey band. Purely additive beneath the hero.
4. **Stage 3 — replace the hero shell.** Delete `<Hero>` import, delete the FUI card, build a bespoke `<section class="vn-home-hero">` with vignette + parallax + animated gradient title. Do this last so if it explodes you still have Stage 1+2 as a working page.
5. **Mobile polish commit.** Global overflow guard, stacked CTAs at 48px, orbit chip scale-down at 480px.

`npm run build` + `npm run preview` + `browser_vision` visual review between each stage. Vision catches empty-dash stats, orphaned grid items, and low-contrast body copy that pure DOM inspection misses. Vision reports that mention a "large empty vertical gap" often mean the Split/Border-glow panel is 600px+ tall with a small `<img>` inside — the fix is the panel art, not a missing section.

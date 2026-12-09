# Minecraft public showcase layout

Use when editing the public `/minecraft` page in `/var/www/VonixNetworkHome-v13-work` after the LPS-style redesign.

## Current layout intent

The page is patterned after `https://new-lps-website.vercel.app/`:

- A wide, image-first hero with no visible marketing copy.
- One centered CTA in the hero: **Discord the Universe** → `#all`.
- The rotating live-server bar directly follows the hero.
- The full-width server showcase rows start directly after the rotating bar.
- No separate heading block such as `Every server, its own story` above the list; that content made the rows misalign with the reference rhythm.

## Source files

- Page: `src/pages/minecraft/index.astro`
- Server rows island: `src/islands/ServersMagazine.svelte`
- Static build output: `dist/`
- Hero asset currently used: `public/assets/minecraft-hero-showcase.webp`

## Implementation pattern

In `src/pages/minecraft/index.astro`:

- Use a page-local hero class, e.g. `mc-hero-image-only`, alongside `.vn-page-hero`.
- Keep an accessible hidden `<h1 class="vn-sr-only">Vonix Minecraft servers</h1>` even when visible hero copy is removed.
- Use the new hero raster directly in both `<picture>` and fallback.
- Remove old hero copy and the old three-button cluster.
- Keep one CTA:
  ```html
  <a class="vn-theme-btn mc-hero-discover" href="#all"><span class="vn-btn-title">Discord the Universe</span></a>
  ```
- Put the showcase outside the constrained `Section` component so rows can span full viewport width.
- Remove `.mag-lead` for this page when the requested design is image hero → ticker → rows.
- Override island margin from the Astro page with a global selector:
  ```css
  :global(.mc-showcase-full .magazine) { margin-block: 0 !important; }
  ```
  `!important` is intentional here because the Svelte component owns `.magazine { margin-block: ... }` in scoped CSS.

## Verification ladder

Run from `/var/www/VonixNetworkHome-v13-work`:

1. Build and permissions:
   ```bash
   node node_modules/astro/astro.js build && chmod -R a+rX dist
   ```
2. Browser/DOM verification on `https://vonix.network/minecraft/?verify=<tag>`:
   ```js
   (() => {
     const hero = document.querySelector('.mc-hero-image-only');
     const marquee = document.querySelector('.vn-tone-flat');
     const first = document.querySelector('.mag-row');
     const img = document.querySelector('.mc-hero-image-only .vn-page-hero-img');
     const btn = document.querySelector('.mc-hero-discover');
     const r = (el) => { const b = el?.getBoundingClientRect(); return b && { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), bottom: Math.round(b.bottom) }; };
     return {
       hero: r(hero),
       marquee: r(marquee),
       firstRow: r(first),
       gapHeroToMarquee: Math.round((marquee?.getBoundingClientRect().top || 0) - (hero?.getBoundingClientRect().bottom || 0)),
       gapMarqueeToFirst: Math.round((first?.getBoundingClientRect().top || 0) - (marquee?.getBoundingClientRect().bottom || 0)),
       img: { src: img?.currentSrc, complete: img?.complete, naturalWidth: img?.naturalWidth, naturalHeight: img?.naturalHeight },
       button: { text: btn?.textContent.trim(), href: btn?.href },
       scrollWidth: document.documentElement.scrollWidth,
       viewport: window.innerWidth,
     };
   })()
   ```

Expected:

- `button.text === 'Discord the Universe'`
- hero image loaded with nonzero natural dimensions
- `gapHeroToMarquee === 0`
- `gapMarqueeToFirst === 0`
- first row `x === 0`
- row width equals viewport minus scrollbar gutter
- no horizontal overflow (`scrollWidth <= viewport` or equal to content width minus overlay-scrollbar gutter)

## Pitfalls

- Do not leave the old `Every server, its own story` block above the list when the operator asks for LPS alignment; it creates a 60px+ gap and breaks the edge-to-edge row rhythm.
- Do not leave the old `#leaderboard` "How it works" panel below the list on this page — the operator wants the last server row flush with the site footer. The block belongs on the leaderboard page instead. Removing it also drops the `LeaderboardPreview` + `SITE` imports; delete them together to keep the build clean.
- Last-row-to-footer gap: the `.magazine` island has its own outer margin AND the site `.vn-footer` has `margin-top: 128px`. A single override is not enough. Ship all three page-scoped globals together:
  ```css
  :global(.mc-showcase-full .magazine) { margin-block: 0 !important; }
  :global(.mc-showcase-full .magazine .mag-row:last-child) { padding-bottom: 0 !important; }
  :global(body:has(.mc-showcase-full) .vn-footer) { margin-top: 0 !important; }
  ```
  Verify via `getBoundingClientRect()`: the gap between last `.mag-row` and `footer.vn-footer` must be `0`.
- Astro build node version: `node node_modules/astro/astro.js build` refuses on Node 18.19 with "Node.js v18.19.1 is not supported by Astro" — always call the nvm-pinned binary explicitly: `/root/.nvm/versions/node/v22.22.2/bin/node node_modules/astro/astro.js build`.
- Do not use vision-model guesses for fine alignment. Use `getBoundingClientRect()` and explicit gap calculations.
- If using an uploaded/reference image in the hero, copy it to `public/assets/` and verify dimensions with Pillow or browser natural dimensions before build.
- Keep the server rows full-width by avoiding the generic `Section` wrapper around `ServersMagazine` for this layout.
- Public list staleness after admin edits: `dist/data/servers-with-media.json` is a build-time snapshot. Toggles like `hide_port` land in Postgres immediately but the public page keeps the old value until the next `astro build`. When an operator reports "admin change didn't take effect," first check the DB (`sudo -u postgres psql -d venary_beta -tAc "SELECT name, hide_port, port FROM mc_servers"`) and the live `api.vonix.network/minecraft/servers` payload — if both reflect the change, the fix is a rebuild, not a code bug.

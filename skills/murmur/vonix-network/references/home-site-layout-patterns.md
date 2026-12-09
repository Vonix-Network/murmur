# `vonix.network` home-site layout patterns

The marketing site at `/var/www/VonixNetworkHome-v13-work` (Astro) has bitten the
agent multiple times on the same recurring layout problems. This file captures
the patterns and the working solutions so future sessions don't burn iterations
re-discovering them.

## Pitfall 1: Vision-vs-DOM disagreement on alignment

**The trap:** when the operator says "still pushed right" / "still off", and
you're measuring `getBoundingClientRect()` showing dead-center math, you will
be tempted to keep going to `browser_vision` for a second opinion. Don't.

The vision tool routinely **misjudges sub-50px alignment** on the headless
browser screenshot. In one session the DOM said `navCenter=633, vpCenter=632.5`
(off by 0.5px) and vision said "noticeably shifted left." Vision was wrong.

**Rules:**
- DOM `getBoundingClientRect` math is **authoritative** for "is element X
  centered?" Within 2px, declare it solved and move on.
- When math says symmetric but the operator still complains, the bug is
  **NOT centering math** — it's something else (cluster weight, overflow,
  z-index, padding inheritance, breakpoint failure, …). Pursue THAT lead.
- Headless Chromium has a phantom scrollbar gutter that real users with
  overlay scrollbars on macOS/iOS/modern Linux DON'T see. `window.innerWidth`
  returns 1280 while `document.documentElement.clientWidth` returns 1265 —
  the latter is what users see. Center against the latter.

## Pitfall 2: "Center between unequal-weight clusters" is unsolvable in pure CSS

The HUD nav has three zones: left (VONIX logo), center (nav pill), right
(SIGN IN + CREATE ACCOUNT + maybe avatar). When the right cluster is heavier
than the left (logged-out is 351px vs left 112px), there's no single CSS
property that makes the nav "look centered between the brand and the auth
cluster" while the brand and auth pin to their respective viewport edges.

You can choose ONE of these — not both:

A) **Bar-geometric centering**: `grid-template-columns: 1fr auto 1fr` +
   `justify-self: center`. Nav sits at viewport midpoint. Gap-left and
   gap-right are unequal. Both side clusters can pin to viewport edges.
   *Operator-preferred 2026-06-21.* Looks "off-center" because the right
   cluster is closer to the pill than the left, but it IS geometrically
   centered. Defensible because the brand and auth cluster genuinely pin to
   edges as requested.

B) **Optical/edge-symmetric centering**: flex with two spacers (`flex: 1`)
   between zones. Nav sits at optical midpoint — `gap-left == gap-right`
   between inner cluster edges. But this means left and right clusters
   DON'T sit flush to their viewport edges; they float inward as one big
   group around the pill. Some operators prefer this; the 2026-06-21
   operator did not.

C) **Don't try to center 6 nav items between heavy clusters.** Diet the
   right cluster instead — see Pitfall 3.

**Recommended decision tree:**
1. Ask the operator: "do you want the brand and auth flush to the edges, or
   centered around the nav pill?"
2. If flush-to-edges → grid 1fr-auto-1fr (option A).
3. If centered-around-nav → flex with spacers (option B).
4. If they object to either → it's a content problem, not a layout problem.
   Diet the right cluster.

## Pitfall 3: When the operator says "we have too much, need to rethink the components" — STOP NUDGING

After 4+ iterations of centering attempts (absolute-positioning, grid 1fr-
auto-1fr, flex with spacers, etc.), if the operator says some variant of
"there's still stuff hiding under the center pill, I think we have too much
need to rethink the components," **the answer is NOT another layout attempt.
The answer is reducing what's in the bar.**

That session's resolution:
- Removed `▸ STATUS` breadcrumb (active nav chip already conveys section)
- Removed `14 ONLINE` status pill (LiveTicker above already conveys this)
- Removed `⌘K` kbd-hint chrome (rarely-used affordance + a11y-hostile)
- Demoted Support from primary nav (utility, not destination)
- Compacted search to a 36px circle icon button

This contracted the right cluster from 522px → 351px and made the centering
question moot. The lesson generalizes:

**On the 3rd "still off" iteration, audit what's IN the bar, not the math
that positions it.** Catalog each element in a table (necessary? duplicated
elsewhere? mobile-hostile?), kill anything that doesn't earn its slot, then
re-attempt centering.

## Pitfall 4: Mobile auth + hamburger collision (<900px)

`.vn-hud-auth` (the inline SIGN IN + CREATE ACCOUNT cluster) defaults to
`display: inline-flex` everywhere. The mobile hamburger toggle hides itself
≥900px. **Without a mobile rule, both show on phones** — the fat CREATE
ACCOUNT pill collides into the VONIX wordmark.

Fix in `SiteHeader.astro`:
```css
.vn-hud-auth { display: inline-flex; align-items: center; gap: 0.5rem; }
@media (max-width: 899px) { .vn-hud-auth { display: none; } }
```

Mobile auth then lives inside the hamburger drawer via
`<HeaderUser mobile={true} … />`.

## Pitfall 5: `.vn-btn-box` is `inline-flex` + `flex-wrap` — defaults to left-aligned items

In `global.css`, `.vn-banner-section .vn-btn-box` is `inline-flex` + `flex-
wrap: wrap`. When wrapped (which happens on mobile when buttons exceed row
width), internal items justify to `flex-start` — i.e. flush left — while the
sibling text/eyebrow/title are all centered via `is-centered` modifier.
Result: buttons sit left while everything else centers. Looks like a bug.

Fix:
```css
.vn-banner-section.is-centered .vn-btn-box {
  justify-content: center;
  align-self: center;
}
```

Apply this whenever a centered hero variant uses `.vn-btn-box` for CTAs.

## Pitfall 6: Standalone `.vn-cta-discord` outside Hero.astro renders icon stacked above label

The base class `.vn-theme-btn` is `display: inline-block`. Inside Hero.astro
the SVG icon + label live inside `.vn-btn-title` which has its own flex
setup — so the icon sits inline. But when the Discord CTA is used OUTSIDE
the hero (e.g. the bottom "door is open" CTA panel on `/`), with raw `<svg>`
+ `<span>` directly inside `<a class="vn-theme-btn vn-cta-discord">`, the
inline-block button stacks them vertically — bloating the button to ~72px
while the sibling BROWSE SERVERS sits at 50px.

Fix once in `global.css` so every standalone usage works:
```css
.vn-cta-discord {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.55rem;
}
```

For paired CTA rows, also force equal heights:
```css
.vn-cta-actions { align-items: stretch; }
.vn-cta-actions > .vn-theme-btn { min-height: 54px; }
```

## Pitfall 7: `width: 92vw` is correct for the hero card on mobile, NOT `max-width: min(820px, 92vw)`

The old hero card used `max-width: min(820px, 92vw)` which keeps the card
narrow on desktop but bumps to 92vw on mobile. The operator wanted a
proper "intro section" feel — bigger card filling more of the viewport.

Working values (2026-06-21):
```css
.vn-content-box.vn-hero-card {
  width: min(1200px, 75vw);    /* desktop: 75% of vw, capped at 1200 */
  max-width: 100%;
  min-height: 70vh;            /* real intro-section anchoring */
  margin-inline: auto;
  display: flex;
  flex-direction: column;
  justify-content: center;     /* centers all child content vertically */
  align-items: center;         /* and horizontally */
  text-align: center;
  /* heavier transparency so shader reads through */
  background:
    radial-gradient(ellipse 80% 60% at 50% 0%,
      rgba(167, 139, 250, 0.08) 0%, transparent 60%),
    linear-gradient(180deg,
      rgba(17, 13, 37, 0.22) 0%,
      rgba(10, 7, 22, 0.38) 100%);
  backdrop-filter: blur(20px) saturate(140%);
}
@media (max-width: 580px) {
  .vn-content-box.vn-hero-card {
    width: 92vw;
    min-height: 60vh;
    padding: 1.75rem 1.25rem;
    border-radius: 14px;
  }
}
```

Transparency alphas dropped from .68/.84 → .22/.38, blur boosted from
14px → 20px to compensate. The shader streaks now read through the card
while text contrast is preserved by the heavier blur.

## Cache-busting iterative builds

After every Astro build, append a query string to the URL when re-fetching
in the browser tool. Cloudflare + browser cache will otherwise return the
previous build's HTML and CSS, making it look like your change didn't take.

```
https://vonix.network/?v=navfix1     # first iteration
https://vonix.network/?v=navfix2     # second
…
```

Doesn't affect production users; just bypasses CDN/browser cache for the
session.

## Build command (Node version gotcha)

`/usr/bin/node` is v18 and **cannot build Astro 5** — fails with:

```
Node.js v18.19.1 is not supported by Astro!
Please upgrade Node.js to a supported version: ">=18.20.8"
```

Always front-load this PATH prefix when building the home site:

```bash
export PATH="/root/.nvm/versions/node/v22.22.2/bin:$PATH"
cd /var/www/VonixNetworkHome-v13-work && npm run build
```

Same Node 22 the `venary.service` systemd unit uses, so no env drift.

After `dist/` rebuild, **nginx serves 403 on every NEW asset until you
`chmod -R a+rX dist/`**. This is not "may need" — it's guaranteed. Root's
umask is 077 so every fresh file lands 600 (owner-only), and nginx runs as
www-data. It bit us hard when the new cinematic hero SVG returned Cloudflare
403s until we caught it via `cf-cache-status: DYNAMIC` telltale.

**Durable fix (already committed in `package.json`)**:
```json
"scripts": {
  "build": "astro build && npm run postbuild",
  "postbuild": "chmod -R a+rX dist"
}
```
Every future `npm run build` ends with the perms sweep automatically. If you
find yourself running `chmod` manually after a build, check that this hook
is still in place — someone may have reverted it.

## Pitfall 8: nginx `/api/*` proxies to Venary — Astro static endpoints under `/api/` are shadowed

`/etc/nginx/sites-enabled/vonix.network` has `location /api/ { proxy_pass
http://127.0.0.1:3199; }` for OIDC + auth flows. Any static file Astro
prerenders into `dist/api/*.json` is invisible to visitors — nginx forwards
the request to Venary, which returns `{"error":"not_found"}`.

Empirical failure signature (2026-07-03): built `src/pages/api/servers-with-media.json.ts`
prerendered, `dist/api/servers-with-media.json` had 12KB of real content,
but `curl https://vonix.network/api/servers-with-media.json` returned
`{"error":"not_found","message":"No such API route: GET /api/..."}`.

**Fix: serve build-time JSON endpoints under `/data/*` instead of `/api/*`.**
Move the Astro page from `src/pages/api/foo.json.ts` to
`src/pages/data/foo.json.ts`, update the client fetch URL, rebuild. No nginx
config change needed. The apex vhost has no `/data/` proxy, so files fall
through to the static root.

Same rule for future site-generated endpoints (leaderboard snapshots,
sitemap subsets, etc.). Keep `/api/` reserved for Venary.

## Pitfall 9: Astro `<picture>` raster-first with SVG fallback — the swap logic

For hero backgrounds that are getting a real raster asset "soon" but need to
ship with a placeholder today, wire the `<picture>` so the SVG placeholder
paints by default and the raster hides it only when it actually loads. Not
the other way around — `display: none` on the SVG until raster loads means
the first paint is blank if the raster is slow/404.

```astro
<div class="hero-bg" aria-hidden="true">
  <picture>
    <source type="image/avif" srcset="/assets/hero.avif" />
    <source type="image/webp" srcset="/assets/hero.webp" />
    <img
      src="/assets/hero.jpg"
      alt=""
      fetchpriority="high"
      decoding="async"
      onload="this.closest('.hero-bg').classList.add('has-raster')"
      onerror="this.remove()"
    />
  </picture>
  <div class="hero-svg-fallback" style="background-image: url(/assets/hero-fallback.svg)"></div>
</div>
```

```css
/* SVG fallback shows by default; raster reports load → hide the SVG */
.hero-bg.has-raster .hero-svg-fallback { display: none; }
```

When the raster later drops in at `/public/assets/hero.jpg`, no code change
needed — Astro copies `public/` verbatim into `dist/`, `<picture>` picks the
best format, and `onload` fires the swap.

## Pitfall 10: Header transparent-while-ticker-visible pattern

For a `LiveTicker`-above-`SiteHeader` layout where the operator wants the
nav bare-text over the hero (no chip chrome) while the ticker is visible,
then a solid purple wash once the ticker scrolls out — DO NOT tie it to a
fixed `scrollY > N` threshold. Tie it to the ticker's actual bottom-edge
position, so the state transition rhymes with the ticker's presence.

Give the ticker a stable hook:
```svelte
<section class="live-ticker" data-live-ticker>
```

In the header's scroll observer:
```ts
const ticker = document.querySelector<HTMLElement>('[data-live-ticker]');
const compute = () => {
  let past = window.scrollY > 40;
  if (ticker) {
    const rect = ticker.getBoundingClientRect();
    past = rect.bottom <= 0;   // ticker fully scrolled out
  }
  document.querySelector('.vn-header')!.classList.toggle('is-scrolled', past);
};
window.addEventListener('scroll', compute, { passive: true });
window.addEventListener('resize', compute, { passive: true });
compute();
```

CSS then keys everything off `.vn-header.is-scrolled`:
- default (floating): `background: transparent`, `border-bottom: transparent`,
  nav pill background transparent, chip labels `font-weight: 800` with a
  text-shadow so they read over the hero.
- `.is-scrolled`: purple wash + hairline border + shadow + backdrop-filter
  blur; nav pill background returns; chip labels drop to `font-weight: 700`
  muted color; no text-shadow.

Uses a single visual truth (ticker position), single class toggle, no
duplicate thresholds to keep in sync.

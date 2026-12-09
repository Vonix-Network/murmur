# `vonix.network` home-site build pipeline — durable conventions

Patterns established across multi-stage redesigns that a future session
should ADOPT, not re-derive. Repo: `/var/www/VonixNetworkHome-v13-work` (Astro
static; see `home-site-frontend-editing.md` for editing conventions and
`home-site-layout-patterns.md` for layout gotchas).

## Rollback-safe redesign protocol

Before starting a multi-stage redesign (hero rebuild, page-wide restructure,
adding new build hooks), lock a rollback anchor. Operator explicitly asked
for this as "make this a reveratbale point incase it doesnt work good":

```bash
cd /var/www/VonixNetworkHome-v13-work
TAG="pre-<what-you-are-doing>-$(date +%Y%m%d-%H%M%S)"
git tag -a "$TAG" -m "Snapshot before <what>. Rollback: git reset --hard $TAG"
```

Then commit each independently-revertable layer separately, each commit
body carrying its own `Rollback: git reset --hard <parent-sha>` pointer.
Operator can undo one layer or all of them:

```bash
git reset --hard HEAD~1                          # undo just the last layer
git reset --hard pre-magazine-showcase-20260703-093316   # nuke to anchor
```

This protocol is REQUIRED whenever the operator says any variant of "make
this reversible", "if it doesn't work good", "keep a rollback point". Don't
skip the tag even for "small" changes if the operator flagged reversibility.

## `postbuild` chmod hook is mandatory

`package.json` MUST include:
```json
"scripts": {
  "build": "astro build && npm run postbuild",
  "postbuild": "chmod -R a+rX dist"
}
```

Root's umask is 077 so every fresh file in `dist/assets/` lands at mode 600;
nginx (www-data) then serves 403 for every NEW asset while old ones keep
working. See `home-site-layout-patterns.md` "Pitfall 7 sequel" for the full
diagnostic. Do not remove this hook.

## Build-time file access uses `process.cwd()`, not `import.meta.url`

When a `.ts` module in `src/lib/` needs to read files during Astro build
(overrides, data fixtures, cache dirs), anchor paths to `process.cwd()`:

```ts
import fs from 'node:fs';
import path from 'node:path';

const REPO_ROOT = process.cwd();
const CACHE_DIR = path.join(REPO_ROOT, '.cache', 'modpack-media');
const OVERRIDES_PATH = path.join(REPO_ROOT, 'src', 'data', 'servers-media.json');
```

Do NOT use `fileURLToPath(import.meta.url)` for the same purpose. Vite/Astro
bundle the module into a chunk at build time, so `import.meta.url` no longer
points at `src/lib/`. The failure mode is silent: `fs.existsSync()` returns
`false` on the overrides file, the merge logic runs anyway, and the endpoint
ships with only auto-fetched data (overrides silently ignored). Direct `tsx`
runs work — only the Astro build path breaks — which is a nasty debugging
trap. `process.cwd()` is stable across `astro build`, `astro dev`, `astro
preview`, and direct `tsx` runs.

## Build-time JSON endpoints: `/data/*`, never `/api/*`

nginx proxies `/api/` to Venary (see `home-site-layout-patterns.md`
Pitfall 8). To ship an Astro prerendered JSON endpoint:

- File path: `src/pages/data/<name>.json.ts`
- Set `export const prerender = true;`
- Client fetches at `/data/<name>.json`
- Response headers set `Cache-Control: public, max-age=3600` for CDN caching

Working shape:
```ts
import type { APIRoute } from 'astro';
export const prerender = true;

export const GET: APIRoute = async () => {
  const payload = await buildPayload();   // fetch live data, resolve merges, etc.
  return new Response(JSON.stringify({
    generated_at: new Date().toISOString(),
    ...payload,
  }, null, 2), {
    status: 200,
    headers: {
      'Content-Type': 'application/json',
      'Cache-Control': 'public, max-age=3600',
    },
  });
};
```

Endpoint prerenders at build, served as a static file, Cloudflare caches it,
Venary is untouched.

## Third-party media auto-pull with hand-editable overrides

Pattern for auto-pulling media (thumbnails, descriptions, categories) from
public APIs at build time while keeping per-item hand overrides that always
win. Established for the `/minecraft` magazine showcase (CurseForge via
`api.cfwidget.com`, no API key needed).

Directory layout:
```
src/lib/modpackMedia.ts       # loader (auto-fetch + merge)
src/data/servers-media.json   # hand-editable overrides (git-committed)
.cache/modpack-media/         # 24h on-disk cache (gitignored)
```

Merge precedence:
1. Overrides in `src/data/*.json` keyed by primary id (server UUID)
2. Same file keyed by secondary id (curseforge slug) as fallback
3. Auto-pulled data
4. Empty (`source: 'none'`)

Overrides file supports a leading `//` or `_readme` key that the loader
ignores, so operators can inline usage docs without cluttering real data.
Every hand-editable field returns `{ source: 'override' | 'auto-source' |
'none' }` so downstream code / templates can distinguish provenance without
guessing.

Cache TTL is 24h with `fetch()` timeout ~6s. If the API returns HTTP 202
(cfwidget's cold-cache queue signal), retry once after ~1.5s so the first
build after a new server is added still lands with media.

Add `.cache/` to `.gitignore`.

## Raster-first hero images with SVG fallback

See `home-site-layout-patterns.md` Pitfall 9 for the `<picture>` + `onload`
class-toggle pattern. Naming convention for the raster slots:

```
/public/assets/hero-world.avif    ← best (loads first)
/public/assets/hero-world.webp    ← broad browser support
/public/assets/hero-world.jpg     ← universal fallback
/public/assets/hero-world@2x.jpg  ← retina
```

Per-page equivalents: `minecraft-hero.*`, `social-hero.*`, `about-hero.*`.
Whenever a raster file is added under one of these paths, the corresponding
page picks it up on the next build with zero code change.

## Shared page-hero shell

Cinematic page heroes across `/minecraft`, `/social`, `/about` all use the
same `.vn-page-hero` shell defined in `src/styles/global.css`. Don't
introduce a per-page hero component unless the page genuinely needs a
different information architecture. If the operator asks for "the same
cinematic feel" on a new page, use the shell:

```astro
<section class="vn-page-hero" aria-label="...">
  <div class="vn-page-hero-bg" aria-hidden="true">
    <picture class="vn-page-hero-picture">
      <source type="image/avif" srcset="/assets/<name>.avif" />
      <source type="image/webp" srcset="/assets/<name>.webp" />
      <img class="vn-page-hero-img" src="/assets/<name>.png" alt=""
           fetchpriority="high" decoding="async"
           onload="this.closest('.vn-page-hero-bg').classList.add('has-raster')"
           onerror="this.remove()" />
    </picture>
    <div class="vn-page-hero-fallback" style="background-image: url(/assets/vonix-cinematic-world.svg);"></div>
    <div class="vn-page-hero-vignette"></div>
  </div>
  <div class="vn-container vn-page-hero-inner">
    <span class="vn-page-hero-eyebrow"><span class="vn-page-hero-dot"></span> ...</span>
    <h1 class="vn-page-hero-title">... <span class="vn-page-hero-highlight">...</span></h1>
    <p class="vn-page-hero-body">...</p>
    <div class="vn-page-hero-cta">
      <a class="vn-theme-btn" href="...">...</a>
      <a class="vn-theme-btn vn-theme-btn-ghost" href="...">...</a>
    </div>
  </div>
</section>
```

## Site-wide click-to-copy handler

`BaseLayout.astro` ships a delegated click handler for any element with
`data-copy="..."`. Use it for server addresses, invite codes, etc:

```astro
<button class="vn-copy-address" type="button" data-copy="mc.vonix.network"
        aria-label="Copy mc.vonix.network to clipboard">
  <span class="vn-copy-address-key">mc.vonix.network</span>
  <span class="vn-copy-address-hint">click to copy</span>
</button>
```

The `.vn-copy-address-hint` element gets swapped to "copied ✓" and the
button gets `.is-copied` for the CSS flash. Do not roll your own copy
handlers per island — reuse this.

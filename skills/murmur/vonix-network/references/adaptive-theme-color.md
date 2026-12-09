# Adaptive Theme Color — Vivaldi + mobile chrome across Vonix surfaces

Rolled out 2026-06-21 on `vonix.network` (Astro static) and `social.vonix.network` (vanilla SPA). Lets browser chrome (Vivaldi Title/Tab/Address/Status bar; Chrome/Edge/Safari mobile address bar tint) follow the page or the user-picked theme.

Source article: <https://vivaldi.com/blog/adaptive-theme-colors-for-web-developers/>. Key rules:
- Vivaldi reads the **first named** `<meta name="theme-color">` element. Order matters.
- Light/dark variants via `media="(prefers-color-scheme: light|dark)"`.
- Honored on Vivaldi desktop + Android + iOS. Chrome/Safari mobile use the same tag for the address bar.

## Pattern A — Astro static (build-time, per-page override)

`vonix.network` ships from `/var/www/VonixNetworkHome-v13-work/`. The pattern lives in `src/layouts/BaseLayout.astro`:

1. Add two optional props (`themeColor`, `themeColorLight`) with Vonix-brand defaults — dark `#14091F` (wiki theme v6 rail), light `#C77DFF` (accent).
2. Replace the single static tag with the media-gated pair, **light first** defensively:
   ```astro
   <meta name="theme-color" media="(prefers-color-scheme: light)" content={themeColorLight} />
   <meta name="theme-color" media="(prefers-color-scheme: dark)"  content={themeColor} />
   ```
3. Per-page overrides land in the page's `<BaseLayout ...>` opener — e.g. `/minecraft/index.astro` gets green `themeColor="#0E2A1A" themeColorLight="#5BE49B"`.

Build + deploy: `cd /var/www/VonixNetworkHome-v13-work && PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build && sudo chmod -R a+rX /var/www/VonixNetworkHome-v13-work/dist`. (Same nvm Node 22 used elsewhere; the perms fix is the standard PWA gotcha noted in the SKILL.)

Verify per page: `grep "theme-color" /var/www/VonixNetworkHome-v13-work/dist/<path>/index.html` should return two media-gated tags with the expected colors.

## Pattern B — Vanilla SPA shell (runtime, theme-picker synced)

`social.vonix.network` ships from `/var/www/VenaryService/public/`. Theme picker at `js/components/theme-picker.js` swaps `<html data-theme>` + the `theme-stylesheet` link element. Extend it to also rewrite the meta tags so chrome follows the picker live.

Three pieces:

1. **Per-theme color map** in `theme-picker.js`. Map each theme's `--bg-1` → `dark`, `--accent` → `light`. The 12 production themes as of 2026-06-21:

   | theme | dark (`--bg-1`) | light (`--accent`) |
   |---|---|---|
   | amethyst   | `#14102a` | `#a78bfa` |
   | bubblegum  | `#2e1124` | `#ff80bf` |
   | cyberpunk  | `#0f111a` | `#00f0ff` |
   | glacier    | `#0b151d` | `#80f3ff` |
   | hologram   | `#0c0d30` | `#e056fd` |
   | magma      | `#180606` | `#ff3c00` |
   | nebula     | `#09082c` | `#9d00ff` |
   | obsidian   | `#0c0e12` | `#67e8f9` |
   | solarflare | `#161005` | `#ffd700` |
   | stealth    | `#101114` | `#9ca3af` |
   | synthwave  | `#170934` | `#ff2a9d` |
   | toxic      | `#051a08` | `#39ff14` |

2. **`ensureThemeColorTags()` upgrade-in-place helper**. On first run, remove any pre-existing un-mediated `<meta name="theme-color">` (otherwise it WINS over the media-gated ones — older Vivaldi/Chrome pick the first named match regardless of media query specificity), then inject the pair. Cache the node refs and rewrite `content` on every `applyTheme(name)` call. Hook it before the `localStorage.setItem` line.

3. **Pre-paint inline script in `index.html`** must mirror the color table or you get a flash of the default amethyst chrome before the picker module hydrates. Include a compact `CHROME` constant + the same `querySelector('meta[name="theme-color"][media*="light"]')` + `[media*="dark"]` updates inside the existing pre-paint IIFE (the one that reads `localStorage.getItem('venary_theme')`).

   Both the inline IIFE table and the `theme-picker.js` table must stay in sync. When adding a 13th theme, update BOTH places. The SKILL's existing convention of "one source of truth" doesn't apply here because the IIFE can't import from the ES module — it has to run before any module load.

Deploy: edit in place, **no service restart** (nginx serves the public/ tree directly, per the SKILL's "frontend-only changes" rule). Verify with `curl -s https://social.vonix.network/ | grep -E 'theme-color|venary_theme'` — should show both media-gated tags and the inline CHROME table.

## Pitfalls

- **The fuzzy `patch` matcher will eat unrelated destructuring lines** when you add new props to a BaseLayout that has a similarly-shaped destructure block elsewhere in the agent's recent context. Symptom: existing props (`canonicalUrl`, `noMist`) silently disappear and unrelated ones (`canonicalPath`, `isHome` default) appear from nowhere, plus a duplicate `const isHome = ...` further down the file. Mitigation: when editing `BaseLayout.astro` props, pass the FULL interface block as `old_string`/`new_string`, not just the destructure. Read the file first if you're not certain of its current shape.
- **Un-mediated `theme-color` wins.** Leave a stray `<meta name="theme-color" content="#xxxxxx">` (no `media` attr) above the gated pair and Vivaldi will pick it as the first named match. Always strip the bare tag when upgrading.
- **Pre-paint script must mirror the runtime map.** Without it, every page load flashes the default theme's chrome for ~50–200ms before `theme-picker.js` runs. Critical on slow connections / first-paint.
- **Other VenaryService shells (`admin.html`, `discord.html`, `messenger` shell, etc.) still ship the legacy single tag.** They share `theme-picker.js` so a theme swap in social will already update them if loaded — but their first-paint will still flash. Same upgrade pattern applies to each shell HTML (Pattern B step 3).
- **Admin / disadmin are intentionally desktop-only** per the main SKILL — they don't need per-theme chrome (no theme picker exposed there). Skip them unless asked.
- **Chrome/Edge/Safari only read theme-color for mobile address bar tint.** Don't over-promise — on desktop non-Vivaldi browsers the effect is invisible.
- **iOS Safari ignores `media` attribute on `theme-color` in some versions** and uses whichever named tag appears first. Light-first ordering is defensive — most users get a defensible color even on quirky UAs.

## Files touched in this rollout (reference points for future edits)

- `/var/www/VonixNetworkHome-v13-work/src/layouts/BaseLayout.astro` — props + media-gated pair.
- `/var/www/VonixNetworkHome-v13-work/src/pages/minecraft/index.astro` — example per-page override.
- `/var/www/VenaryService/public/index.html` — gated pair + pre-paint CHROME table.
- `/var/www/VenaryService/public/js/components/theme-picker.js` — `THEME_CHROME` constant + `ensureThemeColorTags` + `applyThemeColor` + hook in `applyTheme`.

# Turning reference images into a buildable design spec

Use when the owner supplies screenshots/references for the desired look (a game UI, a site, concept art) and wants a rebuild that feels like them.

## When your model cannot see images

Delegate the reading to a vision-capable subagent: `delegate_task` with `images=[absolute paths]` in the task. Ask for a TOKEN-LEVEL spec, not vibes:

- per image: what it is, palette hex values you can read, font names/styling cues, UI anatomy (borders, corner styles, buttons, tabs, title bars, textures, gradients), exact visible text quoted, mood words;
- then one consolidated 'style DNA' section: ~10–12 load-bearing design tokens (colors + border treatments + typography + panel/chrome patterns) a developer can copy without seeing the images.

Keep the answer capped (~500 words) to stay dense. This turns an unreadable image into a buildable brief.

## Mine the companion product for real brand tokens

When the new page must feel like an existing product family (e.g. a Tectonic Agents-themed site), extract the real tokens from the live product's COMPILED assets instead of inventing them:

1. `curl -s <live-app-url> -o page.html`
2. find stylesheet URLs: `grep -oE "<link[^>]+stylesheet[^>]*>" page.html`
3. fetch the CSS; collect font stacks: `grep -oE "font-family:[^;}]+" <css> | sort | uniq -c | sort -rn | head`
4. collect color frequency: `grep -oE "#[0-9a-fA-F]{6}" <css> | sort | uniq -c | sort -rn | head -12`

Product typefaces and the dominant palette are the 'chrome'; borrow the reference images' paneling, gradients, and pills for the frame.

## Live deployed build = ground truth when the owner names the site as the bar

The single biggest time sink on Vonix rebuilds is delivering a polished but *different* aesthetic and getting rejected (“It's just nowhere near as good as what we had”). When the owner references the existing site — current production or a prior design — the live build's tokens are the spec. Do this BEFORE writing any candidate:

1. Resolve the vhost to its real document root: `grep -E "root|proxy_pass" /etc/nginx/sites-enabled/<name>.conf` → `root /var/www/<App>-vN-work/dist` (on this host `sites-enabled/*.conf` are regular files, not symlinks — apply edits to both files).
2. Extract the design system from the COMPILED CSS: `for f in <root>/_astro/*.css; do cat "$f"; done | grep -oE "--[a-z0-9-]+:" | sort -u` (token names), then `grep -oE "--[a-z0-9-]+:\s*[^;}]+"` for values; colors via `grep -oE "#[0-9a-fA-F]{3,8}" | sort | uniq -c | sort -rn`; fonts via `grep -oE "font-family:[^;}]+" | sort -u`. Example discovered live: Orbitron display + Inter body + JetBrains Mono, `#08090d` bg / `#14181f` panel / `#67e8f9` cyan / `#7c3aed` violet / `#f5c14a` live / `rgba(255,255,255,.08)` hairline, 10px radius.
3. Read the previous release archive: `/var/www/<app>-preview/releases/<ts>-<name>/` holds prior accepted builds (Astro/static) — their `index.html` headings and nav links are the IA map, their CSS holds the older design language. Do not guess what the old site contained.
4. Verify your candidate AGAINST the live site visually: screenshot both and compare. The owner's “viewing live source” instruction means the source of truth for looks is deployed artifacts, not sketches, mood boards, or a different product family's theme.

## Build shape

- One self-contained HTML file: CSS custom properties named from the tokens at the top, inline JS only, zero build step — fastest iteration loop for a preview.
- Inline data-URI favicon to avoid 404s.
- A boot/title splash is fine; gate it on `prefers-reduced-motion` (skip straight to content when reduce is set).
- **Honesty:** label demo/sample content visibly (`Sample data · preview`); never invent production facts — offline services stay marked offline, live stats are marked as sample until bound to real data.

## Verification before preview deploy

- Browser interaction checks: title, panel count, tab switching both ways, fixed bottom nav on mobile.
- Mobile `390px`: `document.documentElement.scrollWidth === clientWidth` (no horizontal overflow).
- Reduced-motion path renders without animations.
- Then deploy per `evidence-gated-preview-deployment` → `references/static-single-file-preview.md`.

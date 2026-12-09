# Palette re-lock and brand-theme pivots

Session-tested recipes for the class of task: *user asked for a brand theme, we shipped the palette, then user realized the theme keyword itself was wrong*. And: *how to lock a warm-accent palette so a single tone stays reserved for one semantic role*.

## When to load this reference

- User initially named a theme in the brief (e.g. "shades of purple", "cyberpunk", "botanical") and, after seeing the shipped palette, says *"I wanted it X-themed, idk why I said Y"* — i.e. the ORIGINAL brief was wrong and needs a full palette pivot.
- User is doing brand work where one accent color needs to stay semantically reserved (LIVE/healthy/warning/danger) and everywhere else the same accent leaks and dilutes the reservation.
- You're about to swap a whole palette and want the swap to be low-risk (variable NAMES stay, VALUES swap) so downstream components don't have to churn.

## 1. The retroactive-theme-pivot pattern

Distinct from pitfall #16 (mid-iteration scope-pivots on the same surface). Here the pivot is *the theme keyword itself*, discovered AFTER a full palette shipped end-to-end.

Real transcript this session:
> **User (turn 5):** "Use the 'shades of purple' theme we use in Venary"
> *(agent ships amethyst rebrand across Astro + React SPA + all brand assets + nginx + DB migration, ~35 min of work, vision audit 8.5/10)*
> **User (turn 20):** "I wanted it Pheonix themed, idk why i said shades of purple"

The correct response is **NOT** "OK, I'll swap the palette" and start editing. It's:

1. **Acknowledge the pivot is real**, not a typo. If the user names a NEW theme keyword and admits they misspoke about the original brief, they mean it — treat it the same authority as the original brief, not as a nudge.
2. **Apply the standing "design-first, confirm before code" rule** for the new theme. Offer 2–3 palette directions for the new keyword before touching any file. This session shipped: **Ember Router** (recommended) / **Rising Phoenix** (dramatic) / **Molten Copper** (restrained), each with a locked hex palette and a one-line story it tells.
3. **Rollback path first, then re-ship.** The prior palette-shipped work isn't wasted — the token-name architecture from that build (`--pr-accent`, `--pr-warm`, etc.) is exactly what makes the swap cheap. Emphasize this in the pivot pitch: *"the swap is value-level in tokens.css + in-place hex remap in components. ~15 min per surface."*
4. **Do NOT reflexively `git revert` the prior palette commit.** Value-level swaps are cheaper than a revert-and-rebuild, and the git log stays informative (`feat(web): rebrand to amethyst` → `feat(web): retune amethyst to ember` reads clearly).

**Smell test:** if the user's follow-up starts with *"I wanted it X-themed"*, *"actually let's do X"*, *"lets update to X"*, or *"idk why I said Y"*, the theme keyword is what changed, not the scope. Stop iterating on the current palette, offer directions for the new one, ship the swap.

## 2. Warm-accent palette lock (ember + gold, reserved-signal discipline)

Palette that shipped this session for Pheonix Router. Documented here so future warm-brand work has a working baseline. Direct parallel to the Venary amethyst tokens in the `vonix-network` skill.

### The lock

```css
:root {
  /* EMBER — deep charcoal + ember orange + molten gold
     Warm-on-warm, no cool tones anywhere. */
  --pr-bg:        #0a0605;   /* deep charcoal, warm-cast (not pure black) */
  --pr-surface:   #1a0d08;
  --pr-surface-2: #2b1408;
  --pr-surface-3: #3d1c0d;
  --pr-text:      #f5ede4;   /* warm off-white ash — NOT #ffffff */
  --pr-text-soft: #c9b8a5;   /* ash gray */
  --pr-text-muted:#8f7c66;
  --pr-accent:    #ff6b35;   /* ember orange — PRIMARY brand */
  --pr-accent-2:  #ff8c42;   /* lighter ember — hovers, highlights */
  --pr-accent-3:  #c9370e;   /* deep crimson — depths */
  --pr-accent-4:  #7a1f05;   /* forged base — deepest */
  --pr-warm:      #ffd166;   /* MOLTEN GOLD — LIVE/healthy signals ONLY */
  --pr-border-1:  #3a1d10;
  --pr-border-2:  #5c2e18;

  /* Brand gradient — NO gold endpoint (see reservation trap below). */
  --pr-grad:        linear-gradient(135deg, #7a1f05 0%, #c9370e 30%, #ff6b35 65%, #ff8c42 100%);
  --pr-grad-button: linear-gradient(180deg, #ff8c42 0%, #ff6b35 45%, #c9370e 100%);
}
```

### The reservation trap (this session's most important lesson)

**Do NOT put the reserved signal color (gold `#ffd166`) as an endpoint of the brand gradient.** Every element that fills with the brand gradient (wordmark, primary CTA, section pill, hero title accent) will then bleed gold into the palette — vision-audit-tested phrasing: *"gold has crept past the LIVE-only fence"*.

The trap looks obvious in retrospect but is easy to write:

```css
/* WRONG — gold as gradient endpoint means every brand-gradient element
   emits gold at its brightest edge, defeating the LIVE-only reservation. */
--pr-grad: linear-gradient(135deg, #c9370e 0%, #ff6b35 55%, #ffd166 100%);

/* RIGHT — gradient stops in ember tones only. Gold appears ONLY on
   the LIVE pill / LIVE dot / healthy-signal glow. */
--pr-grad: linear-gradient(135deg, #7a1f05 0%, #c9370e 30%, #ff6b35 65%, #ff8c42 100%);
```

Verify the reservation with a `curl | grep` after every build:

```bash
NEW=$(curl -s https://<site>/ | grep -oE '/_astro/index\.[^"]+\.css' | head -1)
curl -s "https://<site>${NEW}" | grep -oE '#ffd166|rgba\(255, ?209, ?102' | wc -l
# expected: exactly the count of LIVE-signal usages (LIVE pill, LIVE dot, healthy card glow)
# if the count is 40+, the reservation is broken and the gradient is leaking gold everywhere
```

### The forged-CTA depth pattern (fixes "checkout button" flatness)

Warm-solid-fill CTAs read as generic e-commerce checkout buttons unless you give them forged-metal depth. Vision-audit-tested phrasing this session: *"close to Shopify/HubSpot CTA-orange territory because it's a flat saturated slab"*.

Fix is three box-shadow layers stacked, no gradient shift needed:

```css
.pr-btn-primary {
  background: var(--pr-grad-button);
  border: none;
  color: #fff;
  /* Inset gold rim at top + inset deep-crimson at bottom + external ember halo
     = forged metal button, not solid slab. */
  box-shadow:
    inset 0  1px 0 rgba(255,209,102,.35),   /* molten gold rim */
    inset 0 -1px 0 rgba(122,31,5,.55),      /* forged base shadow */
    0 8px 30px -8px rgba(255,107,53,.55);   /* external ember halo */
}
.pr-btn-primary:hover {
  box-shadow:
    inset 0  1px 0 rgba(255,209,102,.55),
    inset 0 -1px 0 rgba(122,31,5,.65),
    0 14px 44px -10px rgba(255,140,66,.7);
}
```

The gold in the inset rim is deliberately excluded from the LIVE-only rule because at 35–55% opacity as a 1px inset border on ember gradient, it reads as *"the button was forged in a gold-tipped mould"*, not as a LIVE signal. Same reason a real hot-forged tool has yellow-hot edges without claiming to be "on".

### Icon contrast on warm-on-warm cards

When feature cards use ember corner-glows and the icons on those cards also use `--pr-accent-2` (`#ff8c42`), icon strokes disappear into the glow. Vision-audit-tested phrasing: *"icon nearly disappears at a squint"*.

Fix: bump icon stroke to a warm peach `#ffb99a` — three notches lighter than the accent, still on the warm palette. Do NOT reach for white — pure white on ember cards reads clinical, not forged.

```astro
const stroke = variant === 'gold' ? 'var(--pr-warm)' : '#ffb99a';
```

## 3. The value-swap-not-name-swap architecture (why palette pivots are cheap)

When you scaffold a brand palette, name variables **semantically** (`--pr-accent`, `--pr-warm`, `--pr-text-muted`) not **descriptively** (`--pr-amethyst`, `--pr-gold`, `--pr-lavender`). When the user pivots the theme, only VALUES change and no component code churns.

This session's React SPA rebrand touched **49 files with only 189 deletions / 295 additions** because the tokens file was value-swapped and downstream `.tsx` components inherited via CSS variables. If the variables had been named `--color-accent-amethyst`, the pivot to ember would have required renaming every `bg-[var(--color-accent-amethyst)]` in the codebase — hundreds of file touches.

Legacy alias vars are cheap insurance:

```css
:root {
  /* New semantic tokens (VALUES change per theme, NAMES never do). */
  --color-accent-primary: #ff6b35;
  --color-accent-glow:    #ff8c42;

  /* Legacy alias vars kept so downstream components that still say
     `bg-[var(--color-accent-cyan)]` from the FIRST brand era keep working
     without a codemod. Point them at the NEW semantic tokens. */
  --color-accent-cyan:    var(--color-accent-primary);
  --color-accent-magenta: var(--color-accent-glow);
}
```

The legacy aliases are removed only when you're sure no component references them.

## 4. Cross-references

- Pitfall #16 in main SKILL.md — mid-iteration scope-pivots (typo / same-surface corrections). This file covers the DIFFERENT class of pivot: full-theme retroactive re-brief.
- Pitfall #7 in main SKILL.md — global-rule removal audit. Applies when swapping tokens.css: audit every `--<name>` for consumers before swapping the value type/format.
- Pitfall #9 in main SKILL.md — cache-busting for iteration. After a palette swap, the CSS chunk hash changes (`index.C9DPL7ec.css` → `index.BYxUHBw4.css`). Force-fetch the new hash before believing a vision audit — otherwise you re-audit stale amethyst.
- `vonix-network` skill — Venary amethyst palette (`--vn-accent: #a78bfa` etc). Direct parallel to the ember palette above; two working brand-palette locks for the same operator's stack.
- `references/visual-appeal-audit-recipe.md` — the audit → iterate loop the palette pivot goes through.

## 5. Verification routine after a palette swap

Both surfaces (marketing + app) plus brand assets:

```bash
# 1. Force clean rebuild of the marketing surface (Astro dist/ has stale chunk hashes).
cd /var/www/<marketing> && rm -rf dist/_astro
PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build
chmod -R a+rX dist/

# 2. Live-fetch the NEW hashed CSS chunk (not the old one).
NEW_CSS=$(curl -s https://<site>/ | grep -oE '/_astro/index\.[^"]+\.css' | head -1)

# 3. Grep the served CSS for OLD-palette hex leaks (should be 0).
curl -s "https://<site>${NEW_CSS}" \
  | grep -cE '<old-hex-1>|<old-hex-2>|<old-rgb-1>|<old-rgb-2>'
# expected: 0

# 4. Grep the served CSS for NEW-palette hex hits (should be nonzero).
curl -s "https://<site>${NEW_CSS}" \
  | grep -oE '<new-hex-1>|<new-hex-2>' | wc -l
# expected: 10+ (proves the new tokens actually landed in served CSS)

# 5. React SPA (or whatever the app surface is): same routine, plus grep dist/assets/*.css.
cd /var/www/<app>/web && npm run build && npm run typecheck
grep -rInE '<old-hex-1>|<old-rgb-1>' dist/assets/*.css | head
# expected: empty

# 6. Brand asset spot-check.
curl -sI https://<site>/og-default.png -o /dev/null -w '%{http_code}\n'
curl -sI https://<site>/favicon.svg -o /dev/null -w '%{http_code}\n'
```

If the served-CSS grep still shows old-palette hits, the leak is inside a component's scoped `<style>` block (Svelte components ship their own scoped CSS chunks). Grep component source:

```bash
grep -rInE '<old-hex-1>|<old-rgb-1>' /var/www/<marketing>/src/components/ | head
```

Common leak sites: hardcoded CSS fallbacks in `var(--x, #<old-hex>)`, decorative `::before` / `::after` gradient sweeps, window-chrome dots on fake terminal cards, dashed border colors.

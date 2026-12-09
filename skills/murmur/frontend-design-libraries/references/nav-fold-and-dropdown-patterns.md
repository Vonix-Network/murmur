# Nav, fold-fit, and dropdown patterns (session-tested)

Session-tested recipes for nav restructuring, laptop-fold visibility, anchor targeting, and the Kinetic-style dropdown menu. All learned the hard way on `vonix.network` (Astro + Svelte islands).

## When to load this reference

- User says the page "doesn't fit on my 14 inch screen" or any flavour of "I have to scroll too much to see X"
- User dieting the nav (removing chips, moving items to footer, killing wordmark)
- Building any "rounded card dropdown that fits our design" menu under a nav chip
- User says a copy-IP / copy-address CTA is shipping a dead string
- Hero CTA `href="#section-id"` lands the user on a marketing intro instead of the content they were sent there for

---

## 1. Drifting/parallax animations on hero backdrops — kill the motion, ship the texture

Verbatim user reaction this session: *"remove this nasty animation from /minecraft hero"* — referring to a `background-position` drift on a tiled SVG grass-block backdrop:

```css
.vn-mc-voxel-layer {
  background-image: url('/assets/grass-block.svg?v=2');
  background-size: 128px 128px;
  background-repeat: repeat;
  animation: vn-mc-voxel-drift 60s linear infinite;  /* ← THIS is the "nasty" */
}
@keyframes vn-mc-voxel-drift {
  0%   { background-position: 0 0; }
  100% { background-position: 128px 128px; }
}
```

The texture itself is fine; the slow constant motion reads as the page glitching. **Default for hero backdrops: motion comes from a SHADER** (PixelBlast / Dither / Aurora) where the motion is intrinsic and reads as "live system," not from a CSS keyframe sliding a tile around.

If you need an animated decorative texture and don't want a WebGL canvas, options ranked by user-comfort:

1. **Mouse-reactive only** — no idle motion at all. Animate on `mousemove` via `--mouse-x/y` custom props and a `radial-gradient(at var(--mouse-x) var(--mouse-y), ...)`. Page feels still until the user moves the cursor.
2. **Scroll-driven only** — bind a `transform` or `background-position` to `scroll-timeline` (or a JS scroll-link). Motion is anchored to user intent, not "constantly running."
3. **Reduced-motion gated AND sub-perceptual** — if it MUST run idle: `@media (prefers-reduced-motion: reduce) { animation: none }` AND keep velocity under ~4px/sec. Above that the cortex registers it as movement and the "nasty" verdict reappears.

Same lesson applies to drifting purple washes on sticky headers — operator already removed those from `SiteHeader.astro` in a previous session, same reasoning ("reading as 'busy' on a sticky bar").

---

## 2. Copy-IP / copy-address CTAs — verify the address resolves, or change the CTA

User-facing transcript that triggered this lesson: *"mc.vonix.network is not one of our IPs it should bring them down to IP spot"*.

The `<MinecraftHero copyAddress="mc.vonix.network" />` prop was being passed through unchecked. The address had been propagating from a prior session as a placeholder; nobody had ever verified it resolves. When the user finally read the live page, they caught it.

**Architectural rule:** when a product has N servers with N real addresses and no single "network IP," the right primary CTA on a hub page is **navigation to the picker**, not **copy of a fictional aggregate**.

**The fix that landed this session:**

```diff
- <!-- COPY IP & PLAY — sends mc.vonix.network to clipboard -->
- <button data-vn-copy={copyAddress}>
-   <span>Copy IP &amp; Play</span>
-   <span>{copyAddress}</span>
- </button>
+ <!-- BROWSE SERVERS — anchored to the live ServersShowcase which has
+      the actual per-server IPs with their own working COPY buttons. -->
+ <a href="#pick" class="vn-mc-copy-btn">
+   <span>Browse Servers</span>
+   <span>Pick yours &amp; copy the IP ↓</span>
+ </a>
```

The button KEEPS its visual prominence (same `.vn-mc-copy-btn` class, same gradient, same pickaxe icon) but the action shifts from "copy a string" to "scroll to the picker." The picker IS the CTA.

**Verification routine before shipping any copy-to-clipboard CTA targeting a network address:**

- DNS-resolve: `getent hosts <addr>` or `dig +short <addr>`
- Port-check (Minecraft default 25565): `nc -vz <addr> 25565`
- Or: ask the user to confirm the address is current
- If no canonical aggregate exists: anchor to the picker, don't fake one

**Smell test:** if YOU typed the hostname into source code in this session and now want to put it on a clipboard-write button, you don't know if it resolves. Stop and verify.

---

## 3. Anchor-the-card, not the section — `id` on the content element

User: *"This doesnt fit on my 14 inch screen comfortably"* (after `href="#all"` landed them on the section's lead block instead of the card with the IP).

Measured this session at 1280×800 viewport:

```
sticky header   : 90 px
section padding : 72 px (vn-pad-md)
.lead block     : 180 px (eyebrow + h2 + body)
.stats strip    : 82 px
.selector-row   : 36 px
═════════════════════════════
total chrome    : 460 px BEFORE .panel-stage
viewport usable : 633 px
visible card    : 173 px (cut in half, COPY button below the fold)
```

Anchoring `id="all"` to the `<Section>` wrapper meant the browser scrolled the section's TOP to scrollY=0 — but the user wanted the CARD, which sits 280px below the section top.

**Fix is one line of markup, no JS:**

```diff
- <Section id="all" pad="md" tone="raised">
+ <Section pad="md" tone="raised">
    <ServersShowcase client:only="svelte" />
  </Section>
```

```diff
- <!-- inside ServersShowcase.svelte -->
- <div class="panel-stage">
+ <div class="panel-stage" id="pick">
```

```diff
- <a href="#all" class="vn-mc-copy-btn">
+ <a href="#pick" class="vn-mc-copy-btn">
```

Browser native `scroll-into-view` for anchor navigation respects the id's position in the DOM — moving the id from the section wrapper to the actual content card cut ~280px of useless scroll per CTA click.

**Generalize:** any time you write `href="#section"`, ask "where does the user actually want to LAND?" If the answer is "on the second/third thing inside the section, not the section header," put the id on that thing. Same applies to "View pricing" (land on the pricing CARD, not the section's "Pricing" h2), "See pricing on annual" (land on the annual TOGGLE if visible), etc.

---

## 4. Showcase chrome diet — fitting carousels/galleries on laptop fold

When a `<Section>` houses a showcase island (carousel, gallery, comparison panel), the island carries its own `.lead` + `.stats` + `.selector-row` BEFORE the primary content. Marketing-tuned sizes work at 1440+ but they push the actual card below the fold on 1280×800 / 1366×768 laptop viewports.

**Compact-chrome ladder applied this session (cut ~85px off the showcase island's pre-card height):**

| Element | Before | After | Savings |
|---|---|---|---|
| `.lead-title` | `clamp(1.65rem, 2.85vw, 2.5rem)` | `clamp(1.4rem, 2.4vw, 2.1rem)` | ~10px |
| `.lead-body` | `1.0625rem / line-height 1.65` | `0.95rem / 1.55` | ~28px |
| `.lead margin-bottom` | `clamp(1.5rem, 3vw, 2rem)` | `clamp(0.75rem, 1.5vw, 1.25rem)` | ~12px |
| `.lead-eyebrow margin-bottom` | `0.85rem` | `0.5rem` | ~6px |
| `.stats padding-bottom + margin-bottom` | `clamp(1.25rem, 3vh, 1.75rem) × 2` | `clamp(0.75rem, 1.5vh, 1rem) × 2` | ~20px |
| `.num` font-size | `clamp(1.6rem, 3vw, 2.5rem)` | `clamp(1.3rem, 2.4vw, 2rem)` | ~8px |

**Critical: DON'T touch the shared `.vn-pad-md { padding-block: clamp(3rem, 7vw, 4.5rem) }` Section padding to fix one island.** That's shared chrome that affects every section on every page; ripples through the entire site. Diet inside the island instead.

**Verification:**

```js
(() => {
  const card = document.querySelector('.panel-stage');  // or whatever the actual content element is
  const headerH = 90;  // sticky header height
  const viewportH = window.innerHeight;
  const rect = card.getBoundingClientRect();
  return {
    cardTop: Math.round(rect.top),
    cardBottom: Math.round(rect.bottom),
    fitsAboveFold: rect.bottom < viewportH,
    bottomBudget: viewportH - rect.bottom  // negative = card cut off
  };
})()
```

Card's bottom must fit by at least 100px to leave room for skimming.

---

## 5. Nav diet → loosen the label-hide breakpoint

When the nav goes from N chips to M chips with M < N, revisit any `@media (max-width: Xpx) { .vn-hud-chip-label { display: none } }` that was tuned for the old crowded layout.

Session example: chip count 5 → 3 (Network + AI demoted to footer). The pre-existing label-hide breakpoint was `1380px` (tuned for 5 chips fighting the auth cluster). After the diet, three labels fit comfortably down to ~900px, but the breakpoint was stale and the user saw icon-only chips at 1366px.

**Always pair a chip-count diet with a breakpoint review IN THE SAME COMMIT.** Otherwise the user reports it as a regression after they thought the diet shipped.

Console computed-style check at the target viewport BEFORE concluding the diet landed:

```js
(() => {
  const chip = document.querySelector('.vn-hud-chip');
  const label = chip?.querySelector('.vn-hud-chip-label');
  return {
    chipPadding: getComputedStyle(chip).padding,
    labelDisplay: getComputedStyle(label).display,
    viewport: window.innerWidth
  };
})()
```

If `labelDisplay === 'none'` at a viewport where labels would obviously fit, the breakpoint is stale.

---

## 6. Kinetic-style nav dropdown — the anchored-card pattern

Operator-tested pattern from this session for a glass-purple "rounded card dropdown that fits our design, opens just under the chip" (matching the Kinetic Hosting reference screenshot the user shared).

### Markup — the wrapper-around-trigger-and-panel pattern

```html
<!-- Wrapper is the positioning context (position: relative).
     Trigger is a REAL link (not a button) so right-click/middle-click/keyboard
     work for users who want to navigate to the hub root.
     Panel is a sibling of the link, positioned absolutely against the wrapper. -->
<div class="vn-hud-dd" data-vn-dropdown>
  <a class="vn-hud-chip vn-hud-chip-dd"
     data-vn-dropdown-trigger
     aria-haspopup="true"
     aria-expanded="false"
     href="/hub-root">
    <span class="vn-hud-chip-icon"><svg>…</svg></span>
    <span class="vn-hud-chip-label">Hub</span>
    <span class="vn-hud-chip-caret"><svg>▼</svg></span>
  </a>
  <div class="vn-hud-dd-panel"
       role="menu"
       data-vn-dropdown-panel
       hidden>
    <span class="vn-hud-dd-arrow" aria-hidden="true"></span>
    <ul class="vn-hud-dd-list">
      <li><a class="vn-hud-dd-item" href="/hub/a" role="menuitem">
        <span class="vn-hud-dd-item-title">Item A</span>
        <span class="vn-hud-dd-item-blurb">One sentence explaining what this is.</span>
      </a></li>
      <!-- … -->
    </ul>
  </div>
</div>
```

**Why a `<div>` wrapper, not bare `<a>`:** the trigger anchor still needs to be a real link (right-click → open in new tab, keyboard activation, etc.), so the positioning context HAS to be a wrapper sibling around both the anchor and the panel. Trying to use the `<a>` itself as `position: relative` + absolutely-position the panel inside the link element breaks tab order and click semantics.

### CSS — anchored card with notch arrow

```css
.vn-hud-dd { position: relative; display: inline-flex; }
.vn-hud-chip-caret {
  display: inline-flex; align-items: center;
  opacity: 0.7;
  transform: rotate(0deg);
  transition: transform 200ms ease, opacity 200ms ease;
}
.vn-hud-dd.is-open > .vn-hud-chip-dd .vn-hud-chip-caret {
  transform: rotate(180deg);
  opacity: 1;
}

.vn-hud-dd-panel {
  position: absolute;
  top: calc(100% + 0.65rem);     /* anchored just below the chip */
  left: 0;                         /* aligns to chip's LEFT edge */
  min-width: 320px; max-width: 380px;
  padding: 0.55rem;
  border-radius: 16px;

  /* Match the host nav-pill's glass chrome — same border, blur, halo
     so the dropdown reads as "the chip you hovered" extruding downward,
     not as a foreign popover bolted on. */
  background:
    linear-gradient(180deg, rgba(28,18,56,0.92) 0%, rgba(20,13,42,0.92) 100%);
  border: 1px solid rgba(196,177,255,0.32);
  backdrop-filter: blur(16px) saturate(140%);
  -webkit-backdrop-filter: blur(16px) saturate(140%);
  box-shadow:
    0 1px 0 rgba(255,255,255,0.10) inset,
    0 18px 48px -10px rgba(0,0,0,0.75),
    0 0 36px -8px rgba(124,58,237,0.55);
  z-index: 60;

  opacity: 0;
  transform: translateY(-6px);
  pointer-events: none;
  transition: opacity 180ms ease, transform 180ms ease;
}
.vn-hud-dd-panel[hidden] { display: none; }
.vn-hud-dd.is-open .vn-hud-dd-panel {
  opacity: 1;
  transform: translateY(0);
  pointer-events: auto;
}

/* Notch arrow pointing up at the chip. */
.vn-hud-dd-arrow {
  position: absolute;
  top: -6px; left: 1.65rem;  /* left offset matches chip's icon column */
  width: 12px; height: 12px;
  background: rgba(28,18,56,0.92);
  border-top: 1px solid rgba(196,177,255,0.32);
  border-left: 1px solid rgba(196,177,255,0.32);
  transform: rotate(45deg);
}

.vn-hud-dd-list { list-style: none; margin: 0; padding: 0;
                  display: flex; flex-direction: column; gap: 2px; }
.vn-hud-dd-item {
  display: flex; flex-direction: column; gap: 2px;
  padding: 0.7rem 0.85rem;
  border-radius: 10px;
  color: var(--vn-text-soft);
  text-decoration: none;
  transition: background-color 160ms ease, color 160ms ease;
}
.vn-hud-dd-item:hover,
.vn-hud-dd-item:focus-visible {
  background: rgba(167,139,250,0.16);
  color: #fff;
  outline: none;
}
.vn-hud-dd-item-title {
  font-family: var(--font-display);
  font-weight: 800; font-size: 0.82rem;
  letter-spacing: 0.06em; text-transform: uppercase;
  color: #fff;
}
.vn-hud-dd-item-blurb {
  font-size: 0.78rem; line-height: 1.4;
  color: var(--vn-text-muted);
}
```

### JS — the FIVE interaction rules that MUST be implemented

```ts
const dropdowns = document.querySelectorAll<HTMLElement>('[data-vn-dropdown]');
dropdowns.forEach((dd) => {
  const trigger = dd.querySelector<HTMLAnchorElement>('[data-vn-dropdown-trigger]');
  const panel = dd.querySelector<HTMLElement>('[data-vn-dropdown-panel]');
  if (!trigger || !panel) return;

  let hoverTimer: number | null = null;
  const setOpen = (open: boolean) => {
    dd.classList.toggle('is-open', open);
    trigger.setAttribute('aria-expanded', String(open));
    if (open) panel.removeAttribute('hidden');
    else panel.setAttribute('hidden', '');
  };
  const open = () => {
    if (hoverTimer) { window.clearTimeout(hoverTimer); hoverTimer = null; }
    setOpen(true);
  };
  // 140ms grace so cursor can move chip → panel without the panel snapping shut.
  const closeSoon = () => {
    if (hoverTimer) window.clearTimeout(hoverTimer);
    hoverTimer = window.setTimeout(() => setOpen(false), 140);
  };

  // Rule 1: hover opens
  dd.addEventListener('mouseenter', open);
  dd.addEventListener('mouseleave', closeSoon);

  // Rule 2: focus-within opens; focusout closes ONLY if focus left the wrapper.
  dd.addEventListener('focusin', open);
  dd.addEventListener('focusout', (e) => {
    const next = e.relatedTarget as Node | null;
    if (!next || !dd.contains(next)) closeSoon();
  });

  // Rule 3: touch (matchMedia '(hover: none)'): first tap opens, second tap
  // navigates. Otherwise the trigger link is unreachable on touch.
  let lastTapAt = 0;
  trigger.addEventListener('click', (e) => {
    if (window.matchMedia('(hover: none)').matches) {
      const isOpen = dd.classList.contains('is-open');
      if (!isOpen) {
        e.preventDefault();
        setOpen(true);
        lastTapAt = Date.now();
      }
      // If already open, click goes through and the browser navigates.
    }
  });

  // Rule 4: Escape closes and returns focus to the trigger.
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && dd.classList.contains('is-open')) {
      setOpen(false);
      trigger.focus();
    }
  });
});

// Rule 5: outside-click closes any open dropdown.
document.addEventListener('click', (e) => {
  const target = e.target as Node;
  dropdowns.forEach((dd) => {
    if (!dd.contains(target) && dd.classList.contains('is-open')) {
      const trig = dd.querySelector<HTMLElement>('[data-vn-dropdown-trigger]');
      const pnl = dd.querySelector<HTMLElement>('[data-vn-dropdown-panel]');
      dd.classList.remove('is-open');
      trig?.setAttribute('aria-expanded', 'false');
      pnl?.setAttribute('hidden', '');
    }
  });
});
```

### Trade-off: `role="menu"` vs `role="navigation"`

If you tag the panel `role="menu"` and the links `role="menuitem"`, ARIA's contract says you MUST implement application-menu keyboard nav (arrow keys, Home/End, type-ahead). For a 3-item hover-revealed *navigation* menu (not an application menu), `role="navigation"` on the wrapper + plain `<a>` links is more accurate.

This session shipped `role="menu"` because the structure IS a true sub-nav with descriptive labels (Kinetic Hosting matches this — their game-list dropdown is also `role="menu"` even though it's nav links). The honest pragmatic stance: pick `menu` if the panel is short (≤7 items) and arrow-key nav is a bonus; pick `navigation` if you don't want to take on the ARIA menu contract.

### Verification routine

```js
// DOM check immediately after wiring:
(() => {
  const dd = document.querySelector('[data-vn-dropdown]');
  const trig = dd?.querySelector('[data-vn-dropdown-trigger]');
  const panel = dd?.querySelector('[data-vn-dropdown-panel]');
  if (!dd) return 'no dropdown found';
  // Trigger hover programmatically and check state after grace timer.
  dd.dispatchEvent(new MouseEvent('mouseenter'));
  return new Promise(r => setTimeout(() => r({
    isOpen: dd.classList.contains('is-open'),
    panelHidden: panel?.hasAttribute('hidden'),
    triggerAriaExpanded: trig?.getAttribute('aria-expanded'),
    panelRect: panel?.getBoundingClientRect(),
    triggerRect: trig?.getBoundingClientRect(),
    items: panel?.querySelectorAll('[role="menuitem"], a').length
  }), 250));
})()
```

Then `browser_vision` with a specific question: *"there should be a dropdown panel currently open under [chip name] with N items. Is it visible, well-styled (rounded glass card matching the header), and properly anchored under the chip?"* Generic "how does this look" prompts will miss anchor misalignment by ~20px.

---

## 7. Reading rooms reading the Kinetic reference image

When the user attaches a reference UI screenshot and says "make ours like this," the bar is **fidelity to the reference**, not "do something similar in our brand." This session: the Kinetic Hosting dropdown reference showed a multi-column game grid with icons. The Vonix nav is 3 items, not 15 — replicating Kinetic's 3-column grid would be wasteful chrome. The fidelity request was about the **interaction model** (rounded card / anchored under chip / nice typography for the item) and the **visual quality** (glass chrome, halo, proper notch arrow), NOT the specific grid layout.

Read reference images with three questions:
1. **What's the interaction model?** (anchored card vs full-bleed nav vs hover megamenu)
2. **What's the visual treatment?** (glass, solid, gradient, halo, drop-shadow)
3. **What's the content density?** (3 nav items vs 15-game grid — match TYPOGRAPHY and SPACING, not literal item count)

If the user attaches a reference with 15 items and you have 3, copy the visual treatment + interaction model. Don't artificially inflate your content to fill a 15-item grid because the reference had one.

---

## Cross-references

- Pitfall #15 in main SKILL.md — copy-IP CTA dead-string check (this file expands on it with the architectural rule)
- Pitfall #14 in main SKILL.md — read user corrections as scope-pivots (the "still off" / "rethink X" / "actually I wanted Y" pattern)
- Pitfall #13 in main SKILL.md — flex-spacer centring (the diet-the-bar-first rule from THAT pitfall is what unblocks the nav diet recipe here)
- `vonix-network` skill — service map + Astro build perms + Node version pinning required to ship any of these changes to prod


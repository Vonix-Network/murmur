# Porting Uiverse (and other copy-paste-only) widgets to a brand-aligned framework island

The big copy-paste galleries — Uiverse, CodePen showcases, CSS Tricks demos, even one-off Codrops articles — ship plain HTML+CSS with a vibe-of-the-moment palette (cyan/pink Matrix rain, neon-green terminal, magenta-on-black cyberpunk). Dropping the markup verbatim into a real product makes the page feel like a Halloween party at a corporate retreat. This file is the recipe for taking the *technique* and rebuilding the *aesthetic* against the host site's brand vocabulary.

Worked example: porting `https://uiverse.io/solowzrd/wet-lionfish-63` (Matrix-rain pattern, cyan→pink→white pulse) to a violet-tinted background layer behind a Vonix social card.

---

## Step 1 — get the source past Cloudflare

Uiverse 403s curl, the Hermes Browserbase wrapper, and many cached Wayback snapshots. **Use real local Playwright with a realistic UA + viewport + JS-challenge wait.** Recipe in the parent SKILL.md pitfall #15. The source lives in `<pre>` blocks at the bottom of the component page (HTML on one tab, CSS on another). Numbers prepended by the syntax highlighter need stripping before paste.

If local Playwright is unavailable, the `playwright` Hermes MCP server exposes the same browser-driven extraction via MCP tools. Register via the `hermes-mcp-integration` skill (full config block: `command: npx -y @playwright/mcp@latest --headless --isolated --no-sandbox`). Tools become visible after `/reset`.

---

## Step 2 — read the technique, not the palette

Before changing colors, identify what the widget actually *does* and *requires*:

| Question | Where to look in the source |
|---|---|
| What's the HTML primitive? | First `<pre>` tab. (Uiverse "wet-lionfish-63" is a CSS grid of ~200 monospace `<span>`s.) |
| What's the animation engine? | `@keyframes` blocks + the selectors that bind to them. |
| What controls density / motion? | `nth-child(Xn + Y)` selectors picking subsets of cells. |
| What are the hardcoded colors / brand tokens? | Any rgba / hex that's not transparent / black / white. |
| Does it need JS for the structure? | If the HTML is "200 spans with random characters," yes — generate them in your framework. |

The Matrix rain widget is: a CSS-grid of monospace characters, 12 coprime-interval `nth-child` selectors animating ~12% of cells on a smooth cyan→pink→white pulse cycle. The technique is **sparse-pulse animation on a static character grid** — that's portable to any color palette.

---

## Step 3 — port to a framework island (don't hand-roll 200 spans)

Generate cells with a deterministic seed so SSR + client renders match (no flicker, no hydration mismatch). LCG-by-index is reliable:

```svelte
<!-- src/islands/MatrixRain.svelte -->
<script>
  export let count = 220;
  const CHARSET = '0123456789ABCDEF<>/\\|+-*=ｱｲｳｴｵｶｷｸｹｺﾅﾆﾇﾈﾉ';
  function charFor(i) {
    const seed = (i * 2654435761) >>> 0;   // Knuth multiplicative hash
    return CHARSET[seed % CHARSET.length];
  }
  const cells = Array.from({ length: count }, (_, i) => charFor(i));
</script>

<div class="jp-matrix" aria-hidden="true">
  {#each cells as ch}
    <span>{ch}</span>
  {/each}
</div>
```

`aria-hidden="true"` is non-negotiable — the matrix is decorative, screen readers should ignore it. `pointer-events: none` on the container belongs in the CSS.

---

## Step 4 — rebrand the palette (don't ship the original colours)

Take every rgba/hex out of the original CSS and replace with the host site's brand palette. For the Matrix port to a violet brand:

| Original | Brand-aligned (violet) | Use |
|---|---|---|
| `rgba(0, 150, 255, 0.4)` (cyan base) | `rgba(167, 139, 250, 0.55)` (--vn-accent) | resting glyph colour |
| `rgba(100, 200, 255, 1)` (cyan highlight) | `rgba(196, 177, 255, 1)` (--vn-accent-2) | mid-pulse |
| `rgba(255, 105, 180, 1)` (pink hot) | `rgba(124, 58, 237, 1)` (--vn-accent-3) | hot-pulse |
| `#ffffff` (white peak) | `#ffffff` (keep — peak whites work across palettes) | peak |

The trick is replacing the **cycle** not just one color: cyan→pink→white reads as Matrix-poster; violet→lavender→deep-violet→white reads as on-brand. Multi-stop keyframes:

```css
@keyframes jp-pulse-violet {
  0%, 100% { color: rgba(167, 139, 250, 0.55); text-shadow: 0 0 5px rgba(167, 139, 250, 0.45); }
  30%      { color: rgba(196, 177, 255, 1.0);  text-shadow: 0 0 10px rgba(196, 177, 255, 1), 0 0 15px rgba(196, 177, 255, 1); }
  55%      { color: rgba(124, 58, 237, 1.0);   text-shadow: 0 0 10px rgba(124, 58, 237, 1), 0 0 18px rgba(124, 58, 237, 1); }
  75%      { color: #fff;                       text-shadow: 0 0 10px #fff, 0 0 15px #fff, 0 0 20px rgba(196, 177, 255, 0.9); }
}
```

Honor `prefers-reduced-motion` — freeze the pulse but leave the static character grid (still on-brand as ambient texture):

```css
@media (prefers-reduced-motion: reduce) {
  .jp-matrix > span { animation: none !important; }
}
```

---

## Step 5 — layer the widget behind real content (z-stack)

The widget lives **behind** the host site's content. Three rules:

1. **Wrap the section, not the card.** Put the matrix in a wrapper div *around* the existing section, not inside the content card — the card's solid `background-color` will paint over the matrix in the center (which is what you want), and the matrix reads as the surround.

   ```astro
   <div class="vn-social-section">
     <div class="vn-social-matrix-bg" aria-hidden="true">
       <MatrixRain client:visible count={720} />
     </div>
     <Section pad="md" tone="default">
       <BorderGlow ...>
         <SplitPanel ...> ... </SplitPanel>
       </BorderGlow>
     </Section>
   </div>
   ```

2. **Position context + z-index:** wrapper is `position: relative; isolation: isolate;`. Matrix layer is `position: absolute; inset: 0; z-index: 0;`. Section content is `position: relative; z-index: 1;`. Don't use `z-index` without `position` — it does nothing.

3. **Soft edge fade** so the widget doesn't start on a hard line. Top/bottom mask `linear-gradient(180deg, transparent 0%, #000 3%, #000 97%, transparent 100%)`. The 3% number is sensitive — earlier iterations used 15% and **erased exactly the bands the user wanted to see**, because at 890px section height, 15% of the mask kills the first 134px which is the entire top gutter where the rain should be visible. Calibrate the mask gradient against the actual measured gutter size, not what feels intuitive.

---

## Step 6 — calibrate visibility (vision audit, not eyeballing)

A widget at "0.32 alpha on a dark card" disappears completely against `#110d25` brand surfaces — what was visible against Uiverse's `#05050a` background is invisible against your darker brand backdrop. **Don't trust the original opacity values.** Test:

1. Build + deploy.
2. `browser_navigate` to the page.
3. `browser_console`: confirm the spans are in the DOM, count them, sample one to check computed color.
4. `browser_vision` with a prompt that **names the widget and asks specifically whether it's visible**. ("Look at the Social section — is the violet Matrix-rain character grid visible behind the card? Yes/no per side (top/bottom/left/right).")
5. If invisible, bump base alpha 0.32 → 0.55 → 0.78 in steps, rebuild between each.

This session: cyan→violet at alpha 0.32 was invisible; alpha 0.55 was visible but dim; alpha 0.78 read as "violet character fabric." The original Uiverse alpha was tuned for a different host background.

---

## Step 7 — mount density vs. cell size

Uiverse's wet-lionfish-63 ships `font-size: 32px` + `grid-auto-rows: 40px` + `minmax(40px, 1fr)`. At those sizes, 220 cells at 1280×800 read as "sparse glyphs against a void." Denser-and-smaller reads as "fabric":

| Setting | Uiverse default | Brand-port tuned |
|---|---|---|
| `font-size` | 32px | 22px |
| `grid-auto-rows` | 40px | 32px |
| `minmax(X, 1fr)` | 40px | 32px |
| `count` prop | ~220 | 420–720 (scale with viewport) |

More cells + smaller cells = the grid reads as ambient texture. Bigger glyphs + fewer cells = the grid reads as a focal layer competing with the card. Pick by intent.

---

## Step 8 — final checklist before commit

- [ ] Source extracted via real Playwright (CF passed)
- [ ] Numbers stripped from `<pre>` paste
- [ ] Original palette identified and replaced with host brand tokens
- [ ] Cells generated deterministically (SSR-safe, no hydration mismatch)
- [ ] `aria-hidden="true"` + `pointer-events: none` on the container
- [ ] `prefers-reduced-motion` freezes pulses, keeps static grid visible
- [ ] Wrapped around the section, not inside the card
- [ ] Position/z-index calibrated (wrapper relative, layer absolute z:0, content relative z:1)
- [ ] Soft edge mask calibrated against measured gutter size (not "feels right" guess)
- [ ] Vision-verified visibility on all four sides at the host's background colour
- [ ] Cell density tuned to read as fabric (not sparse glyphs)
- [ ] Attribution noted in a code comment (`Uiverse @author/slug, brand-retinted`)

---

## When NOT to port a Uiverse widget

If the original widget is doing the same thing your existing brand chrome already does, don't double-layer. This session almost added Matrix rain on top of an already-active Dither WebGL hero background — two always-on noise fields fighting for the same focal area. Run a vision audit on the proposed addition specifically asking *"does this fight or complement the existing motion vocabulary?"* before shipping.

The rule: **one ambient layer per viewport region.** Hero gets one shader. Header gets one chrome. Content card gets one frame. A second layer in any region is a recipe for visual noise.

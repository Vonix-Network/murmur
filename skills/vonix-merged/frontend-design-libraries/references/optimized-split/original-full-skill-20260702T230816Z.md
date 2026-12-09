---
name: frontend-design-libraries
description: Frontend component libraries and design-prompt galleries — pick the right one (ReactBits, Magic UI, Aceternity, Uiverse, LandingHero, UI Prompt, Design Prompts), with install/MCP/license details.
version: 1.0.0
tags: [frontend, ui, design, react, tailwind, components, mcp, landing-page, shadcn]
---

# Frontend Design Libraries

When building a new UI — landing page, dashboard, marketing site, dashboard widget, hero section — pick the right source library/gallery instead of hand-rolling from scratch. This skill is the master index. Each detailed dossier lives in `references/<site>.md` with install commands, MCP setup, full component inventory, verbatim code snippets, and license terms.

**This is a CREATIVE skill — it's a parts bin for thematic synthesis, not a "pick one library and ship it" cheat sheet.** When the user names a theme ("cyberpunk dashboard," "botanical landing," "Vonix-branded ops console," "Apple-store luxury product page"), the job is to SYNTHESIZE an original UI by pulling the right primitive layer from one library, visual baseline from another, motion accents from a third, and visual reference from a fourth. The dossiers below are raw material. The theme is the unifier. See `references/traditional-and-headless-parts-bin.md` for the full synthesis workflow and theme-keyword lookups.

**When to load this skill:** any time you're about to write JSX/HTML for a UI surface, OR any time the user names a visual theme/aesthetic and asks you to build it. Decide source first, install second, customize third.

## Decision matrix — pick fast

| You need… | Reach for | Why |
|---|---|---|
| **AI assistant adds components via MCP, broadest catalog** | **21st.dev** | ✅ Official `@21st-dev/magic` MCP — install in Cursor/Claude/Windsurf/Cline with one CLI. Marketplace of community shadcn-compatible components. |
| Premium animated landing page (React/Next.js) | **Aceternity** | 3D glow effects, framer-motion polish, agency-grade. Free tier covers most cases; $199 lifetime unlocks templates. |
| Animated text effects, marquees, beams, magic backgrounds | **Magic UI** | Best motion library; integrates cleanly with shadcn; **has official MCP server**. |
| Animated PRIMITIVES across Radix / Base UI / Headless UI (interaction motion, not chrome) | **Animate UI** | shadcn-style copy-first distribution; same animated UX ported across multiple headless backends. MIT, complements Magic UI. |
| WebGL/shader backgrounds, dock UI, fluid animations | **ReactBits** | Aurora/shader bgs, GSAP-driven text, 134 components, JS+TS+CSS+Tailwind variants. |
| Crazy hover effects, hero navs, scroll effects | **Skiper UI** | 100+ jaw-dropping interactions across 15 sections (Crazy Hover, Crazy Hero, OG NavBars, Scroll Effects). shadcn-compatible. |
| Free shadcn-compatible component blocks (now Cal.com's design system) | **Origin UI → coss.com/ui** | 54 components + hooks + 492 particles. AGPLv3 (careful for proprietary apps). |
| Motion-heavy unique interactions (typewriter, text scramble, etc.) | **Fancy Components** | Khoa Phan's MIT-licensed motion components. shadcn registry. |
| Wild custom button, loader, or pure-CSS micro-component (no React) | **Uiverse** | 7000+ HTML+CSS community snippets. No build deps. MIT. |
| Full landing-page section blocks (hero, pricing, FAQ) | **LandingHero** | 22 categories, AI-prompt-based (not copy-paste code). Useful for inspiration + structure. |
| AI prompt to generate a styled UI in v0/Claude/Cursor | **UI Prompt** *or* **Design Prompts** | UI Prompt = 32 styles × 17 purposes vibe matrix. Design Prompts = 30 full design-system specs (Tailwind tokens, accessibility). |
| **Enterprise dashboard, complex Data Grid, dense forms, batteries-included** | **MUI · Chakra · Mantine · Ant Design · NextUI/HeroUI · Tremor · DaisyUI · Park UI · KendoReact · Tailwind Plus** — full dossiers in `references/traditional-and-headless-parts-bin.md` | Traditional npm libs ship runtime + complete design systems. Use when prop-driven DX and complex data components beat copy-first control. |
| **Headless primitives only (behavior + a11y, no styles)** | **Radix Primitives · React Aria · Ark UI · Headless UI · Base UI** — dossiers in `references/traditional-and-headless-parts-bin.md` | When building a custom design system, pick ONE headless layer for behavior + a11y and bring your own styles. |
| **Theme synthesis (user names a vibe: cyberpunk, brutalist, Apple-luxury, Vonix-branded)** | **The parts bin** — combine primitive layer + visual baseline + motion accents + visual reference. Workflow + theme-keyword table in `references/traditional-and-headless-parts-bin.md`. | The skill's actual job. Don't hand the user a single library — synthesize an original UI from the parts bin. |
| Visual moodboard / "look at beautiful websites" inspiration | **Inspiration galleries** | Godly, Httpster, Mobbin, Cosmos, Haikei (SVG bg gen), MagicPattern (SVG pattern gen). See `references/inspiration-galleries.md`. |

## The 7 sources at a glance

### 1. Animate UI — `references/animate-ui.md`
- **URL:** https://animate-ui.com · Repo: https://github.com/imskyleen/animate-ui
- **Install:** `npx shadcn@latest add <component>` (shadcn registry pattern)
- **MCP:** No first-party. Use official shadcn MCP.
- **License:** MIT (Vercel OSS recognized)
- **Author:** Skyleen
- **Stack:** React + TS + Tailwind + Motion (`motion/react`)
- **Inventory:** Primitives (animated, ported across Radix UI / Base UI / Headless UI) + Components + Animated Lucide icons + Buttons + Backgrounds. Smaller than Magic UI but uniquely covers SAME animated UX across multiple headless backends.
- **Pairs with:** Magic UI (decorative chrome) and shadcn/ui (baseline). Self-positions as the animation-primitive gap between them.

### 2. ReactBits — `references/reactbits.md`
- **URL:** https://reactbits.dev
- **Install:** `npx shadcn@latest add @react-bits/<Name>-<JS|TS>-<CSS|TW>` (after adding registry to `components.json`)
- **MCP:** Uses official shadcn MCP — `npx shadcn@latest mcp init --client claude|cursor|vscode`
- **License:** MIT + Commons Clause (free for products, no resale)
- **Author:** DavidHDev · 41.6K★
- **Inventory:** 134 components — Text Animations (23), Animations (30), Components (36), Backgrounds (45)

### 2. Magic UI — `references/magicui.md`
- **URL:** https://magicui.design
- **Install:** `pnpm dlx shadcn@latest add @magicui/<name>` (shadcn-compatible)
- **MCP:** ✅ **Official** — `@magicuidesign/mcp` via `@magicuidesign/cli` (supports cursor, windsurf, claude, cline, roo-cline)
- **License:** MIT (Pro templates $199)
- **Inventory:** ~70 components — Special Effects, Animations, Device Mocks, Backgrounds, Text Animations, Buttons
- **Stack:** React + TS + Tailwind v4 + Motion (`motion/react`). Requires shadcn scaffolding.

### 3. Aceternity UI — `references/aceternity.md`
- **URL:** https://ui.aceternity.com/components
- **Install:** `npx shadcn@latest add @aceternity/<slug>`
- **MCP:** No first-party. Community MCP exists: `npm install -g aceternity-ui-mcp-server` (yeshsurya/AceternityUI_MCP_Server).
- **Pricing:** Free / Annual $169 / Lifetime $199 / Team $1590
- **License:** Pro = custom Aceternity license (unlimited products, no marketplace resale). Free-tier license **unverified** — don't assume MIT.
- **Author:** Manu Arora
- **Inventory:** Free (Backgrounds, Cards, Scroll, Text, Buttons, Loaders, Nav, Forms, Overlays, Carousels, Layout, Data Viz, Cursor, 3D, Labs); Pro (23 block cats + 16 templates)
- **Vibe:** Premium 3D glow, gradients, framer layout animations.

### 4. Uiverse — `references/uiverse.md`
- **URL:** https://uiverse.io (Cloudflare-gated from some IPs; Wayback works)
- **Install:** None — copy HTML+CSS (or Tailwind/React variant) from component page
- **MCP:** None found
- **License:** MIT (site-wide)
- **Inventory (verified counts):** Buttons 2,544 · Cards 1,362 · Loaders 1,139 · Switches 413 · Inputs 360 · Checkboxes 311 · Patterns 262 · Forms 243 · Radio 185 · Tooltips 130 · Notifications 23
- **Vibe:** wildly varied community-submitted — neumorphism, neon, glassmorphism, retro, 3D.

### 5. LandingHero — `references/landinghero.md`
- **URL:** https://www.landinghero.ai/library
- **Install:** None — this is **AI-prompt-based**, not copy-paste code. You buy/use prompts that generate sections.
- **MCP:** None found
- **Tech:** Next.js + Tailwind v4 (site itself). Dark palette `#090909`, orange→pink glow accents.
- **Inventory:** 22 component categories + ~38 theme buckets (heavy small-business / Indian-market focus)
- **Use for:** structural inspiration + section taxonomy when planning a landing page.

### 6. UI Prompt — `references/uiprompt.md`
- **URL:** https://uiprompt.art/ui-prompt-gallery
- **Install:** None — copy prompt → paste into Claude/v0/Cursor
- **MCP:** None
- **Inventory:** **32 styles × 17 purposes** = 500+ vibe combos. Styles include Skeuomorphic, Cyberpunk, Ghibli, Biophilic, Brutalist, Memphis, Claymorphism, Bauhaus, Vaporwave, Aurora UI, Solarpunk, Kawaii, Steampunk, etc. Purposes: Gallery, Dashboard, Productivity, Portfolio, E-Commerce, Landing-Page, AI Image Generator, etc.
- **Each prompt mentions:** target model (Claude 3.7 Sonnet, Deepseek V3), tech stack (Tailwind, GSAP, Framer Motion, Three.js, Rough.js, Shadcn).
- **Use when:** stuck on aesthetic direction. Pick style × purpose, paste prompt, iterate.

### 7. Design Prompts — `references/designprompts.md`
- **URL:** https://www.designprompts.dev
- **Install:** None — copy `<role>` + `<design-system>` XML-tagged prompt block
- **MCP:** None
- **Inventory:** 30 numbered styles (Monochrome, Bauhaus, Modern Dark, Newsprint, SaaS, Luxury, Terminal, Swiss Minimalist, Kinetic, Flat Design, Art Deco, Material Design, Neo Brutalism, Bold Typography, Academia, Cyberpunk, Web3, Playful Geometric, Minimal Dark, Claymorphism, Professional, Botanical, Vaporwave, Enterprise, Sketch, Industrial, Neumorphism, Organic, Maximalism, Retro)
- **Each prompt = full design system spec:** color tokens, Tailwind classes, typography scale, accessibility rules, focus states, "Bold Choices" section.
- **Use when:** you want a rigorous design system spec (better for multi-component builds via v0/Cursor than UI Prompt's narrative prompts).

## The shadcn meta-pattern (important)

ReactBits, Magic UI, and Aceternity ALL use the shadcn CLI as their installer. Once you've run `npx shadcn@latest init` in a Next.js/Vite/React project, you can mix-and-match components from all three using their custom registries — they coexist. The shadcn MCP server (`npx shadcn@latest mcp init`) gives Claude/Cursor a single MCP surface for adding components from any registered registry.

**Project bootstrap for max coverage:**
```bash
# 1. Init shadcn in a Next.js/Vite project
npx shadcn@latest init

# 2. Add registries to components.json (manually edit "registries" key):
# {
#   "registries": {
#     "@react-bits": "https://reactbits.dev/r/{name}.json",
#     "@magicui": "https://magicui.design/r/{name}.json",
#     "@aceternity": "https://ui.aceternity.com/registry/{name}.json"
#   }
# }

# 3. Install components from any of them:
npx shadcn@latest add @magicui/marquee
npx shadcn@latest add @react-bits/Aurora-TS-TW
npx shadcn@latest add @aceternity/spotlight

# 4. Wire MCP for AI-assisted component adds:
npx shadcn@latest mcp init --client claude
# (Magic UI also has its own MCP for richer Magic UI metadata: @magicuidesign/cli mcp install)
```

## MCP servers — exact configs

### 21st.dev MCP (`@21st-dev/magic`) — broadest catalog
```bash
npx @21st-dev/cli@latest install claude --api-key <YOUR_KEY>
# Also supports: cursor, windsurf, cline
```
Or manual JSON in `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "@21st-dev/magic": {
      "command": "npx",
      "args": ["-y", "@21st-dev/magic-mcp"],
      "env": { "API_KEY": "<YOUR_KEY>" }
    }
  }
}
```

### Magic UI MCP (official)
```bash
npx @magicuidesign/cli@latest mcp install claude
# or manually in claude_desktop_config.json:
```
```json
{
  "mcpServers": {
    "magicui": {
      "command": "npx",
      "args": ["-y", "@magicuidesign/mcp"]
    }
  }
}
```

### shadcn MCP (covers ReactBits, Aceternity, Magic UI via registries)
```bash
npx shadcn@latest mcp init --client claude
```

### Aceternity community MCP
```bash
npm install -g aceternity-ui-mcp-server
# Config snippet in references/aceternity.md
```

## Workflow patterns

### Theme synthesis — when the user names a vibe (the skill's primary creative job)

When the user says "make me a cyberpunk dashboard," "build a botanical landing page," "I want a Vonix-branded ops console," "give me an Apple-store luxury product page" — do NOT default to "I'll use shadcn." That's a parts-list answer to a vision question. The skill's job is to SYNTHESIZE.

Six-step synthesis (full version + theme-keyword lookups in `references/traditional-and-headless-parts-bin.md`):

1. **Decompose the theme aloud** — color palette, typography character, density, surface treatments, UX archetype (dashboard / landing / form / reader), motion intent, a11y bar.
2. **Pick ONE primitive layer** for behavior + a11y. Don't mix Radix + Headless UI in the same project. Default = Radix; React Aria for a11y-critical; Ark UI for multi-framework; Headless UI for minimal Tailwind-first; Base UI for MUI-team sensibility.
3. **Pick the visual baseline.** Rare/distinct theme → shadcn copy-first + Tailwind, or DaisyUI named theme as palette source. Enterprise/dense → MUI or Ant Design. Dashboard/KPI → Tremor for charts + shadcn for chrome. Linear/Vercel vibe → NextUI/HeroUI or shadcn + Magic UI accents. Fast prototype → Chakra.
4. **Layer motion + decoration LAST**, as accent: Magic UI (text/marquees/beams), Aceternity (3D glow hero), ReactBits (shader bg), Animate UI (interaction primitives), Skiper UI (crazy hover), Fancy Components (one-off motion), Uiverse (CSS micro-accent).
5. **Harvest from premium kits as inspiration only** — Tailwind Plus HTML structure for craft study, DaisyUI named-theme CSS variables for palette lift, MUI X Data Grid only if nothing else does enterprise tables.
6. **Build in stages + verify** per the audit→iterate→commit→re-audit loop above. Vision-pass with brutal-honest prompts. Per-stage commit with rollback sha.

Theme-keyword lookup table (cyberpunk, brutalist, enterprise, Apple-store, botanical, Linear, gov/health, B2B-APAC, mobile-PWA, landing, docs/reader) lives in the parts-bin reference. Pull it when stuck on direction.

### Building a new landing page from scratch
1. **Vibe:** Browse UI Prompt's style matrix (`references/uiprompt.md`) — pick a style + purpose. OR pick a numbered style from Design Prompts (`references/designprompts.md`) if you want a rigorous spec.
2. **Structure:** Use LandingHero's 22-category inventory as a section checklist (`references/landinghero.md`).
3. **Code:** Init shadcn, register Magic UI + Aceternity + ReactBits registries, add hero + features + pricing + CTA components.
4. **Polish:** Pull custom buttons/loaders from Uiverse for unique micro-interactions.

### Adding a single dazzling effect to existing UI
- Animated text → Magic UI `text-animate` or ReactBits `SplitText`
- Background shader → ReactBits `Aurora`
- Hero spotlight → Aceternity `spotlight` or `background-beams`
- Pure CSS button accent → Uiverse

### When the AI assistant should pick components
Hand it the shadcn MCP (or Magic UI MCP) and reference this skill. The MCP lets the assistant query available components by description; this skill lets it pick the right registry.

### Audit → iterate → commit → re-audit loop (for appeal/redesign work)

When the task is "make this page more appealing" rather than "build a new page," the work is a feedback loop, not a build pipeline:

1. **Vision audit first.** Use `browser_vision` with a *brutal-honest* prompt — explicitly ask for criticism, list specific elements to rate, request "what's the single weakest remaining element." Generic "how does this look?" prompts get praise padding. Specific "is X overcooked, does Y read as intentional, where does my eye go first" prompts get actionable critique.
2. **Map every appeal gap to a specific component** from the skill before coding. The audit report should land as a file (e.g. `/tmp/<site>-visual-appeal-audit.md`) with a per-finding table: file path · current state · recommended component (Magic UI X / Aceternity Y / ReactBits Z) · effort · impact.
3. **Stage the work into commits**, one per concern. Examples that worked: "kill the zero-state lie in stat bands," "add warm accent token for LIVE signals only," "aspirational empty-state card replaces sad `<p>`." Each commit's message has a rollback hint. See `delegating-parallel-builds` for the commit-between-stages rule.
4. **Re-audit after each stage** with the same vision tool. The vision pass becomes a contract: it told you what was broken, you verify it sees the fix landed. Iterate the SAME stage if vision says it didn't land yet.
5. **Stop iterating a single stage at the diminishing-returns inflection.** If vision is still flagging the same element after 3 passes of CSS tweaks, the medium is wrong (see pitfall #9). Ship what you have, file the gap, move on.

### Knowing when CSS can't do the job (swap mediums, don't iterate forever)

CSS is incredibly capable but it has hard limits at "looking like a thing that exists in the real world." Conic-gradients can imitate iso-cubes; linear-gradients can imitate dirt bands. Neither will convince a player that they're looking at a Minecraft grass block. When vision audit says "this still reads as <generic adjacent thing>" after iteration 2 (e.g. "reads as sci-fi cubes, not Minecraft" then "reads as wooden planks, not Minecraft"), stop iterating on the CSS and **swap mediums**:

| What you tried | What it usually fails to do | Swap to |
|---|---|---|
| repeating-conic-gradient | look like recognizable IRL textures (grass, brick, wood grain) | pixel-art SVG tile in `public/assets/` |
| layered linear-gradients | depict a specific game/brand identity | externally-authored sprite or hand-drawn SVG |
| filter / mix-blend-mode stacks | feel like a live shader | ReactBits/Magic UI WebGL component |
| static box-shadow + transform tricks | sell motion or depth | framer-motion / Magic UI BorderBeam / Aceternity HoverBorderGradient |

The lesson is general: **after the second failed vision pass on the same element, change the medium**, don't change the CSS values harder. Track the swap as a session-specific finding in the relevant references file if the swap was non-trivial.
When the user authorizes a multi-step visual upgrade on a deployed site, default to **one commit per logical stage**, not one fat commit at the end. The user has explicitly asked for this — *"Always commit between stages for easy rollback checkpoints"*. Each stage's commit message names the audit finding it addresses and the rollback target sha, so any single stage can be reverted without losing the others.

Recipe:
1. Snapshot any pre-existing uncommitted WIP as its own baseline commit FIRST (`chore: snapshot pre-audit WIP for rollback baseline`). Future stages branch from that clean baseline.
2. One commit per stage. Build + visual-verify between commits, don't chain stages blindly.
3. Each commit body includes: the audit finding it addresses, what files changed and why, the rollback instruction (`git reset --hard <prev-sha>`), and the live-verification note.
4. Final reply to the user lists the full chain with shas so they can roll back to any checkpoint.

See also `references/visual-appeal-audit-recipe.md` for the audit → fix → verify loop that feeds this workflow.

### When the AI assistant should pick components
Hand it the shadcn MCP (or Magic UI MCP) and reference this skill. The MCP lets the assistant query available components by description; this skill lets it pick the right registry.

## Pitfalls

1. **Aceternity Free tier license is unverified** — don't assume MIT. Treat free-tier components as "personal/portfolio use OK, commercial unclear" until you check the per-component LICENSE in the registry JSON.
2. **Magic UI uses Tailwind v4 syntax** in many components (e.g. `bg-linear-to-b`). Older Tailwind v3 projects will need migration or manual CSS rewrites.
3. **Uiverse Cloudflare-blocks some headless browsers.** Use Wayback Machine snapshots (`https://web.archive.org/web/2025*/uiverse.io/...`) as fallback during research; users browsing manually are fine.
4. **LandingHero sells prompts, not code.** Don't promise the user copy-paste sections from it — set expectations.
5. **The shadcn registry pattern requires editing `components.json` manually** for third-party registries. Auto-init only sets up shadcn's own registry.
6. **ReactBits Commons Clause** means you can't ship a competing component library built from their components. Fine for products/apps.
7. **Removing a global typography rule re-opts every component into the new default.** Audit *first*, opt back in *explicitly*. When you delete a rule like `h1,h2,h3,h4,h5,h6 { font-family: var(--font-display); text-transform: uppercase; }` from `global.css`, every card-title `<h3>` and every section `<h2>` that *implicitly* relied on it suddenly renders in body font. The visible page looks fine until you scroll to a card grid and see what should be branded labels rendered as paragraph text.

   **The fix — three-step refactor:**
   1. Grep for every place that uses the elements you're changing: `search_files pattern='<h[2-6]|font-family' path='src/'`.
   2. Classify each: (a) prose-style headings that *want* the new default (SplitPanel intros, body content) vs. (b) brand labels that need the old treatment (card titles, eyebrows, stat numerals).
   3. Add explicit opt-ins for category (b) before you ship. Example:
      ```css
      .vn-feat-card h3,
      .vn-howto-card h3,
      .vn-infra-card h3,
      .vn-pillar h3,
      .vn-product-card h3 {
        font-family: var(--font-display);
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }
      ```
   4. Build, visit at least one card-grid page, confirm card titles still read as brand labels not body copy.

   This applies to *any* global rule removal — colors, font-weights, letter-spacing, transforms. The visible-page check is the verification minimum.

8. **Backup files in the working tree get committed by reflexive `git add -A`.** When iterating on a refactor that's been worked on across sessions, the project often has `<file>.bak.<timestamp>` next to the live file. `git add -A` stages them; the next commit ships them. Always run `git status --short` and `git diff --cached --stat` before `git commit` — `??` lines or unfamiliar files mean stop, unstage, retry. (Same lesson lives in `delegating-parallel-builds` pitfall #5; called out here because frontend refactors land via git too.)

9. **Browser caches your iteration — you'll re-audit a stale asset and chase a phantom bug.** When iterating on a static asset (SVG tile, PNG hero, CSS chunk) and re-running `browser_vision` to check the change, the headless browser may serve the previous version from cache. You see the *old* render, conclude your fix didn't land, and iterate harder on a problem that's already solved.

   **Three defenses:**
   - **Append a cache-busting query string to the asset URL inside the CSS/HTML on every iteration**: `url('/assets/grass-block.svg?v=2')` → `?v=3` → ... The build clobbers it from the source on the next change so you don't ship the bust to prod.
   - **Force-fetch the new version in `browser_console` and assert its content** before believing a vision pass: `fetch('/assets/grass-block.svg?cb='+Date.now()).then(r=>r.text()).then(t => t.includes('<new-marker>'))`. If false, the asset isn't reaching the browser at all — fix the build or the path, not the asset.
   - **Reload with a unique query param** before `browser_vision`: `browser_navigate({url: 'https://site.com/page/?cb=<n>'})`. Same trick at the page level when CSS changes don't seem to land.

10. **The shorthand-background trap kills decorative `background-image` corner brackets / textures.** When the FUI vocabulary paints corner brackets via `background-image: linear-gradient(...) × 4` (the standard 12px-stub technique), ANY later cascade rule on the same element that uses the `background` shorthand — even `background: var(--bg-1)` — wipes the `background-image` stack back to `none`. The brackets stop painting and nobody can see why. This happens specifically when a cascade-pattern subagent adds FUI rules in a NEW stylesheet that loads earlier than the existing per-page or per-component CSS:

    ```
    admin-fui.css (NEW)          → .admin-kpi { background-image: linear-gradient(...) × 4 }
    admin-shared.css (existing)  → .admin-kpi { background: var(--bg-1) }   ← shorthand wipes the image
    admin-dashboard.css (existing) → .admin-kpi { background: var(--bg-1) } ← second wipe for good measure
    ```

    **Diagnostic that resolves it in one console call** — find every rule that touches a target element's `background`:
    ```js
    (() => {
      const el = document.querySelector('.your-card-class');
      const hits = [];
      for (const s of document.styleSheets) {
        try {
          for (const r of s.cssRules) {
            if (r.selectorText && el.matches(r.selectorText) &&
                (r.style.background || r.style.backgroundImage)) {
              hits.push({sel: r.selectorText, bg: r.style.background, bgi: r.style.backgroundImage, href: s.href });
            }
          }
        } catch (e) {}
      }
      return hits;
    })()
    ```
    Read it as: every entry with a non-empty `bg` field is a shorthand-clobber risk. If your bracket-painting rule sits ABOVE one of those in cascade order, your brackets are dead.

    **The fix — three lines, never reverts:**
    1. In every clobbering rule, change `background: <value>` to `background-color: <value>`. The longhand only touches the colour layer; the FUI bracket image stack survives.
    2. Add a one-line comment so the next person doesn't "clean it up" back to shorthand: `/* longhand only — preserves admin-fui.css corner-bracket background-image */`
    3. Verify after each patch with the diagnostic — every hit must now show empty `bg` and non-empty `bgi`.

    **Smell test before authoring a new cascade-pattern FUI layer:** if your design uses `background-image` for decorative chrome (corner brackets, hatched stripes, watermarked logos, subtle texture tiles), grep the EXISTING CSS for `background: var(--bg-` BEFORE writing the new layer. Every hit is a future clobber-rule the cascade subagent will need to longhand-ify. List them in the dispatch's context up-front so the subagent doesn't have to discover the trap empirically.

11. **Tall decorative `::after` scan-line layers create a phantom second scrollbar.** A standard FUI/HUD chrome pattern is to drift a tall vertical gradient strip across the page via `transform: translateY(...)` for the scan-line effect:
    ```css
    .admin-shell main::after {
      content: ""; position: absolute; left: 0; right: 0; top: 0;
      height: 220%;   /* ← this is the trap */
      z-index: -1; pointer-events: none;
      background: linear-gradient(180deg, transparent, rgba(192,132,252,0.05), transparent);
      animation: scan-drift 22s linear infinite;
    }
    ```
    The 220%-tall pseudo-element overflows its containing block. If the parent ALSO has `overflow-x: auto` (very common on shell main columns to handle wide tables), the browser interprets the vertical overflow as needing a scrollbar and paints a second vertical scrollbar next to the page-level one. The user sees TWO scrollbars on the right edge.

    **The fix is one declaration on the parent that owns the scan-line pseudos:**
    ```css
    .admin-shell main,
    .console-shell main,
    .dc-page {
      position: relative;
      isolation: isolate;
      overflow: clip;   /* ← clip (not hidden) — doesn't create a scroll container */
    }
    ```

    `overflow: clip` is the right primitive: it suppresses overflow painting without establishing a scroll container the way `auto`/`scroll`/`hidden` do. Supported everywhere modern (Chromium 90+, Firefox 81+, Safari 16+).

    **Generalize:** any decorative pseudo-layer that intentionally extends past its box (scan lines, drifting glows, conic-gradient haloes, oversized SVG noise tiles) must live inside a parent with `overflow: clip`. Verify with:
    ```js
    Array.from(document.querySelectorAll('*'))
      .filter(el => { const cs = getComputedStyle(el); return (cs.overflowY==='auto'||cs.overflowY==='scroll') && el.scrollHeight > el.clientHeight + 1; })
      .map(el => ({tag: el.tagName, cls: (el.className||'').toString().slice(0,80), ch: el.clientHeight, sh: el.scrollHeight}));
    ```
    If anything in that list isn't supposed to scroll independently (sidebars, modal bodies, intentional scroll regions), it's the culprit. For sidebars specifically, hide the scrollbar at rest and only reveal it on hover (`scrollbar-width: none` + `:hover { scrollbar-width: thin }` + matching `::-webkit-scrollbar` rules) so the visual reads as ONE scrollbar at all times.

12. **Cascade-pattern subagent ships CSS that's selector-correct but never expressed on screen.** When delegating a "redesign this admin/dashboard with the FUI vocabulary" task, the strict-additive-CSS approach (`/css/components/foo-fui.css` with only `.fui-card { ... }` selectors) is structurally safe but visually inert: the existing markup uses `.admin-card` / `.dc-card` / legacy classes, so nothing inherits the new look. The first vision audit verdict is invariably *"reads as a competent but generic purple admin panel"* despite 700+ lines of FUI CSS being served at HTTP 200.

    **The dispatch must explicitly ask for CASCADE onto existing classes**, not just `.fui-*` utilities. Spell it out in the goal field: *"cascade FUI treatment onto EXISTING .admin-card / .admin-kpi / .admin-section / .dc-card classes via additive selector rules in the new CSS file — do NOT add `.fui-*` classes to markup, do NOT touch any .js or .html file."* The subagent will then write `.admin-card { background-color: ...; backdrop-filter: ...; }` etc. directly. Always pair this dispatch with the shorthand-background diagnostic above — the cascade WILL hit the trap somewhere.

    **Verification minimum after a cascade dispatch:** computed-style check on at least one upgraded element FROM THE LIVE PAGE, not the CSS file:
    ```js
    (() => { const el = document.querySelector('.admin-kpi__label'); const cs = getComputedStyle(el); return { color: cs.color, font: cs.fontFamily, content_pseudo: getComputedStyle(el, '::before').content }; })()
    ```
    Expected gold eyebrow → `color: rgb(255, 209, 102)`. Vision-model passes alone are NOT enough — vision frequently mis-reads small-size text colour at typical 1280-wide screenshot resolution (reported `lavender` for verified `#FFD166` gold in two separate passes this session). Trust the computed style as the source of truth and use vision only for layout, spacing, and corner-bracket presence.

13. **Astro's static build clobbers `dist/` atomically per route, and a partial failure leaves nginx 404-ing.** If `npx astro build` produces a route-level error mid-build (rare, but happens after schema/path changes), the previous `dist/<route>/index.html` is gone and the new one didn't write. nginx serves a 404 on that path even though sibling routes work and the build log doesn't make the failure obvious.

    **Verification minimum after every Astro build to a live site:**
    1. `npx astro build` exits 0.
    2. `chmod -R a+rX dist` (the perms gotcha tracked in `vonix-network` skill).
    3. Curl at least two routes: `curl -s -o /dev/null -w "%{http_code}\n" https://site/ https://site/<important-route>/`. Both must return 200 before declaring done.
    4. If a route returns 404, re-run the build with `--verbose` and look for warnings near that route's source file. Usually a typo in a frontmatter import or a missing component.

    **Node version pitfall on servers with multiple Node installs.** On hosts like servercheap, `which node` returns `/usr/bin/node` which is v18.19.1 — too old for current Astro (`>=18.20.8` required). The system Node version persists across terminal calls only as long as PATH isn't reset, but a fresh `cd && npm run build` in a new shell context will hit it again. Two reliable fixes:
    - **Prefix every build command with the right Node:** `export PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH && npm run build` (the nvm path is the only thing that consistently sticks).
    - **Add it to the project's `package.json` scripts** as the long-term fix: rewrite the `build` script to `PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH astro build`.
    Symptom to recognize: `npm run build` exits 0 but stdout says `Node.js v18.19.1 is not supported by Astro!` — that's a NON-zero exit being swallowed; nothing built. Always grep the build output for `not supported` even when exit code looks fine.

## Files in this skill

   **The fix is two-pronged:**

   - **Marketing/static counters → eager SSR.** Add an `eager` boolean prop (default `true`). When eager, server-render the target value formatted directly (`70%`, `99.9%`, `20+`); skip the count-up animation. Reserve count-up for genuinely-below-the-fold "watch this number grow" moments. Counters whose value is hydrated from a live API (e.g. `data-vn-stat=players`) must opt OUT of eager (`eager={false}`) so the live-hydrator can still overwrite textContent without fighting a frozen count-up.

   - **Live-data widgets → skeleton shimmer, NOT placeholder zeros/em-dashes.** Introduce a derived `statsReady` that is `true` only once at least one real datum has resolved (`rows.some(r => r.status !== undefined || r.error !== undefined)`). While `!statsReady`, render shimmer-skeleton `<span>`s sized to mimic the eventual numeral. Em-dash is reserved for the explicit **error** state (`row.error`), which is what em-dashes should mean to a user: "we tried, this is broken," not "we haven't tried yet."

   Reference shimmer keyframes (works with the standard violet palette):
   ```css
   .num-skel {
     display: inline-block; width: 2.6em; height: 0.85em; border-radius: 6px;
     background: linear-gradient(90deg,
       rgba(167,139,250,0.06) 0%,
       rgba(167,139,250,0.18) 50%,
       rgba(167,139,250,0.06) 100%);
     background-size: 200% 100%;
     animation: vn-skel-shimmer 1.4s linear infinite;
   }
   @keyframes vn-skel-shimmer {
     0% { background-position: 200% 0; }
     100% { background-position: -200% 0; }
   }
   @media (prefers-reduced-motion: reduce) {
     .num-skel { animation: none; opacity: 0.6; }
   }
   ```

   **Verification minimum:** view-source the built page on at least one route. If the SSR HTML contains a literal `0%` or `0+` where a marketing claim should be, the fix didn't land — the counter component is still rendering its zero-state initial. Compare before/after with `grep -E 'vn-counter[^>]+>([0-9]+%?|—)<' dist/<page>/index.html`.

10. **Empty-state UI verification needs DOM injection.** When the empty-state branch only fires on `rows.length === 0` but production has live data, you can't see your new empty card via normal browser navigation. Two patterns work:

    - **Inject the empty-card markup directly into the live DOM** via `browser_console` JS, then run `browser_vision` on the rendered result. Copy the Svelte-scoped class names (e.g. `svelte-1k7pp39`) from existing rendered elements so scoped styles match. Set `opacity:1` inline on staggered-in elements so the screenshot catches them post-animation. Watch out for Svelte re-renders clobbering your injection — disable polling/intervals or attach a MutationObserver to re-inject if the framework reruns its template.
    - **Stub fetch BEFORE mount.** If the empty-state requires the API path to resolve with `[]`, monkey-patch `window.fetch` before the island hydrates. Harder on pre-rendered Astro islands where mount fires inside the bundled JS — the injection pattern usually wins.

    The point of the verification: empty states are where visual-appeal audits keep getting fooled. The vision pass will assume the populated state is the empty state if you don't actually render the empty branch. Always make the model SEE the artifact under audit; never describe it and ask for blind ratings.

11. **Aspirational empty states beat apologetic ones — same surface, totally different read.** A leaderboard with zero rows that renders `<p class="state empty">No entries yet — be the first.</p>` reads as a digital empty restaurant at 8pm. The same data condition rendered as a framed card with a gold eyebrow ("✦ NETWORK JUST WOKE UP"), an inviting headline ("Be the first name on the board."), five dashed-border ghost slots labeled `#1 your name here` … `#5 your name here` in italic, and an inline CTA pair (gradient primary + ghost secondary) reads as a land grab. Vision-pass-tested phrasing this session: *"strongly aspirational, reads like a land grab."*

    **The pattern, transferable to any empty list/feed/grid:**
    - Gold/warm accent eyebrow with a glyph (`✦`, `◆`, `⏵`) signaling milestone/heartbeat
    - Aspirational headline ("Be the first…", "Claim slot #1…", "Open territory…")
    - One sentence on what the populated state would look like ("The top five by playtime get pinned here every hour")
    - Visible **ghost slots** matching the populated-state row count, with dashed borders + italic placeholder text. Dashed border + form-placeholder italic together reads as "fillable slot," not "broken content."
    - Inline CTA pair: primary action ("Browse servers") + lower-friction alternative ("Create account")
    - Card backdrop: brand surface + two diagonal radial-gradients in the brand-accent + warm-accent colors so it sits inside the design vocabulary rather than feeling bolted on

    Reserve this card for resolved-but-empty states. Loading still shows skeletons; errors still show the error block. The empty card is for "API said zero rows, and that's an opportunity, not a failure."

12. **ReactBits BorderGlow paints a HUGE interior wash that drowns out the content underneath.** When the cursor approaches the card edge, BorderGlow's `.edge-light::before` pseudo paints **seven** stacked inset box-shadows: `inset 0 0 0 1px`, `inset 0 0 1px`, `inset 0 0 3px`, `inset 0 0 6px`, `inset 0 0 15px`, `inset 0 0 25px 2px`, `inset 0 0 50px 2px`. The 50px-deep one bleeds half the card height inward and visibly washes out heading/body text at peak edge-proximity. The `fillOpacity` prop only controls the `::after` soft-light wash — it does NOT touch these inset halos.

    **The fix — scope a hard override per card class so other future BorderGlow placements keep stock behaviour:**
    ```css
    /* Outer glow + tight 1-3px inner ring only; kill deep 6/15/25/50px halos. */
    .my-card-glow > .edge-light::before {
      box-shadow:
        inset 0 0 0 1px var(--glow-color),
        inset 0 0 1px 0 var(--glow-color-60),
        inset 0 0 3px 0 var(--glow-color-50),
        0 0 1px 0 var(--glow-color-60),
        0 0 6px 0 var(--glow-color-40),
        0 0 18px 0 var(--glow-color-30),
        0 0 32px 2px var(--glow-color-20) !important;
    }
    /* fillOpacity={0.12} still tints the centre at peak edge-proximity.
       Hard-disable the ::after soft-light wash on this card only. */
    .my-card-glow::after { opacity: 0 !important; }
    ```

    Verification: force-activate the glow with `el.style.setProperty('--edge-proximity','100'); el.classList.add('sweep-active')` in `browser_console`, then run a vision pass asking specifically whether the heading + body + button are readable WHILE the glow is active. Default vision passes catch the resting state and miss the wash-out.

13. **"Mathematically centered" ≠ "visually centered" — `grid-template-columns: 1fr auto 1fr` does not save you when the right sibling is wider than the left.** Centering a nav pill between unequal-width left/right zones is a deceptively hard layout problem. Three pitfalls in one:

    **(a) Grid `1fr auto 1fr` centers the middle column against the *track*, not against the parent.** When the parent has `padding-inline` (a `.container` with `max-width`), the visible centre includes the padding. The middle track sits inside the padding box, so its centre is offset by `(left-padding − right-padding)/2`. On a balanced container this is 0; on an asymmetric one it's not.

    **(b) `window.innerWidth` includes the scrollbar gutter; `document.documentElement.clientWidth` does not.** When the page has overflow and a classic scrollbar (15px on most desktops, 17px on Windows), the "visible page area" is `clientWidth`, not `innerWidth`. A `left: 50%` on an absolutely-positioned child resolves against the offset parent's content-box — which matches `clientWidth` on a body-width parent but NOT on a `.container` constrained to `max-width: 1320px`. Computed measurement that proves this:
    ```js
    JSON.stringify({
      innerWidth: window.innerWidth,                          // 1280
      clientWidth: document.documentElement.clientWidth,      // 1265
      scrollbarGutter: window.innerWidth - document.documentElement.clientWidth,  // 15
      containerLeft: containerEl.getBoundingClientRect().left,    // 0
      containerRight: containerEl.getBoundingClientRect().right,  // 1265
    });
    ```

    **(c) Even when math is perfect, the brain reads pills relative to their siblings, not the page.** A pill centered against the page sitting between a 255px left brand and a 410px right cluster will *look* shifted left because the right cluster pulls perceived centre. Mathematical center = 632px; perceptual center based on neighbours = ~660px. Vision audits will flag this as "off-centre" even when DOM math reports 0px offset.

    **The fix ladder (try in order; stop at the cheapest one that lands):**
    1. **DIET THE BAR before choosing a centring primitive.** If the user says any flavour of *"there's too much stuff"*, *"we have too much"*, *"rethink the nav components"*, or *"stuff is hiding under the pill"* — the problem is overcrowding, not centring. Stop iterating on layout math. Audit every element in the bar and cut the duplicates before re-laying out: breadcrumbs duplicate the active nav chip; status pills duplicate a live ticker bar above the header; cmd-K kbd-hint chrome is screen-reader-hostile and rarely used; primary-nav utility links (Support, Help, Docs) can demote into the user/auth dropdown. **A diet from 7 elements to 5 in each cluster makes every downstream centring choice trivial.** Commit the diet as its own checkpoint before touching layout.
    2. **Flex-spacer pattern — DEFAULT centring primitive after dieting.** This is the only layout that produces TRUE cluster-edge symmetry (gap-left == gap-right) regardless of how wide the right cluster grows when the user is logged out:
        ```html
        <div class="bar-inner">
          <div class="zone-left">…brand…</div>
          <div class="spacer" aria-hidden="true"></div>
          <nav class="zone-center">…chips…</nav>
          <div class="spacer" aria-hidden="true"></div>
          <div class="zone-right">…auth…</div>
        </div>
        ```
        ```css
        .bar-inner { display: flex; align-items: center; gap: 0; }
        .spacer    { flex: 1 1 0; min-width: 0; }
        .zone-left, .zone-center, .zone-right { flex: 0 0 auto; }
        ```
        Why it wins: the two `flex:1 1 0` spacers consume identical leftover space. The centre pill sits at the OPTICAL midpoint between the brand's right edge and the auth cluster's left edge, mathematically. DOM-verified this session: gap-left=272px, gap-right=271px on a 1265px-clientWidth viewport (1px rounding only). Logged-in (~80px right cluster) and logged-out (~353px right cluster) both produce the same symmetric gaps.
    3. **Grid `1fr auto 1fr` — second choice, only when the right cluster is roughly the same width as the left.** Equal-weight outer columns push the centre column to the grid's geometric centre — but the grid resolves against the CONTAINER, not the cluster edges. When the right cluster is much wider than the left (common when logged out: `SIGN IN + CREATE ACCOUNT + ⌘K + status pill` >> `brand`), the pill IS mathematically centred against the grid but reads as "pushed left" because gap-left >> gap-right. Real session example: with brand=112px and right cluster=353px, grid centring put gap-left=392px and gap-right=151px — a 241px asymmetry the user immediately flagged. **Use grid only when you've already dieted the bar to near-symmetric cluster widths.**
    4. **Contract the heavier sibling cluster at breakpoints** as a *complement* to (1) or (2), not a replacement. Hide cmd-K kbd hint at ≤1440px, hide secondary status pill at ≤1280px, hide breadcrumb at ≤1100px. Driving signal: if the user says *"it looks ok when logged in"* the problem is auth-state cluster asymmetry. Logged-in users see one avatar so the right cluster naturally shrinks; reproducing that compactness logged-out fixes the perception. Combine with the flex-spacer pattern for belt-and-suspenders symmetry.
    5. **Absolute-position fallback (only when 1+2+3+4 can't apply):** hoist the pill OUT of `.vn-container` into its full-width parent (`.vn-header-upper` etc), give that parent `position: relative`, and absolute-position the pill via `left: 50%; transform: translate(-50%, -50%)`. Verify with `(pillCenter === clientWidth/2)`, not `=== innerWidth/2`. Costs you: DOM shuffle, `pointer-events: none` on the absolute parent + re-enable on children, scrollbar-gutter offset bugs in some headless setups. This was the original session attempt and got abandoned because it solves bar-geometric centring, not cluster-edge centring.
    6. **Optical-centre nudge** (last resort, taste-dependent): `transform: translate(calc(-50% + Npx), -50%)` where N = (gapLeft - gapRight) / 2. Ask the user before applying — it's stylistic and breaks again the moment cluster widths change (new button, new icon, locale-expanded label). Always offer A/B/C (accept / hardcode nudge / auth-conditional class) and let the user pick.
    - **Don't fight the scrollbar in a headless browser.** Browserbase/Playwright headless renders a fixed 15px gutter that real desktop users with overlay scrollbars don't see. Always cite `document.documentElement.clientWidth` in DOM measurements, not `window.innerWidth`, when proving centeredness.
    - **Vision-model "off-centre" reports invert your intuition.** When the right cluster is heavier and gap-right < gap-left, the user sees "pushed RIGHT" (closer to right cluster). When you nudge left to fix it, vision may report "pushed LEFT" because the brain re-anchors to whichever side is closer now. Trust the DOM measurement (`gapLeft`, `gapRight`) over the vision verdict; use vision only to confirm the user's lived perception matches yours after the fix lands.
    - **Vision will hallucinate the viewport width and re-derive a wrong asymmetry verdict.** Specifically observed this session: the headless browser viewport was 1265px (clientWidth) but the vision model estimated "roughly 1000px" from the screenshot, then declared the pill "~95px left of centre" based on that wrong viewport. When DOM math says gapLeft ≈ gapRight to within 1px AND vision insists on asymmetry, the model is reading negative-space *ratio* against bar width rather than measuring gap-against-gap. Don't iterate further on layout — the layout is correct. Ship the screenshot to the user (`MEDIA:<path>`) and let them validate on their real desktop with real scrollbars; their lived perception is the only authoritative judge of "looks centred."
    - **Diagnostic snippet that resolves the whole question in one console call:**
    ```js
    (() => {
      const m = sel => { const r = document.querySelector(sel).getBoundingClientRect(); return {l:Math.round(r.left), r:Math.round(r.right), w:Math.round(r.width)}; };
      const L = m('.zone-left'), N = m('.nav-center'), R = m('.zone-right');
      return { left:L, nav:N, right:R, gapLeft: N.l - L.r, gapRight: R.l - N.r, clusterMid: (L.r + R.l)/2, navMid: (N.l + N.r)/2 };
    })()
    ```
    Read it as: if `gapLeft !== gapRight` you have visual asymmetry; if `navMid !== clusterMid` the centre isn't optical. Both must match for the bar to feel balanced.

14. **WebGL hero shaders kill battery on every page even when invisible.** Each `<Canvas>` from `@react-three/fiber` (Dither, Aurora, etc.) runs its render loop continuously, regardless of viewport visibility, unless explicitly suspended. A naïve "always-on dither hero shader" plus an "always-on header dither chrome" on every route doubles the GPU load on mobile clients. Three mitigations to apply BEFORE shipping a second always-on shader:
    - Drop `pixelRatio` to ~0.6 on the canvas (`dpr={0.6}` for `react-three-fiber`)
    - Suspend rendering when offscreen via `IntersectionObserver` + `renderer.setAnimationLoop(null)` 
    - Always check whether the second shader can be CSS-only. A tiled SVG dither pattern + a slow `background-position` drift + a `mix-blend-mode: screen` overlay covers ~80% of the "static dither chrome" use case at 0% GPU. Only swap to WebGL when the user specifically needs the live mouse-reactive noise field.

    When you propose adding a second shader on top of an existing one, name the GPU cost in the proposal so the user can opt in knowingly.

15. **Copy-paste component source from galleries ships with latent bugs — read it before you trust it.** ReactBits, Uiverse, CodePen, and most "paste this JSX into your project" galleries publish source that has rarely been exercised across every prop-update path. The component renders correctly on first mount with default props but crashes (or silently misbehaves) the moment a parent re-renders with changed props. Real session example porting ReactBits `PixelBlast.jsx`: the prop-update branch read `const uStrength = t.liquidEffect; if (uStrength) uStrength.value = liquidStrength;` — assigning `.value` to the `Effect` instance itself instead of its `uStrength` uniform. The correct form was `const uStrength = t.liquidEffect.uniforms.get('uStrength');`. First mount was fine; any subsequent prop update would have silently dropped the `liquidStrength` change AND polluted the Effect object with a stray `.value` field.

    **Mitigation pattern when porting a copy-paste component:**
    1. **Read the full source once before pasting.** Pay specific attention to: (a) every `prevConfig` / re-init branch (the path that handles prop updates without full teardown), (b) every cleanup function (return from `useEffect`), (c) any uniform/ref/handle lookup that mirrors a setup-time pattern. Galleries typically test the setup path; the update path is where bugs hide.
    2. **Fix obvious bugs at paste time, not later.** If the update branch and the init branch read uniforms differently for no good reason, the update branch is almost certainly wrong. The init branch is what the demo page exercises; the update branch is theoretical.
    3. **Comment the upstream source URL at the top.** When the gallery updates the canonical version six months from now, the next maintainer needs to know what they're diffing against.
    4. **Don't ship `// eslint-disable-next-line react-hooks/exhaustive-deps` blindly.** Galleries lean on it because they don't want to think about deps; if you can fix the dep array properly, do. If you can't (legitimate one-time setup), leave the disable with a one-line comment explaining why.

    Applies equally to Uiverse single-file widgets, CodePen experiments, blog-post components, and any source that ships as "here's the whole thing, paste it."

16. **Cloudflare-blocked component galleries (Uiverse) need a real Playwright browser to extract source.** Uiverse.io aggressively challenges curl, agent browser stacks, and most cached Wayback snapshots — the skill flagged this in pitfall #3 but understated the workaround. The reliable extraction recipe:

    ```bash
    npx -y playwright install chromium  # ~115MB download, one-time
    ```
    ```js
    // /tmp/extract.mjs
    import { chromium } from 'playwright';
    const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
    const ctx = await browser.newContext({
      userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
      viewport: { width: 1280, height: 900 },
    });
    const page = await ctx.newPage();
    await page.goto('https://uiverse.io/<author>/<slug>', { waitUntil: 'networkidle', timeout: 60000 });
    await page.waitForTimeout(3000);  // let any CF JS challenge settle
    // Source is in <pre> blocks; preview iframe is usually a sandboxed about:blank
    const pres = await page.evaluate(() => [...document.querySelectorAll('pre')].map(p => p.innerText));
    console.log(pres.join('\n\n=====\n\n'));
    await browser.close();
    ```
    Real-browser fingerprinting (User-Agent + viewport + JS challenge wait) passes the CF gate where curl + Browserbase wrapper get a 403. Source ships in `<pre>` blocks with line numbers prepended (strip them before pasting into your project).

    For projects without local Playwright, the Hermes Playwright MCP server (`@playwright/mcp@latest`) exposes the same browser via MCP tools — install via the `hermes-mcp-integration` skill. **See `references/uiverse-extraction-pattern.md` for the full Uiverse → Svelte island port recipe (rebranding the cyan/pink palette to brand colours, mounting as an SSR-safe deterministic-seed grid, layering behind cards without breaking content z-index).**

## Files in this skill

    **The pattern to recognize:** parent element has `background: <opaque>`, decorative child is positioned absolute inside it (or inside a child wrapper), no z-index conflict, but vision says the texture is missing. The fix is NOT to push opacity higher on the decorative layer — it's to flip where the dark base lives.

    **The two-step fix:**
    1. **Make the parent's background transparent** (`background: transparent`). The parent now contributes only its border, box-shadow, and backdrop-filter.
    2. **Move the dark legibility base INTO the decorative layer.** The decorative chrome's outermost wrapper gets `background: rgba(8, 5, 18, 0.88)` (or whatever opacity the parent had). Layered noise/wash/scanline children paint ON TOP of that dark base via `mix-blend-mode: screen` so the neon highlights pop while the base keeps text readable.

    Wrong (parent eats the chrome):
    ```css
    .my-header { background: rgba(10, 7, 22, 0.82); }
    .my-header-bg { position: absolute; inset: 0; opacity: 0.42; }
    /* dither dots, wash, scanlines... all invisible */
    ```

    Right (chrome IS the base + the decoration):
    ```css
    .my-header { background: transparent; }            /* relinquish the bg */
    .my-header-bg { position: absolute; inset: 0;
                    background: rgba(8, 5, 18, 0.88); } /* dark base lives here */
    .my-header-bg-noise { mix-blend-mode: screen; opacity: 0.85; } /* texture on top */
    .my-header-bg-wash  { mix-blend-mode: screen; opacity: 0.9; }  /* neon glow on top */
    ```

    Verification: after the swap, vision should describe the texture in the FIRST sentence ("there's a visible purple dither texture across the header background"), not the third or fourth. If you have to ask "do you see anything?" — the fix didn't land.

    This generalizes to any "add a decorative background layer to existing UI" task: card spotlight behind a card with opaque bg, ambient grid inside a section with `background-color`, hero shader behind a hero card with a frosted scrim. Always check who owns the dark base before adding texture, and consolidate ownership in the new layer when you do.

13. **Mouse-reactive WebGL hero shaders die behind overlay cards.** Hero patterns layered as `<shader-canvas> + <content-card>` almost always block the canvas's `pointermove` because the card and its children carry `pointer-events: auto`. Symptom: the shader (ReactBits Lightfall/Dither, Aceternity Spotlight, Magic UI Particles, etc.) ripples/reacts only along the card's outer margins; over the headline + buttons it goes flat. The user notices immediately ("the interactiveness stops on the card").

    The naive container-level rule `.vn-content-box, .vn-content-box * { pointer-events: auto; }` is the usual culprit — it was added so buttons stay clickable, but `*` blankets the whole card and eats `pointermove` before it reaches the canvas. Fix is selective re-enable on interactive descendants only:

    ```css
    .vn-content-box { pointer-events: none; }
    .vn-content-box a,
    .vn-content-box button,
    .vn-content-box input,
    .vn-content-box select,
    .vn-content-box textarea,
    .vn-content-box [tabindex],
    .vn-content-box [role="button"] {
      pointer-events: auto;
    }
    ```

    Verification: hover the cursor across the headline area (dead center of card) — the shader should ripple under the cursor. If it doesn't, grep for `* { pointer-events:` inside the hero stylesheet.

    Applies to any layered-shader hero: ReactBits, Aceternity Spotlight/BackgroundBeams, Magic UI Particles, raw three.js canvas.

15. **Copy-IP / copy-address CTAs ship dead strings when the prop value is inherited unchecked.** Hero components like `<MinecraftHero copyAddress="mc.vonix.network" />` pass an address string straight into a clipboard-write button. The agent treats whatever's already in the prop as authoritative just because it's typed into the source — never verifies it resolves. If the address was a placeholder, an old vanity domain, a network-wide IP that was planned but never provisioned, or just made up by a previous session, the CTA cheerfully copies a dead string and players paste it into Minecraft and hit "Can't connect to server."

    Real session example: `mc.vonix.network` had been propagating through the `/minecraft/` hero for an entire prior session before the user said *"mc.vonix.network is not one of our IPs."* The fix wasn't cosmetic — it was rethinking the CTA: instead of "Copy IP & Play [mc.vonix.network]" we changed it to "Browse Servers — Pick yours & copy the IP ↓" anchored to `#all` (the live ServersShowcase section that has the REAL per-server IPs with their own working copy buttons).

    **The rule:** before shipping any copy-to-clipboard CTA that points at a network address, VERIFY the address. Either:
    - DNS-resolve it (`getent hosts <addr>` or `dig +short <addr>`) and confirm it points somewhere live
    - Confirm with the user that the address is real and current
    - If no single canonical network IP exists, don't fake one — anchor the CTA to a real server list instead

    **The architectural lesson:** when a product has N servers with N addresses and no single "network IP," the right primary CTA on a hub page is *navigation to the picker*, not *copy of a fictional aggregate*. "Browse Servers" anchored to the live list beats "Copy IP" for a string that doesn't resolve. Apply this any time you're tempted to invent a single address for a multi-endpoint service (Minecraft network, multi-region API, multi-tenant SaaS): the picker IS the CTA.

    Smell test before shipping: if the agent typed a hostname into source code in *this* session and now wants to put it on a button, the agent doesn't know if it resolves. Stop and ask.

16. **Read user corrections as scope-pivots before treating them as typos.** When the user fires off a short, hard-to-parse follow-up mid-iteration — *"Sorry of the header"*, *"actually, the other thing"*, *"no the X"*, *"wait — Y"* — pause and ask "did the scope just change?" before assuming a typo.

    Real-session example: user asked for a Dither background on "the main website." Agent shipped a CSS dither chrome in the sticky nav. User replied *"Sorry of the header"*. Agent read that as "yes, that's what I meant — keep iterating on the header" and spent another stage hardening header chrome. The user actually meant "sorry for the ambiguity, I wanted Dither in the hero (replacing Lightfall), not the header." Result: a full stage of wasted work + a rollback decision the user had to drive.

    Default behaviour when ambiguous: ONE sentence to confirm the surface before iterating further. *"Just to confirm — do you want Dither in the hero (replacing the streaks) or in the nav, or both?"* That single clarification costs 5 seconds and prevents committing 30+ minutes to the wrong surface.

    Specific tells that the user is pivoting scope, not typo-correcting:
    - Starts with "sorry" + a noun (almost always means "I should have said X, not Y")
    - "Actually X" / "I meant X" / "the X" with no verb
    - Asks a question that implies your last action wasn't what they wanted (*"Dither didn't replace the lightfall effect?"* — the answer they want is for Dither to replace Lightfall, even if their previous message read otherwise)

    When you catch yourself two iterations deep on a surface the user hasn't acknowledged, stop and confirm. Do not "finish" the misread surface to "be thorough" — the user is watching CSS changes ship and waiting for you to land on the right one.

17. **Retroactive theme-brief pivot — the user misspoke about the theme keyword itself, not the scope.** Distinct from #16. Here the palette has already shipped end-to-end (marketing + app + brand assets + DB migration + Discord announcements), and THEN the user says *"I wanted it X-themed, idk why i said Y"* — meaning the ORIGINAL brief they gave several turns ago was wrong. Real session example: `"Use the 'shades of purple' theme"` → agent ships full amethyst rebrand → user later says *"I wanted it Pheonix themed, idk why i said shades of purple."*

    Wrong response: reflexively `git revert` the palette commit and rebuild from scratch, OR immediately start swapping hexes without a redesign proposal.

    Right response: apply the standing design-first rule to the NEW theme keyword. Offer 2–3 palette directions for the new theme (this session: **Ember Router** recommended / **Rising Phoenix** dramatic / **Molten Copper** restrained), confirm with the user, then value-swap the tokens.css (variable NAMES stay semantic, VALUES swap). This costs ~15 min per surface instead of a full rebuild because prior work chose semantic token names.

    Reservation trap to check DURING the swap: if the new palette has a warm accent reserved for one signal (e.g. gold = LIVE-only), do NOT put that color as an endpoint of the brand gradient. Every element that fills with the brand gradient (wordmark, CTA, section pill) will bleed the reserved color into the palette and defeat the reservation. Verify with `curl <served-css> | grep -c '<reserved-hex>'` — expected count = exactly the LIVE-signal usage count, not 40+.

    Full ember palette + forged-CTA depth pattern + icon-contrast rescue + verification routine live in `references/palette-relock-and-brand-pivots.md`. Load it any time you're doing brand-palette work or hear a retroactive theme pivot.

## Files in this skill

- `references/21st-dev.md` — 21st.dev marketplace (116 lines, official MCP `@21st-dev/magic`)
- `references/animate-ui.md` — Animate UI dossier (MIT, shadcn-CLI, primitives ported across Radix/Base UI/Headless UI)
- `references/traditional-and-headless-parts-bin.md` — MUI, Chakra v3, Mantine, Ant Design, NextUI/HeroUI, Tremor, DaisyUI, Park UI, KendoReact, Tailwind Plus + headless primitives (Radix, React Aria, Ark UI, Headless UI, Base UI) + the **6-step theme synthesis workflow** + theme-keyword lookup table (cyberpunk, brutalist, Apple-luxury, Vonix-branded, etc.).
- `references/reactbits.md` — full ReactBits dossier (412 lines, 134 components, 3 code snippets)
- `references/magicui.md` — full Magic UI dossier (401 lines, MCP config, 3 code snippets)
- `references/aceternity.md` — full Aceternity dossier (480 lines, free+pro inventory, 3 code snippets)
- `references/skiper-ui.md` — Skiper UI dossier (106 lines, 15 sections, ~100 wild interactions)
- `references/origin-ui.md` — Origin UI → coss.com/ui dossier (91 lines, AGPLv3, 54 components)
- `references/fancy-components.md` — Fancy Components dossier (162 lines, MIT, 40 motion components)
- `references/uiverse.md` — full Uiverse dossier (294 lines, category counts, 3 HTML+CSS snippets)
- `references/landinghero.md` — full LandingHero dossier (77 lines, structural inventory)
- `references/uiprompt.md` — full UI Prompt dossier (68 lines, style×purpose matrix, verbatim prompt)
- `references/designprompts.md` — full Design Prompts dossier (139 lines, 30 styles, verbatim spec)
- `references/inspiration-galleries.md` — Godly/Httpster/Mobbin/Cosmos/Haikei/MagicPattern (72 lines, moodboarding workflow)
- `references/uiverse-extraction-pattern.md` — port copy-paste-only widgets (Uiverse, CodePen, CSS Tricks) to a brand-aligned framework island: getting past Cloudflare with Playwright, rebranding the palette, deterministic-seed SSR-safe mounts, z-stack layering behind cards, and the soft-mask calibration trap.
- `references/visual-appeal-audit-recipe.md` — end-to-end recipe for "would you do anything to make this site feel more appealing?" requests: vision-pass framing, per-stage commit pattern, DOM-injection verification for empty states, anti-recommendation discipline.
- `references/nav-fold-and-dropdown-patterns.md` — session-tested recipes for: killing "nasty" parallax/drift animations on hero backdrops; verifying copy-IP CTAs and falling back to picker-anchored CTAs when no aggregate address exists; anchoring `href="#id"` to the CONTENT card (not the section wrapper) so 14"-laptop users land where they meant to; dieting showcase island chrome (lead + stats + selector-row) to fit the laptop fold without touching shared Section padding; loosening label-hide breakpoints in the same commit as a nav-chip diet; the Kinetic-style **anchored-card dropdown** pattern (markup + CSS + 5 interaction rules: hover, focus-within, touch-tap-then-tap, Escape, outside-click) with the role="menu" vs role="navigation" trade-off; reading reference images for interaction model + visual treatment + content density rather than literal item count.
- `references/palette-relock-and-brand-pivots.md` — the retroactive theme-brief pivot pattern (user says *"I wanted it X-themed, idk why I said Y"* AFTER a full palette has shipped); the ember warm-palette lock (Pheonix Router) as a working baseline parallel to Venary's amethyst; the **reservation trap** (never put the LIVE-signal color as a brand-gradient endpoint or it bleeds everywhere); forged-CTA depth via stacked inset shadows (kills "checkout button" flatness on warm-solid CTAs); icon-contrast rescue on warm-on-warm cards (warm peach `#ffb99a`, not white); the value-swap-not-name-swap architecture that made this session's 49-file palette pivot cost ~15 min instead of a codemod; served-CSS grep verification after every palette swap.

## Related skills

- `claude-design` — design one-off HTML artifacts (uses these libraries as raw material)
- `sketch` — throwaway HTML mockups to compare variants
- `popular-web-designs` — 54 real design systems (Stripe, Linear, Vercel) as references
- `webgl-shader-frontend` — when ReactBits/Aceternity shader backgrounds need debugging
- `design-md` — Google's DESIGN.md token spec format

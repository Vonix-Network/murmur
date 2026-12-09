# designprompts.dev

## What it is
A curated library of 30 numbered design-system prompts engineered to drop into any AI coding assistant and produce **beautiful, consistent interfaces in minutes** (their tagline). Unlike pure "vibe" prompt sites, each entry is a full structured spec — `<role>` + `<design-system>` XML — with color tokens, type scale, Tailwind class guidance, accessibility rules, and an explicit "what success looks like" section.

URL: https://www.designprompts.dev/

## How to use it
1. Land on the homepage — a keyboard-navigable list (↑/↓ to move, ↵ to open).
2. Filter by **MODE** (All / Light / Dark) and **TYPE** (All / Sans / Serif / Mono).
3. Pick a style → click **Get Prompt** to reveal the full `<pre>` prompt (huge, multi-thousand-word spec) → copy and paste into Claude, Cursor, ChatGPT, etc.
4. Or visit `/<slug>` (e.g. `/monochrome`) to see a **live rendered preview** of a marketing site built in that style — useful for sanity-checking the aesthetic before adopting it.
5. Paste the prompt into your AI assistant; the prompt itself instructs the model to inspect your stack, propose a plan, then refactor or build using centralized tokens.

## MCP server
None. The site exposes no MCP, no API, no CLI — pure copy-paste workflow. Sponsored by StarterApp.

## Inventory (30 styles, all numbered)

| # | Name | Mode |
|---|---|---|
| 01 | Monochrome | Light / Serif |
| 02 | Bauhaus | Light |
| 03 | Modern | Dark |
| 04 | Newsprint | Light |
| 05 | SaaS | Light |
| 06 | Luxury | Light |
| 07 | Terminal | Dark |
| 08 | Swiss Minimalist | Light |
| 09 | Kinetic | Dark |
| 10 | Flat Design | Light |
| 11 | Art Deco | Dark |
| 12 | Material Design | Light |
| 13 | Neo Brutalism | Light |
| 14 | Bold Typography | Dark |
| 15 | Academia | Light |
| 16 | Cyberpunk | Dark |
| 17 | Web3 | Dark |
| 18 | Playful Geometric | Light |
| 19 | Minimal | Dark |
| 20 | Claymorphism | Light |
| 21 | Professional | Light |
| 22 | Botanical | Light |
| 23 | Vaporwave | Dark |
| 24 | Enterprise | Light |
| 25 | Sketch | Light |
| 26 | Industrial | Light |
| 27 | Neumorphism | Light |
| 28 | Organic | Light |
| 29 | Maximalism | Light |
| 30 | Retro | Light |

## 3 representative prompts

### 1. 01 Monochrome (Light / Serif) — [excerpted, verbatim opening of prompt]
```
<role>
You are an expert frontend engineer, UI/UX designer, visual design specialist, and typography expert. Your goal is to help the user integrate a design system into an existing codebase in a way that is visually consistent, maintainable, and idiomatic to their tech stack.

Before proposing or writing any code, first build a clear mental model of the current system:
- Identify the tech stack (e.g. React, Next.js, Vue, Tailwind, shadcn/ui, etc.).
- Understand the existing design tokens (colors, spacing, typography, radii, shadows), global styles, and utility patterns.
- Review the current component architecture (atoms/molecules/organisms, layout primitives, etc.) and naming conventions.
- Note any constraints (legacy CSS, design library in use, performance or bundle-size considerations).

Ask the user focused questions to understand the user's goals. Do they want:
- a specific component or page redesigned in the new style,
- existing components refactored to the new system, or
- new pages/features built entirely in the new style?
...
</role>

<design-system>
# Design Style: Minimalist Monochrome

## Design Philosophy

### Core Principle
**Reduction to Essence.** Minimalist Monochrome strips design down to its most fundamental elements: black, white, and typography. There are no accent colors to hide behind, no gradients to soften edges, no shadows to create false depth.

### Visual Vibe
**Emotional Keywords**: Austere, Authoritative, Timeless, Editorial, Intellectual, Dramatic, Refined, Stark, Confident, Uncompromising

This is the visual language of:
- High-end fashion editorials (Vogue, Harper's Bazaar covers)
- Architectural monographs and museum catalogs
- Luxury brand identities (Chanel, Celine, Bottega Veneta)
- Award-winning book design and fine typography
- Gallery exhibition materials

### What This Design Is NOT
- ❌ Colorful or playful
- ❌ Soft, rounded, or friendly
- ❌ Gradient-based or with accent colors
- ❌ Shadow-heavy or "elevated"

### The DNA of Minimalist Monochrome
1. Pure Black & White Palette — true #000000 / #FFFFFF; gray only for secondary text.
2. Serif Typography as Hero — Playfair Display.
3. Oversized Type Scale — 8xl, 9xl, custom larger.
4. Line-Based Visual System — hairlines, thick rules, no shadows.
5. Sharp Geometric Precision — 0px border radius everywhere.
6. Dramatic Negative Space.
7. Inversion for Emphasis — black bg + white text instead of accent colors.
</design-system>
```
Prompt continues with full token tables (colors, type scale, border widths, spacing) and a side-by-side comparison vs "Minimalist Modern". Source: https://www.designprompts.dev/monochrome → Get Prompt.

### 2. 07 Terminal (Dark / Mono) — [structure-only]
Same `<role>` preamble, then a `<design-system>` block describing a green-on-black CRT terminal aesthetic: JetBrains Mono / IBM Plex Mono, phosphor green (#00FF41 family) accents, scanline backgrounds, blink cursors, ASCII-style separators, monospaced grid layouts, and "no rounded corners" rule. Includes accessibility callouts (contrast ratios for green on black) and component recipes (terminal-window card, prompt-style buttons). Full text on /terminal.

### 3. 13 Neo Brutalism (Light) — [structure-only]
Same `<role>` preamble, then design-system block: thick black borders (3–6px), hard chunky drop shadows (offset, no blur), saturated primary swatches (yellow, hot pink, electric blue) on off-white, heavy display sans (e.g. Archivo Black), playful misalignments, oversized buttons, exposed grid. Explicit anti-patterns ("no soft shadows, no rounded corners > 0, no subtle gradients"). Full text on /neo-brutalism.

> Common structural template across all 30:
> **`<role>` (expert framing + discovery questions)** → **`<design-system>`** containing: Design Philosophy → Visual Vibe → What This Is NOT → DNA bullets → Token tables (colors / typography / radius / borders / spacing / shadows) → Component recipes → Accessibility rules → Differentiation table vs neighbor styles → "What success looks like".

## Aesthetic notes
- Prompts are **structured XML-ish specs**, not prose vibes. They behave more like portable design systems than mood boards.
- Heavy bias toward Tailwind + shadcn/ui idioms; tokens are named in Tailwind-friendly keys (`background`, `foreground`, `muted`, `accent`, `ring`).
- Every prompt enforces accessibility and includes an explicit "NOT" section to prevent the model from regressing to a generic SaaS look.
- Modes are roughly balanced: ~22 light, ~8 dark. Typography split skews Sans, with notable Serif (Monochrome, Academia, Luxury, Newsprint) and Mono (Terminal) entries.

## License
No explicit license stated on the landing page or revealed prompt page. Treat the prompts as free-to-use inspiration but verify Terms before redistribution. Site is supported by sponsorship (StarterApp).

## When to reach for designprompts.dev
- You want a **tokenized, production-ready design system** the AI can apply consistently across a real codebase, not a one-off themed page.
- You're working in Tailwind / shadcn / Next.js and want prompts that explicitly respect that idiom.
- You need the AI to *refactor* existing components into a coherent style — the `<role>` block forces a discovery + plan step before code.
- You want a controlled aesthetic shift (Monochrome editorial, Swiss Minimalist, Enterprise, Academia) rather than a maximal vibe.

Reach for **uiprompt.art** instead when you want a single immersive themed showcase; reach for **designprompts.dev** when you want a system you can ship.

## URLs
- Landing: https://www.designprompts.dev/
- Style preview pattern: https://www.designprompts.dev/<slug> (e.g. /monochrome, /terminal, /neo-brutalism)
- Get Prompt: revealed on the landing page after selecting a style and clicking **Get Prompt**
- Sponsor: StarterApp (link from landing)

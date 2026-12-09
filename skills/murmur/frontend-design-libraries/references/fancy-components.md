# Fancy Components

## What it is
Fancy Components ("fancy components*") is **Daniel Petho's (`nonzeroexitcode`)** open-source collection of "fun and weird, ready-to-use components and microinteractions" aimed at "injecting some playfulness back into the web." Heavy on motion, physics, typography tricks, SVG filters, and award-site-inspired one-off interactions. Distributed shadcn-style as copy-paste-able registry items.

## Tech stack
- React + TypeScript
- Tailwind CSS
- **Motion** (formerly Framer Motion) — primary animation engine
- shadcn/ui registry (custom `@fancy` namespace via `components.json` registries config)
- Per-component extra deps where needed (physics components, SVG filter math, etc.)

## Install / setup (exact CLI command from docs)
Verbatim from https://www.fancycomponents.dev/docs/installation:

Base dependencies:
```bash
pnpm add tailwindcss@latest motion
```

Initialize shadcn (if not already):
```bash
pnpm dlx shadcn@latest init
```

Register the `@fancy` namespace in `components.json` (verbatim from docs):
```json
{
  // ...
  "registries": {
    "@fancy": "https://fancycomponents.dev/r/{name}.json"
  }
}
```

Add a component:
```bash
pnpm dlx shadcn add @fancy/component-name
```

## MCP server (if any — install + config snippet)
**❌ NO MCP SERVER.** No MCP advertised on homepage, docs, or installation page. Distribution is via shadcn registry (`https://fancycomponents.dev/r/{name}.json`) and a public **`llms.txt`** at https://www.fancycomponents.dev/docs/llms.txt for AI assistants. Treat MCP as **not provided** as of this research.

## Component inventory (grouped list)
Verbatim from docs sidebar (https://www.fancycomponents.dev/docs/introduction) with counts shown by the site itself:

**Text (20):** Letter Swap Hover, Letter 3D Swap, Random Letter Swap Hover, Vertical Cut Reveal, Text Rotate, Variable Font Hover By Letter, Variable Font Hover By Random Letter, Scroll And Swap, Text Cursor Proximity, Variable Font & Cursor, Variable Font Cursor Proximity, Breathing Text, Underline Animation, Underline To Background, Basic Number Ticker, Typewriter, Scramble Hover, Text Highlighter, Scramble In, Text Along Path.

**Carousel (1):** Box Carousel.

**Background (2):** Animated Gradient With SVG, Pixel Trail.

**Physics (3):** Elastic Line, Gravity, Cursor Attractor & Gravity.

**Image (2):** Image Trail, Parallax Floating.

**Filter (2):** Gooey SVG Filter, Pixelate SVG Filter.

**Blocks (10):** Drag Elements, Circling Elements, Media Between Text, CSS Box, Screensaver, Sticky Footer, Float, Stacking Cards, Simple Marquee, Marquee Along SVG Path.

**Total: 40 components** across 7 categories (verified counts).

## 3 representative code snippets (verbatim from docs/registry)

**1. Base install (from /docs/installation):**
```bash
pnpm add tailwindcss@latest motion
```

**2. Register the `@fancy` namespace in `components.json` (verbatim):**
```json
{
  // ...
  "registries": {
    "@fancy": "https://fancycomponents.dev/r/{name}.json"
  }
}
```
Then add a component:
```bash
pnpm dlx shadcn add @fancy/component-name
```

**3. Typewriter component (verbatim head of `fancy/text/typewriter.tsx` from `https://fancycomponents.dev/r/typewriter.json`):**
```tsx
"use client"

import { ElementType, useEffect, useState } from "react"
import { motion, Variants } from "motion/react"

import { cn } from "@/lib/utils"

interface TypewriterProps {
  /**
   * Text or array of texts to type out
   */
  text: string | string[]

  /**
   * HTML Tag to render the component as
   * @default div
   */
  as?: ElementType

  /**
   * Speed of typing in milliseconds
   * @default 50
   */
  speed?: number

  /**
   * Initial delay before typing starts
   * @default 0
   */
  initialDelay?: number

  /**
   * Time to wait between typing and deleting
   * @default 2000
   */
  waitTime?: number

  /**
   * Speed of deleting characters
   * @default 30
   */
  deleteSpeed?: number

  /**
   * Whether to loop through texts array
   * @default true
   */
  loop?: boolean
  // ... (truncated for brevity)
}
```

## Aesthetic notes
Playful, weird, motion-heavy, type-driven. Strong focus on **variable fonts**, **cursor-proximity** effects, **physics** (matter.js-style gravity, attractors, elastic lines), **SVG filters** (gooey, pixelate), and **micro-interactions inspired by awwwards.com-tier sites**. Less concerned with consistency or accessibility than with surprise and delight. Where MagicUI is "polished marketing motion," Fancy Components is "experimental microinteractions you'd find on an art-director's portfolio."

## License & attribution
- Repository: https://github.com/danielpetho/fancy
- License: **MIT** (verified from raw `LICENSE`: "MIT License — Copyright (c) 2024 Daniel Petho")
- Free for personal and commercial use; contributions welcome
- Built on top of shadcn's registry conventions (README explicitly credits shadcn)
- Part of the Vercel OSS Program

## When to reach for it (vs ReactBits/MagicUI/Aceternity)
- **Reach for Fancy Components** when you want one **showstopper microinteraction** — a physics-based hero, a variable-font hover, a gooey SVG filter, a Marquee Along SVG Path — that nobody else on a shadcn stack has. The "weird and fun" niche.
- **Prefer MagicUI** for a coherent set of marketing motion components with broader coverage.
- **Prefer Aceternity** for hero/landing-page blocks with consistent visual identity.
- **Prefer ReactBits** for curated showcase pieces (GSAP/Three.js leaning).
- Fancy Components is the *uncommon, playful* layer you bolt on top of any of the above for character.

## URLs
- Homepage: https://www.fancycomponents.dev
- Docs intro: https://www.fancycomponents.dev/docs/introduction
- Installation: https://www.fancycomponents.dev/docs/installation
- llms.txt: https://www.fancycomponents.dev/docs/llms.txt
- Example registry JSON: https://fancycomponents.dev/r/typewriter.json
- GitHub: https://github.com/danielpetho/fancy (MIT)
- Author: Daniel Petho — https://x.com/nonzeroexitcode

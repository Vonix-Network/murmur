# Magic UI

## What it is
Magic UI is a free, open-source UI library of 150+ animated React components and effects ("UI library for Design Engineers") built to be the visual/animation companion to shadcn/ui. It's authored and maintained by the **magicuidesign** organization on GitHub (https://github.com/magicuidesign/magicui) — public-facing maintainers commonly associated with the project are Dillion Verma and Jared Palmer (per GitHub org members / public posts; treat individual attribution as **unverified** beyond the GitHub org). It solves the "shadcn looks great but is static" problem: drop-in animated marquees, beams, particles, gradients, mocks, text effects, etc., that share shadcn's copy-paste-into-your-repo philosophy rather than being a runtime npm dependency. Components are distributed through the shadcn registry format (`registry-item.json`) and land directly in your `components/ui/` directory as editable TSX.

## Tech stack
- **React** — Server/Client components compatible (most animated components use `"use client"`). No pinned major; works with React 18 and 19 (the Pro templates advertise Next.js 15 + React 19). **Exact React peer range: unverified** (registry items don't pin React).
- **Next.js** — Not required, but it's the first-class target. Install docs use `shadcn@latest init` against a Next.js project, and Magic UI Pro templates are Next.js 15.
- **TypeScript** — Yes. Every registry component ships as `.tsx`.
- **Tailwind CSS** — Required. Registry items inject Tailwind theme entries (e.g. `animate-marquee`) and `@keyframes` via the shadcn `cssVars` / `css` blocks. Works with Tailwind v4 syntax (`gap-(--gap)` seen in marquee source).
- **Motion (Framer Motion successor)** — Yes. Components like `animated-beam` and `text-animate` declare `"dependencies": ["motion"]` and import from `motion/react`.
- **GSAP** — Not used. **No GSAP dependency found** in inspected registry items; homepage tech badges list React, TypeScript, Tailwind, Motion, shadcn only.
- **shadcn/ui dependency** — Hard dependency on the **shadcn CLI and registry conventions**: install flow is `shadcn init` then `shadcn add @magicui/<name>`. Components import `cn` from `@/lib/utils` (the standard shadcn util). You do not need any shadcn React components installed, but you need the shadcn project scaffolding (`components.json`, `lib/utils`, Tailwind config).
- Other notable runtime libs (per-component, pulled by the registry item itself): `cobe` (Globe), `canvas-confetti` (Confetti), `react-tweet` (Tweet Card), `@number-flow/react` (Number Ticker) — **list non-exhaustive; verify per component via its `/r/<name>.json`.**

## Install / setup
Magic UI uses the **shadcn CLI** verbatim — no custom installer for components.

1. Initialize shadcn in your project (Next.js recommended):
   ```bash
   pnpm dlx shadcn@latest init
   ```
2. Add any Magic UI component by its registry alias `@magicui/<name>`:
   ```bash
   pnpm dlx shadcn@latest add @magicui/marquee
   pnpm dlx shadcn@latest add @magicui/animated-beam
   pnpm dlx shadcn@latest add @magicui/globe
   ```
   npm / yarn / bun equivalents shown in docs:
   ```bash
   npx shadcn@latest add @magicui/shimmer-button
   yarn dlx shadcn@latest add @magicui/text-animate
   bunx --bun shadcn@latest add @magicui/border-beam
   ```
3. Import from `@/components/ui/<name>`:
   ```ts
   import { Globe } from "@/components/ui/globe"
   ```

Each component's underlying registry URL is `https://magicui.design/r/<name>.json` (e.g. `https://magicui.design/r/marquee.json`) — the `@magicui/<name>` shortcut resolves through the shadcn registry to that file. Both forms work (`shadcn add https://magicui.design/r/marquee.json` also works as a fully-qualified install).

## MCP server
**Yes — Magic UI ships an official MCP server.** Verified at https://magicui.design/docs/mcp and on npm.

- **npm package (server):** `@magicuidesign/mcp` (run via `npx -y @magicuidesign/mcp@latest`)
- **npm package (installer CLI):** `@magicuidesign/cli` (binary: `magicui-cli`, latest verified version 1.0.3, license listed as ISC on npm; the magicui monorepo itself is MIT — treat the per-package license discrepancy as a packaging detail, **not re-checked across all releases**).
- **Supported clients (auto-install):** cursor, windsurf, claude, cline, roo-cline.

### Auto-install (recommended)
```bash
# Cursor
pnpm dlx @magicuidesign/cli@latest install cursor
# Claude Desktop
pnpm dlx @magicuidesign/cli@latest install claude
# Windsurf / Cline / Roo-Cline
pnpm dlx @magicuidesign/cli@latest install windsurf
pnpm dlx @magicuidesign/cli@latest install cline
pnpm dlx @magicuidesign/cli@latest install roo-cline
```
Restart the IDE/app after install.

### Manual `claude_desktop_config.json` snippet (verified from official README)
```json
{
  "mcpServers": {
    "@magicuidesign/mcp": {
      "command": "npx",
      "args": ["-y", "@magicuidesign/mcp@latest"]
    }
  }
}
```

### Usage prompts (from docs)
- "Add a blur fade text animation"
- "Add a grid background"
- "Add a vertical marquee of logos"

## Component inventory
Exact list as enumerated in the docs sidebar at https://magicui.design/docs (captured this session; "New" tags noted):

**Components**
- Marquee
- Terminal
- Hero Video Dialog
- Bento Grid
- Animated List
- Dock
- Globe
- Tweet Card
- Orbiting Circles
- Avatar Circles
- Icon Cloud
- Lens
- Pointer
- Smooth Cursor
- Progressive Blur
- Dotted Map *(New)*

**Special Effects**
- Animated Beam
- Border Beam
- Shine Border
- Magic Card
- Glare Hover *(New)*
- Meteors
- Confetti
- Particles
- Animated Theme Toggler *(New)*

**Animations**
- Blur Fade

**Text Animations**
- Text Animate
- Typing Animation *(New)*
- Line Shadow Text
- Aurora Text
- Video Text
- Number Ticker
- Animated Shiny Text
- Animated Gradient Text
- Text Reveal
- Dia Text Reveal *(New)*
- Hyper Text
- Word Rotate
- Scroll Based Velocity
- Sparkles Text
- Morphing Text
- Spinning Text
- Text Highlighter *(New)*
- Text 3D Flip *(New)*

**Device Mocks**
- Safari
- iPhone
- Android

**Buttons**
- Rainbow Button
- Shimmer Button
- Ripple Button

**Backgrounds**
- Flickering Grid
- Animated Grid Pattern
- Retro Grid
- Ripple
- Dot Pattern
- Grid Pattern
- Hexagon Pattern *(New)*
- Striped Pattern *(New)*
- Interactive Grid Pattern
- Light Rays *(New)*
- Noise Texture *(New)*

**Community**
- Shiny Button
- File Tree
- Code Comparison
- Scroll Progress
- Neon Gradient Card
- Comic Text
- Kinetic Text *(New)*
- Cool Mode
- Pixel Image
- Pulsating Button
- Warp Background
- Interactive Hover Button
- Animated Circular Progress Bar
- Backlight *(New)*

**Templates (Pro / paid, listed for completeness)**: CodeForge (New), AI Agent, Dev Tool, Mobile, SaaS, Startup, Portfolio, Changelog (New), Blog (New). Pro is a paid $199 one-time license (per landing page).

## 3 representative code snippets
Source: official registry JSONs at `https://magicui.design/r/<name>.json`. Verbatim component code (escaped newlines unescaped).

### 1) Animation — `text-animate.tsx` (truncated to top of variants — full file is ~300 lines)
```tsx
"use client"

import { memo } from "react"
import {
  AnimatePresence,
  motion,
  Variants,
  type DOMMotionComponents,
  type MotionProps,
} from "motion/react"

import { cn } from "@/lib/utils"

type AnimationType = "text" | "word" | "character" | "line"
type AnimationVariant =
  | "fadeIn"
  | "blurIn"
  | "blurInUp"
  | "blurInDown"
  | "slideUp"
  | "slideDown"
  | "slideLeft"
  | "slideRight"
  | "scaleUp"
  | "scaleDown"

const motionElements = {
  article: motion.article,
  div: motion.div,
  h1: motion.h1, h2: motion.h2, h3: motion.h3,
  h4: motion.h4, h5: motion.h5, h6: motion.h6,
  li: motion.li, p: motion.p, section: motion.section, span: motion.span,
} as const

interface TextAnimateProps extends Omit<MotionProps, "children"> {
  children: string
  className?: string
  segmentClassName?: string
  delay?: number
  duration?: number
  variants?: Variants
  as?: keyof typeof motionElements
  by?: AnimationType
  startOnView?: boolean
  once?: boolean
  animation?: AnimationVariant
  accessible?: boolean
}

const staggerTimings: Record<AnimationType, number> = {
  text: 0.06, word: 0.05, character: 0.03, line: 0.06,
}

// ... variants (fadeIn, blurIn, blurInUp, blurInDown, slideUp, …) and component body follow.
// Full source: https://magicui.design/r/text-animate.json
```
Install: `pnpm dlx shadcn@latest add @magicui/text-animate`

### 2) Effect — `animated-beam.tsx` (head; ~150 lines total)
```tsx
"use client"

import { useEffect, useId, useState, type RefObject } from "react"
import { motion } from "motion/react"

import { cn } from "@/lib/utils"

export interface AnimatedBeamProps {
  className?: string
  containerRef: RefObject<HTMLElement | null>
  fromRef: RefObject<HTMLElement | null>
  toRef: RefObject<HTMLElement | null>
  curvature?: number
  reverse?: boolean
  pathColor?: string
  pathWidth?: number
  pathOpacity?: number
  gradientStartColor?: string
  gradientStopColor?: string
  delay?: number
  duration?: number
  repeat?: number
  repeatDelay?: number
  startXOffset?: number
  startYOffset?: number
  endXOffset?: number
  endYOffset?: number
}

export const AnimatedBeam: React.FC<AnimatedBeamProps> = ({
  className, containerRef, fromRef, toRef,
  curvature = 0, reverse = false,
  duration = 5, delay = 0,
  pathColor = "gray", pathWidth = 2, pathOpacity = 0.2,
  gradientStartColor = "#ffaa40", gradientStopColor = "#9c40ff",
  repeat = Infinity, repeatDelay = 0,
  startXOffset = 0, startYOffset = 0, endXOffset = 0, endYOffset = 0,
}) => {
  const id = useId()
  const [pathD, setPathD] = useState("")
  const [svgDimensions, setSvgDimensions] = useState({ width: 0, height: 0 })

  const gradientCoordinates = reverse
    ? { x1: ["90%", "-10%"], x2: ["100%", "0%"], y1: ["0%", "0%"], y2: ["0%", "0%"] }
    : { x1: ["10%", "110%"], x2: ["0%", "100%"], y1: ["0%", "0%"], y2: ["0%", "0%"] }

  useEffect(() => {
    const updatePath = () => {
      if (containerRef.current && fromRef.current && toRef.current) {
        const containerRect = containerRef.current.getBoundingClientRect()
        const rectA = fromRef.current.getBoundingClientRect()
        const rectB = toRef.current.getBoundingClientRect()
        const svgWidth = containerRect.width
        const svgHeight = containerRect.height
        setSvgDimensions({ width: svgWidth, height: svgHeight })
        const startX = rectA.left - containerRect.left + rectA.width / 2 + startXOffset
        const startY = rectA.top - containerRect.top + rectA.height / 2 + startYOffset
        const endX = rectB.left - containerRect.left + rectB.width / 2 + endXOffset
        // const endY = rectB.top - containerRect.top + rectB.height/2 + endYOffset ; setPathD(...)
        // ... SVG path + motion.linearGradient render follow.
      }
    }
    updatePath()
    // ResizeObserver subscription + cleanup
  }, [/* deps */])

  // returns an absolutely positioned <svg> with an animated <linearGradient> stroke.
  return null // see full file: https://magicui.design/r/animated-beam.json
}
```
Install: `pnpm dlx shadcn@latest add @magicui/animated-beam`

### 3) Interactive — `marquee.tsx` (complete file)
```tsx
import { type ComponentPropsWithoutRef } from "react"

import { cn } from "@/lib/utils"

interface MarqueeProps extends ComponentPropsWithoutRef<"div"> {
  className?: string
  reverse?: boolean
  pauseOnHover?: boolean
  children: React.ReactNode
  vertical?: boolean
  repeat?: number
}

export function Marquee({
  className,
  reverse = false,
  pauseOnHover = false,
  children,
  vertical = false,
  repeat = 4,
  ...props
}: MarqueeProps) {
  return (
    <div
      {...props}
      className={cn(
        "group flex gap-(--gap) overflow-hidden p-2 [--duration:40s] [--gap:1rem]",
        { "flex-row": !vertical, "flex-col": vertical },
        className,
      )}
    >
      {Array(repeat).fill(0).map((_, i) => (
        <div
          key={i}
          className={cn("flex shrink-0 justify-around gap-(--gap)", {
            "animate-marquee flex-row": !vertical,
            "animate-marquee-vertical flex-col": vertical,
            "group-hover:[animation-play-state:paused]": pauseOnHover,
            "[animation-direction:reverse]": reverse,
          })}
        >
          {children}
        </div>
      ))}
    </div>
  )
}
```
Plus the registry injects Tailwind theme vars (`animate-marquee`, `animate-marquee-vertical`) and `@keyframes marquee` / `@keyframes marquee-vertical` automatically. Install: `pnpm dlx shadcn@latest add @magicui/marquee`.

## Aesthetic notes
Magic UI's visual identity is **clean, "design-engineer" startup landing-page**: lots of subtle gradient washes (orange→purple beam gradient `#ffaa40 → #9c40ff` is the signature), neon-ish edge lighting (border beam, shine border, neon gradient card), dotted/grid backgrounds, and restrained motion-physics text reveals (blur-in, slide-up). Color palette skews toward dark mode with thin white strokes, soft pastels, and conic-gradient highlights.

Comparison:
- **vs Aceternity UI** — Magic UI is *more restrained and product-marketing-coded*. Aceternity goes harder on 3D, parallax, glassmorphism, and "wow" hero effects (think portfolio-flex). Magic UI looks like it ships SaaS landing pages — it pairs naturally with shadcn block layouts. Both are TSX + Tailwind + Motion, both copy-paste, but Aceternity's components are typically heavier per-component.
- **vs ReactBits** — ReactBits is a broader grab-bag (React + sometimes plain JS, multiple animation libs incl. GSAP), aesthetically more eclectic / demo-reel. Magic UI is more opinionated and consistent (one motion lib, one util convention, one registry pipeline). If you want a cohesive landing-page kit, Magic UI; if you want one specific weird effect, ReactBits often has it.

## License & attribution
- **Repo license (magicuidesign/magicui):** **MIT** (verified via GitHub API: `spdx_id: MIT`). Free and open source. No attribution requirement under MIT beyond preserving the license notice if you redistribute the source.
- **`@magicuidesign/cli` npm package:** listed as **ISC** on npm registry (functionally MIT-equivalent, permissive). Treat as **unverified for all releases** — confirm in your installed `node_modules/@magicuidesign/cli/package.json` if license auditing matters.
- **Magic UI Pro (templates / extra blocks):** **paid commercial license, $199 one-time** (per https://magicui.design landing page). Not redistributable; separate from the OSS components.
- Component code is copy-pasted into your repo, so once installed it's yours to modify; no runtime npm dependency on Magic UI itself (only on Motion / cobe / etc. as needed).

## When to reach for Magic UI
Pick Magic UI over Aceternity / ReactBits when:
- You're already using **shadcn/ui** and want zero new tooling (same CLI, same `components/ui/` directory, same `cn` util).
- You want a **landing page / marketing site / dev-tool homepage** — marquees of logos, animated beams between feature icons, bento grids, device mocks, gradient hero text. This is its sweet spot.
- You want **AI/IDE-assisted component generation** — the official MCP server (`@magicuidesign/mcp`) is a real differentiator; Aceternity and ReactBits do not ship a first-party MCP (as of this research; **unverified for their latest releases**).
- You care about a **consistent motion lib** (everything is `motion/react`, no GSAP/anime.js mix) — easier to tree-shake and reason about bundle size.
- You want **Tailwind v4-ready** snippets (the marquee source uses v4 syntax like `gap-(--gap)`).

Prefer Aceternity when you need a hero 3D/glassmorphism showpiece. Prefer ReactBits when you need an oddball/one-off effect not in either catalog. Prefer plain shadcn when no motion is needed.

## URLs
- https://magicui.design/ — homepage
- https://magicui.design/docs — docs index / sidebar
- https://magicui.design/docs/installation — install flow
- https://magicui.design/docs/mcp — MCP server docs
- https://magicui.design/docs/components/marquee — Marquee component
- https://magicui.design/r/marquee.json — Marquee registry JSON
- https://magicui.design/r/animated-beam.json — Animated Beam registry JSON
- https://magicui.design/r/text-animate.json — Text Animate registry JSON
- https://magicui.design/r/shimmer-button.json — Shimmer Button registry JSON
- https://github.com/magicuidesign/magicui — main repo (MIT, ~21.3k stars at capture)
- https://github.com/magicuidesign/cli — CLI/MCP installer repo
- https://raw.githubusercontent.com/magicuidesign/cli/main/README.md — verified MCP config snippet
- https://registry.npmjs.org/@magicuidesign/cli/latest — npm metadata (`magicui-cli` v1.0.3)
- npm: `@magicuidesign/mcp` (MCP server), `@magicuidesign/cli` (installer)

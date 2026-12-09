# Skiper UI

## What it is
Skiper UI is a premium, animation-heavy component library positioned as "Un-common Components for shadcn/ui." Built by **gxuri**, it focuses on showy, motion-rich interactions (Apple-style parallax, dynamic islands, scroll effects, carousels, AI inputs) that go beyond what shadcn ships out of the box. The homepage claims **105+ outstanding components**, split free / pro.

## Tech stack
- React + TypeScript
- Tailwind CSS
- shadcn/ui registry compatible (advertises "Shadcn CLI 3.0 trusted registry")
- Animation libs vary per component: Motion (Framer Motion), GSAP, anime.js, lenis, etc.
- Common dependency examples surfaced on component pages: `lucide-react`

## Install / setup (exact CLI command from docs)
Per-component install via the shadcn CLI namespace `@skiper-ui` (verbatim from the homepage hero and component pages):
```bash
npx shadcn add @skiper-ui/skiper40
```
General pattern: `npx shadcn add @skiper-ui/<componentId>` (component IDs are `skiper1`–`skiper106`).

## MCP server (if any — install + config snippet)
**❌ MCP NOT VERIFIED.** No official MCP server was found on https://skiper-ui.com (homepage, /components, command palette). Distribution is via the shadcn CLI registry only. If an MCP exists it is not advertised on the public site as of this research — treat as **unverified**.

## Component inventory (grouped list)
Verbatim section headings + counts from https://skiper-ui.com/components:

- **New Releases** [2] — e.g. Auto Scale input (skiper105), Smooth caret input (skiper106)
- **Out of the box** [10] — Anime js scrollbar, Dynamic island, Things drag and scroll, Tik tik color list, Siena parallax, Infinite canvas, Apple Feature Block, Projects Showcase, Expandable tabs navigation, Custom tooltip
- **Minimal interactions** [21] — Apple play button, Theme toggle buttons, Music toggle btn, Rolling text, Animated number, CssLink, Animated icons 001, Text roll navigation, Mouse follow animations, Apple squicircle effect, Gooey Effect, etc.
- **Crazy Hover** [7]
- **Preloaders** [6] — Nike preloader, Words, Stairs, Double stairs, Pixel, Box loading
- **Crazy Hero** [4]
- **OG NavBars** [4] — Apple Navbar V001/V002, Vercel navigation bar, Nike menu
- **Scroll Effects** [19] — Card stack scroll, Scroll images reveal 001/002/003, Text Scroll, Svg follow scroll, Vercel scroll with blur, 3D Rolling Text on scroll, Scroll progress 001/002/003, Scroll with fade, etc.
- **Web3 Unlocked** [5] — UniSwap Country Dialog, Family wallet, Aave token swap, Family Receive button, etc.
- **Rauno** [3]
- **Vercel Unlocked** [5] — Vercel Tooltip, Vercel scroll with blur, Vercel navigation bar, Vercel Command Search, Vercel Liquid simulation
- **Carousals** [8] — Perspective carousel, Card swipe, Inverted perspective, Creative 001/002, Shadcn clipPath, Apple carousel, Dia Browser's Carousal
- **Development tools** [3] — Breakpoint indicator, Debug Pannel, etc.
- **Video Players** [3]
- **AI Input** [5] — AI Input 001–005

Total verified IDs span `skiper1` through `skiper106` (some gaps, e.g. skiper93 missing).

## 3 representative code snippets (verbatim from docs/registry)

**1. Install command (from skiper40 component page):**
```bash
npx shadcn add @skiper-ui/skiper40
```

**2. CssLink (skiper40) usage example — verbatim from page:**
```tsx
import {
  Link000,
  Link001,
  Link002,
  Link003,
  Link004,
  Link005,
} from "@/components/v1/skiper40";

const Skiper40Demo = () => {
  return (
    <div className="flex flex-col gap-4">
      {/* no animation */}
      <Link000 href="#">Contact Us</Link000>

      {/* underline left to right */}
      <Link001 href="mailto:contact@example.com">Contact Us</Link001>

      {/* underline right to left */}
      <Link002 href="https://example.com">Visit Website</Link002>

      {/* underline center */}
      <Link003 href="/about">About Page</Link003>

      {/* height 0 - full */}
      <Link004 href="/services">Our Services</Link004>

      {/* width 0 - full width*/}
      <Link005 href="/contact">Get in Touch</Link005>
    </div>
  );
};
```

**3. Dependency declaration (from skiper40 page metadata):** `lucide-react`

## Aesthetic notes
Polished, motion-forward, heavily inspired by Apple, Vercel, Family, Aave, Nike, and other award-winning marketing sites. Lots of physics, parallax, scroll-tied animation, gooey effects, perspective carousels, and "dynamic island"-style interactions. Strongly opinionated — feels like a showreel of micro-interactions rather than a neutral primitive set. Homepage uses a maximalist ASCII-letter hero.

## License & attribution
Two-tier model: **Free** components (Free Component badge) and **Premium / Pro** components (paid subscription). Pricing page advertises Free vs Pro tiers. Source code is revealed via "Source Code" button on each component page once unlocked. Author: gxuri. Support: hello@skiper-ui.com.

## When to reach for it (vs ReactBits/MagicUI/Aceternity)
- **Reach for Skiper UI** when you want *unique, recognizable, "wow"* interactions — Apple-style dynamic island, Family-app-style buttons, Vercel-style scrolls — beyond the standard MagicUI/Aceternity vocabulary. Particularly strong on premium scroll effects, carousels, and dock/nav imitations of famous sites.
- **Prefer MagicUI** for free, MIT-licensed, broad coverage with a coherent style.
- **Prefer Aceternity** for cohesive Tailwind+Framer Motion landing-page blocks.
- **Prefer ReactBits** for curated hand-picked hero/interaction primitives.

## URLs
- Homepage: https://skiper-ui.com
- Components index: https://skiper-ui.com/components
- Example component page: https://skiper-ui.com/v1/skiper40
- Pricing: https://skiper-ui.com/pricing
- Support: hello@skiper-ui.com

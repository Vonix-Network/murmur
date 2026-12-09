# Aceternity UI

## What it is
Aceternity UI is a copy-paste React component library focused on highly polished, animated, "premium-feeling" UI primitives (backgrounds, cards, hero sections, text effects, 3D and scroll interactions). It is built and maintained by **Manu Arora** (`@mannupaaji` on X / GitHub), who is publicly credited as the creator across the site (footer "Building in public at @mannupaaji", testimonials, and the official Twitter link in the docs sidebar). The library has two distinct offerings:

- **Free tier (`ui.aceternity.com/components`)** — open, shadcn-style copy-paste components. No login required. Distributed via the public `https://ui.aceternity.com/registry/<name>.json` registry, which is wired up to work with the official `shadcn` CLI.
- **Pro / All-Access (`ui.aceternity.com/pricing`)** — paid templates and **200+ premium "Blocks"** (full sections), plus 12+ end-to-end templates. Pricing observed on 2026-06-21: **Annual $169** (reg $249), **Lifetime $199** (reg $299, marked "Most popular"), **Team $1590** (10 seats, reg $1990). A "Free" column on the same page only grants "Access to all free components" at $0.

## Tech stack
Confirmed from the registry payloads, page metadata (`<title>Free React & Next.js Components — Tailwind CSS & Framer Motion`), and the install docs sidebar:

- **React** (function components, hooks, context)
- **Next.js** (the install docs walk you through `Install Next.js` first; components frequently use `"use client"`)
- **TypeScript** (all registry `.tsx` files are TS)
- **Tailwind CSS** (every component depends on Tailwind utilities; many use arbitrary values and custom CSS variables)
- **Framer Motion / `motion`** (the rebranded `motion/react`) — used by most animated components (testimonial quote: "Love to see such an amazing display of my favorite package, framer-motion"; many registry entries declare `"motion"` as an npm dependency)
- **three.js / @react-three/fiber / drei** — used by the `GitHub Globe`, `3D Globe`, and several other 3D/canvas components (unverified per-component list; confirmed at category level by the dedicated **3D** sidebar section)
- Misc: `clsx` + `tailwind-merge` (`cn` helper at `@/lib/utils`), `@tabler/icons-react` (e.g. `bento-grid` registry declares this as a dep), occasional `canvas` / WebGL shader code for "Shaders" and "Canvas Reveal Effect".

## Install / setup
Aceternity is **shadcn-compatible**. The official flow per the docs sidebar is: `Install Next.js` → `Install Tailwind CSS` → `Add utilities` (the `cn` helper at `@/lib/utils`) → use the CLI to add a component.

The install commands shown on each component page use the `shadcn` CLI pointed at Aceternity's hosted registry namespace `@aceternity/<slug>`:

```bash
# 1. Spotlight (background SVG with animated CSS) — verified from spotlight component page
npx shadcn@latest add @aceternity/spotlight

# 2. Aurora Background (animated gradient) — verified by fetching
#    https://ui.aceternity.com/registry/aurora-background.json (writes components/ui/aurora-background.tsx)
npx shadcn@latest add @aceternity/aurora-background

# 3. 3D Card Effect (perspective + mouse-tracking card) — verified registry entry exists at
#    https://ui.aceternity.com/registry/3d-card.json
npx shadcn@latest add @aceternity/3d-card
```

Notes:
- The CLI writes files to `components/ui/<slug>.tsx` under your project root (path encoded in each registry JSON).
- Registry entries also declare any extra npm deps (e.g. `motion`, `@tabler/icons-react`) and `registryDependencies` to other Aceternity components — `shadcn` resolves these automatically.
- There is **no Aceternity-branded CLI**. The sidebar item labelled "CLI" links to shadcn's CLI workflow (unverified whether Aceternity ships a thin wrapper; the install commands surfaced on component pages are vanilla `npx shadcn@latest add ...`).
- For non-Next.js / non-shadcn projects, you can manually copy the file content from `https://ui.aceternity.com/registry/<slug>.json` (the `files[].content` field is plain `.tsx` source).

## MCP server
**Aceternity does NOT ship a first-party MCP server.** Verified by:
- Inspecting `ui.aceternity.com/components`, `/pricing`, the full left-nav, and the licence page — no MCP mention anywhere.
- No `mcp` reference on the public site or in the Aceternity GitHub org footprint surfaced by search.

**Third-party community MCP servers exist** (unaffiliated, use at your own risk — operator should audit before installing):

1. **`yeshsurya/AceternityUI_MCP_Server`** (GitHub, README verified) — described as "MCP server for openly available Aceternity UI components." Lets an AI assistant browse / search / fetch component info & docs.
   - Install: `npm install -g aceternity-ui-mcp-server` (per its README; **unverified** that the npm package is actually published under that exact name — check `npmjs.com` before relying on it).
   - From source: `git clone https://github.com/yeshsurya/AceternityUI_MCP_Server && cd AceternityUI_MCP_Server && npm install && npm run build` then `npm start` or `node build/index.js`.
   - Claude Desktop config (from README):
     ```json
     {
       "mcpServers": {
         "aceternity-ui": { "command": "aceternity-ui-mcp-server" }
       }
     }
     ```
   - Env var `LOG_LEVEL` (debug/info/warn/error).
   - License of this MCP repo: **unverified** (operator should check the repo's LICENSE file).

2. **`rudra016/aceternityui-mcp`** (GitHub, title verified) — "A Model Context Protocol (MCP) server that provides seamless integration with the Aceternity UI component registry. Enables AI assistants … to search, discover, and install Aceternity UI components programmatically." README contents, install command, and license **unverified** (operator: inspect repo before use).

3. Also surfaced in search but **unverified**: `pypi.org/project/aceternity-mcp/` (PyPI was behind a Cloudflare challenge so contents are not confirmed), and listings on `lobehub.com/mcp/...` for both `devinoldenburg/aceternity-mcp` and `yeshsurya/aceternityui_mcp_server`.

Recommendation: of the two GitHub options, **`yeshsurya/AceternityUI_MCP_Server`** has a verified README with concrete install + Claude Desktop config — start there but pin a commit and review the source.

## Free tier component inventory
Sourced verbatim from the left-nav of `ui.aceternity.com/components` (all of these resolve to `/components/<slug>` and are accessible without login). "New" tags shown where the site marks them.

**Backgrounds & Effects**
- Webcam Pixel Grid *(New)*, Images Badge *(New)*, Parallax Hero Images *(New)*, Scales *(New)*, Dotted Glow Background *(New)*, Background Ripple Effect *(New)*
- Sparkles, Background Gradient, Gradient Animation, Wavy Background, Background Boxes, Background Beams, Background Beams With Collision, Background Lines, Aurora Background
- Meteors, Glowing Stars, Shooting Stars, Vortex
- Spotlight, Spotlight New, Canvas Reveal Effect, SVG Mask Effect, Tracing Beam, Lamp Effect, Grid and Dot Backgrounds, Glowing Effect, Google Gemini Effect

**Card Components**
- Keyboard, Terminal *(New)*, Tooltip Card *(New)*, ASCII Art *(New)*, Pixelated Canvas *(New)*
- 3D Card Effect, Evervault Card, Card Stack, Card Hover Effect, Wobble Card, Expandable Card, Card Spotlight, Focus Cards, Infinite Moving Cards, Draggable Card, Comet Card *(New)*, Glare Card, Direction Aware Hover

**Scroll & Parallax**
- Parallax Scroll, Sticky Scroll Reveal, Macbook Scroll, Container Scroll Animation, Hero Parallax

**Text Components**
- Canvas Text *(New)*, Encrypted Text *(New)*, Layout Text Flip *(New)*, Colourful Text, Squiggly Text *(New)*
- Text Generate Effect, Typewriter Effect, Flip Words, Text Hover Effect, Container Text Flip, Hero Highlight, Text Reveal Card, Text Flipping Board *(New)*

**Buttons**
- Magnetic Button *(New)*, Noise Background *(New)*, Tailwind CSS buttons, Hover Border Gradient, Moving Border, Stateful Button

**Loaders**
- Multi Step Loader, Loader

**Navigation**
- Notch *(New)*, Floating Navbar, Navbar Menu, Sidebar, Floating Dock, Tabs, Resizable Navbar, Sticky Banner

**Inputs & Forms**
- Signup Form, Placeholders And Vanish Input, File Upload, Gooey Input *(New)*

**Overlays & Popovers**
- Dither Shader *(New)*, Animated Modal, Animated Tooltip, Link Preview

**Carousels & Sliders**
- Images Slider, Carousel, Apple Cards Carousel, Animated Testimonials

**Layout & Grid**
- Layout Grid, Bento Grid, Container Cover

**Data & Visualization**
- GitHub Globe, World Map, Timeline, Compare, Codeblock

**Cursor & Pointer**
- Following Pointer, Pointer Highlight, Lens

**3D**
- 3D Globe *(New)*, 3D Pin, 3D Marquee

**Sections and Blocks — Free** (free section-level blocks; larger collections are Pro)
- Feature Sections, Cards Sections, Hero Sections

**Labs** (experimental, free)
- SVG Path Morphing *(New)*, Wispr Flow Text Animation *(New)*, Interface Crafts Cards *(New)*, Fey Cards *(New)*

## Pro tier component inventory
Pro content is gated behind All-Access purchase. The landing pages list these category headings (from the "Sections and Blocks" sidebar on `/components`, which routes into the Pro `Blocks` area; counts not enumerated per category):

- Hero Sections, Shaders *(New)*, Illustrations *(New)*, Logo Clouds, Bento Grids, CTA Sections, Testimonials, Team Sections *(New)*, Empty States *(New)*, Feature sections, Pricing sections, Cards, Navbars, Footers, Login and Signup, Contact Sections, Blog Sections, Blog Content Sections, FAQs, Sidebars, Stats Sections, Backgrounds *(New)*, Text Animations *(New)*

Pro **Templates** (from the sidebar; full Next.js sites):
- Productized Agency *(New)*, Simplistic SaaS *(New)*, Nodus Marketing, Agenforce Marketing, AI SaaS, Startup Landing Page, Proactiv Marketing, Minimal Portfolio, Minimalist Portfolio, Cryptgen Marketing, Playful Marketing, Agenlabs Agency, Devpro Portfolio, Foxtrot Marketing, Sidefolio Portfolio, Schedule Marketing.

Pricing (verified from `/pricing`, 2026-06-21, USD, one-time unless noted):
- Free — $0 (free components only)
- **Annual Access — $169** (was $249, paid yearly; 1 year of updates; private Discord; 48-hr support; AI-ready prompts for Lovable, V0, etc.)
- **Lifetime Access — $199** (was $299, "Most popular"; everything in Annual + lifetime updates + all future releases)
- **Team — $1590** (was $1990; 10 seats; everything in Lifetime)

All paid tiers explicitly include "200+ premium Component Blocks" and "12+ ready-to-use Templates" and "AI-ready prompts for Lovable, V0 and more".

## 3 representative code snippets
All three are copied verbatim from the official Aceternity registry (`https://ui.aceternity.com/registry/<slug>.json`, field `files[0].content`) — these are the canonical free-tier sources.

### 1. Background — `components/ui/spotlight.tsx`
```tsx
import React from "react";
import { cn } from "@/lib/utils";

type SpotlightProps = {
  className?: string;
  fill?: string;
};

export const Spotlight = ({ className, fill }: SpotlightProps) => {
  return (
    <svg
      className={cn(
        "animate-spotlight pointer-events-none absolute z-[1]  h-[169%] w-[138%] lg:w-[84%] opacity-0",
        className
      )}
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 3787 2842"
      fill="none"
    >
      <g filter="url(#filter)">
        <ellipse
          cx="1924.71"
          cy="273.501"
          rx="1924.71"
          ry="273.501"
          transform="matrix(-0.822377 -0.568943 -0.568943 0.822377 3631.88 2291.09)"
          fill={fill || "white"}
          fillOpacity="0.21"
        ></ellipse>
      </g>
      <defs>
        <filter
          id="filter"
          x="0.860352"
          y="0.838989"
          width="3785.16"
          height="2840.26"
          filterUnits="userSpaceOnUse"
          colorInterpolationFilters="sRGB"
        >
          <feFlood floodOpacity="0" result="BackgroundImageFix"></feFlood>
          <feBlend
            mode="normal"
            in="SourceGraphic"
            in2="BackgroundImageFix"
            result="shape"
          ></feBlend>
          <feGaussianBlur
            stdDeviation="151"
            result="effect1_foregroundBlur_1065_8"
          ></feGaussianBlur>
        </filter>
      </defs>
    </svg>
  );
};
```
Requires a Tailwind keyframe `animate-spotlight` (declared in the Aceternity "Add utilities" step).

### 2. Hero background — `components/ui/aurora-background.tsx`
```tsx
"use client";
import { cn } from "@/lib/utils";
import React, { ReactNode } from "react";

interface AuroraBackgroundProps extends React.HTMLProps<HTMLDivElement> {
  children: ReactNode;
  showRadialGradient?: boolean;
}

export const AuroraBackground = ({
  className,
  children,
  showRadialGradient = true,
  ...props
}: AuroraBackgroundProps) => {
  return (
    <main>
      <div
        className={cn(
          "transition-bg relative flex h-[100vh] flex-col items-center justify-center bg-zinc-50 text-slate-950 dark:bg-zinc-900",
          className,
        )}
        {...props}
      >
        <div
          className="absolute inset-0 overflow-hidden"
          style={
            {
              "--aurora":
                "repeating-linear-gradient(100deg,#3b82f6_10%,#a5b4fc_15%,#93c5fd_20%,#ddd6fe_25%,#60a5fa_30%)",
              "--dark-gradient":
                "repeating-linear-gradient(100deg,#000_0%,#000_7%,transparent_10%,transparent_12%,#000_16%)",
              "--white-gradient":
                "repeating-linear-gradient(100deg,#fff_0%,#fff_7%,transparent_10%,transparent_12%,#fff_16%)",

              "--blue-300": "#93c5fd",
              "--blue-400": "#60a5fa",
              "--blue-500": "#3b82f6",
              "--indigo-300": "#a5b4fc",
              "--violet-200": "#ddd6fe",
              "--black": "#000",
              "--white": "#fff",
              "--transparent": "transparent",
            } as React.CSSProperties
          }
        >
          <div
            className={cn(
              `after:animate-aurora pointer-events-none absolute -inset-[10px] [background-image:var(--white-gradient),var(--aurora)] [background-size:300%,_200%] [background-position:50%_50%,50%_50%] opacity-50 blur-[10px] invert filter will-change-transform [--aurora:repeating-linear-gradient(100deg,var(--blue-500)_10%,var(--indigo-300)_15%,var(--blue-300)_20%,var(--violet-200)_25%,var(--blue-400)_30%)] [--dark-gradient:repeating-linear-gradient(100deg,var(--black)_0%,var(--black)_7%,var(--transparent)_10%,var(--transparent)_12%,var(--black)_16%)] [--white-gradient:repeating-linear-gradient(100deg,var(--white)_0%,var(--white)_7%,var(--transparent)_10%,var(--transparent)_12%,var(--white)_16%)] after:absolute after:inset-0 after:[background-image:var(--white-gradient),var(--aurora)] after:[background-size:200%,_100%] after:[background-attachment:fixed] after:mix-blend-difference after:content-[""] dark:[background-image:var(--dark-gradient),var(--aurora)] dark:invert-0 after:dark:[background-image:var(--dark-gradient),var(--aurora)]`,
              showRadialGradient &&
                `[mask-image:radial-gradient(ellipse_at_100%_0%,black_10%,var(--transparent)_70%)]`,
            )}
          ></div>
        </div>
        {children}
      </div>
    </main>
  );
};
```
Requires the `animate-aurora` keyframe (added via the "Add utilities" step).

### 3. Interactive card — `components/ui/3d-card.tsx`
```tsx
"use client";

import { cn } from "@/lib/utils";

import React, {
  createContext,
  useState,
  useContext,
  useRef,
  useEffect,
} from "react";

const MouseEnterContext = createContext<
  [boolean, React.Dispatch<React.SetStateAction<boolean>>] | undefined
>(undefined);

export const CardContainer = ({
  children,
  className,
  containerClassName,
}: {
  children?: React.ReactNode;
  className?: string;
  containerClassName?: string;
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [isMouseEntered, setIsMouseEntered] = useState(false);

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!containerRef.current) return;
    const { left, top, width, height } =
      containerRef.current.getBoundingClientRect();
    const x = (e.clientX - left - width / 2) / 25;
    const y = (e.clientY - top - height / 2) / 25;
    containerRef.current.style.transform = `rotateY(${x}deg) rotateX(${y}deg)`;
  };

  const handleMouseEnter = (e: React.MouseEvent<HTMLDivElement>) => {
    setIsMouseEntered(true);
    if (!containerRef.current) return;
  };

  const handleMouseLeave = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!containerRef.current) return;
    setIsMouseEntered(false);
    containerRef.current.style.transform = `rotateY(0deg) rotateX(0deg)`;
  };
  return (
    <MouseEnterContext.Provider value={[isMouseEntered, setIsMouseEntered]}>
      <div
        className={cn(
          "py-20 flex items-center justify-center",
          containerClassName
        )}
        style={{ perspective: "1000px" }}
      >
        <div
          ref={containerRef}
          onMouseEnter={handleMouseEnter}
          onMouseMove={handleMouseMove}
          onMouseLeave={handleMouseLeave}
          className={cn(
            "flex items-center justify-center relative transition-all duration-200 ease-linear",
            className
          )}
          style={{ transformStyle: "preserve-3d" }}
        >
          {children}
        </div>
      </div>
    </MouseEnterContext.Provider>
  );
};

export const CardBody = ({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) => {
  return (
    <div
      className={cn(
        "h-96 w-96 [transform-style:preserve-3d]  [&>*]:[transform-style:preserve-3d]",
        className
      )}
    >
      {children}
    </div>
  );
};

export const CardItem = ({
  as: Tag = "div",
  children,
  className,
  translateX = 0,
  translateY = 0,
  translateZ = 0,
  rotateX = 0,
  rotateY = 0,
  rotateZ = 0,
  ...rest
}: {
  as?: React.ElementType;
  children: React.ReactNode;
  className?: string;
  translateX?: number | string;
  translateY?: number | string;
  translateZ?: number | string;
  rotateX?: number | string;
  rotateY?: number | string;
  rotateZ?: number | string;
  [key: string]: any;
}) => {
  const ref = useRef<HTMLDivElement>(null);
  const [isMouseEntered] = useMouseEnter();

  useEffect(() => {
    handleAnimations();
  }, [isMouseEntered]);

  const handleAnimations = () => {
    if (!ref.current) return;
    if (isMouseEntered) {
      ref.current.style.transform = `translateX(${translateX}px) translateY(${translateY}px) translateZ(${translateZ}px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) rotateZ(${rotateZ}deg)`;
    } else {
      ref.current.style.transform = `translateX(0px) translateY(0px) translateZ(0px) rotateX(0deg) rotateY(0deg) rotateZ(0deg)`;
    }
  };

  return (
    <Tag
      ref={ref}
      className={cn("w-fit transition duration-200 ease-linear", className)}
      {...rest}
    >
      {children}
    </Tag>
  );
};

export const useMouseEnter = () => {
  const context = useContext(MouseEnterContext);
  if (context === undefined) {
    throw new Error("useMouseEnter must be used within a MouseEnterProvider");
  }
  return context;
};
```

## Aesthetic notes
Aceternity's signature look is "premium SaaS / agency landing page, late-night-IDE dark mode". Concretely, the visual tricks that recur across the library:

- **Heavy use of CSS gradients + blurs**: large `feGaussianBlur` SVG filters (Spotlight), `repeating-linear-gradient` layered with `mix-blend-difference` and `invert filter` for the Aurora aesthetic, radial mask gradients for spotlights and lamp effects.
- **Glow / spotlight tropes**: lamp effect, spotlight (and "Spotlight New"), card spotlight, glow border gradient, glowing stars/meteors/shooting stars — almost every background component renders one or more soft-glow ellipses with low opacity.
- **3D transforms via raw CSS** (no three.js required for many "3D" effects): `perspective`, `transform-style: preserve-3d`, mouse-tracked `rotateX/rotateY` (see `3D Card Effect` snippet above). True three.js is reserved for `GitHub Globe`, `3D Globe`, canvas shaders and a few others.
- **Framer Motion layout / scroll choreography**: `Hero Parallax`, `Macbook Scroll`, `Container Scroll Animation`, `Sticky Scroll Reveal`, `Tracing Beam`, `Apple Cards Carousel`, `Animated Testimonials` all hinge on `useScroll` / layout animations.
- **Typography effects**: "Text Generate Effect", "Typewriter", "Flip Words", "Encrypted Text", "Hero Highlight", "Colourful Text" — character/word-level Framer Motion staggers and gradient text fills.
- **Dark-first palette**: zinc/slate/black backgrounds, blue/indigo/violet accent ramps (the Aurora component literally hard-codes `#3b82f6 / #a5b4fc / #93c5fd / #ddd6fe / #60a5fa`).
- **Arbitrary Tailwind everywhere**: components freely use `[mask-image:...]`, `[transform-style:preserve-3d]`, `[--aurora:...]`, etc., which presumes Tailwind JIT.
- **Composable shadcn-style API**: components export multiple sub-components (`CardContainer`, `CardBody`, `CardItem`) so consumers tweak layout while keeping the motion behavior. Files live under `components/ui/<name>.tsx` and depend on `cn` from `@/lib/utils`.

## License & attribution
- **Free tier components** (`/components`): The site does **not** publish an explicit OSS license file for the free components on the components pages themselves. The pricing page lists "Access to all free components" and "Copy and paste, no complexity" as Free-tier features, and the entire model is shadcn-style "copy the code into your project". There is **no copyleft, no attribution requirement surfaced on the free component pages**, but a formal license text (e.g. MIT) is **unverified** — the operator should not assume MIT and should check each component file / the Aceternity GitHub for a LICENSE before redistributing. In practice the community treats these as freely copyable into commercial projects, but that is custom, not a verified grant.
- **Pro tier ("Aceternity License")** — verified from `ui.aceternity.com/licence`:
  - **Permitted**: unlimited end products for self or clients; end products may be sold, licensed, sub-licensed, or freely distributed; modification and derivative works allowed; multi-use across many projects.
  - **Prohibited**: re-distributing the Item itself (or its source files) as stock; selling/reselling on any marketplace including Aceternity itself; creating themes/templates/derivative products to sell on marketplaces.
  - **Team licensing**: buy a team-size license if multiple devs will use it.
  - **Ownership**: author retains ownership; Aceternity grants you a non-exclusive, worldwide, ongoing use license.
  - **Third-party components inside Pro items** may carry their own (e.g. OSS / CC) licenses, identified per-item.
- **Attribution**: no public-facing attribution requirement found for either tier (unverified for the free tier — see caveat above). Crediting `@mannupaaji` is customary and good practice but not contractually required by anything observed.

## When to reach for Aceternity
Pick Aceternity over alternatives like **Magic UI** or **React Bits** when:

- **You're building a premium landing page, agency portfolio, or SaaS marketing site** and want the "expensive" look (glow, aurora, parallax, 3D card tilts, lamp effect) without designing it from scratch. Aceternity's tropes are basically the visual vocabulary of the current generation of YC/AI startup landing pages.
- **You want section-level Blocks, not just primitives.** Pro Blocks (Hero, Pricing, Bento, Testimonials, FAQ, CTAs) are far more numerous and more polished than Magic UI's equivalents — this is where the $199 lifetime arguably pays for itself for an agency.
- **You already use Next.js + Tailwind + Framer Motion + shadcn**. Aceternity slots in with zero ceremony: `npx shadcn@latest add @aceternity/<slug>` and you're done.
- **You want big visual moments** (Hero Parallax, Macbook Scroll, Google Gemini Effect, GitHub Globe, 3D Marquee) rather than tiny micro-interactions. Magic UI is denser in small numerical/text animations; Aceternity is denser in full-bleed showpieces.
- **The project is commercial / closed-source and you're OK paying for Pro** to unlock the templates — Magic UI is fully MIT, so for a strictly free-and-open stance Magic UI wins.

Reach for something else when: (a) you need rigorous accessibility / shadcn-Radix primitives (use shadcn/ui directly), (b) you want fully MIT-licensed source with explicit grant (use Magic UI or React Bits — Aceternity's free-tier license is *unverified*), or (c) you need lightweight, JS-light components (Aceternity leans heavy on motion + arbitrary Tailwind values and Framer Motion bundle weight).

## URLs
- https://ui.aceternity.com/components (component index)
- https://ui.aceternity.com/components/spotlight
- https://ui.aceternity.com/components/aurora-background
- https://ui.aceternity.com/components/3d-card-effect
- https://ui.aceternity.com/components/background-beams
- https://ui.aceternity.com/pricing
- https://ui.aceternity.com/licence
- https://ui.aceternity.com/registry/spotlight.json
- https://ui.aceternity.com/registry/aurora-background.json
- https://ui.aceternity.com/registry/3d-card.json
- https://ui.aceternity.com/registry/background-beams.json
- https://ui.aceternity.com/registry/hover-border-gradient.json
- https://ui.aceternity.com/registry/text-generate-effect.json
- https://ui.aceternity.com/registry/typewriter-effect.json
- https://ui.aceternity.com/registry/bento-grid.json
- https://ui.aceternity.com/registry/wobble-card.json
- https://github.com/yeshsurya/AceternityUI_MCP_Server (community MCP — verified README)
- https://raw.githubusercontent.com/yeshsurya/AceternityUI_MCP_Server/master/README.md
- https://github.com/rudra016/aceternityui-mcp (community MCP — repo exists, contents unverified)
- https://pypi.org/project/aceternity-mcp/ (community MCP — Cloudflare-gated, unverified)
- https://lobehub.com/mcp/devinoldenburg/aceternity-mcp (third-party listing, unverified)
- https://lobehub.com/mcp/yeshsurya/aceternityui_mcp_server (third-party listing of #1 above)

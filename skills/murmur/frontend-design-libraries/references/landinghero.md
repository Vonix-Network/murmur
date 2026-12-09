# LandingHero

## What it is
LandingHero is an AI website builder (landinghero.ai) with an attached **Design Library** at `/library` — a curated, "prompt-ready" gallery of UI component / section designs inspired by real websites. Components are captured via their **Chrome extension** ("LandingHero UI capture extension") that lets users scrape live website UI and contribute it to the library. The library markets itself as "1000+ UI Components Copyable as Prompts" — meaning the unit of reuse is an **AI prompt that regenerates a similar section**, not raw HTML/CSS source.

## Tech stack (verified via DOM inspection)
- **Next.js** (confirmed: `window.next` truthy on `/library`).
- **Tailwind CSS** — utility-class signatures all over article markup: `group relative cursor-pointer overflow-hidden border border-[#2b2a2c] bg-[#090909] transition-all duration-300 hover:-translate-y-1 hover:border-white/15 hover:bg-[#111111]`, plus `bg-linear-to-b from-[#f97518]/10 via-[#db2777]/5` gradient utilities (Tailwind v4 syntax: `bg-linear-to-b`).
- Dark palette baked into arbitrary-value Tailwind classes: near-black `#090909` cards on `#2b2a2c` borders with orange→pink hover glow (`#f97518` → `#db2777`).
- Standard React/Next client-side filtering UI (Components / Themes tab switches client-side; URL stays `/library`).

## How to use it
- **Site is free to browse** the gallery (no login wall to view thumbnails, titles, category tags).
- A **Login** link exists in the nav and a **Pricing** page is advertised — the product is the AI builder, not the library.
- The "1000+ components copyable as **prompts**" framing strongly implies the value-add (the actual prompt text) is delivered inside the builder / behind auth. Clicking an article tile on `/library` did **not** navigate to a detail route and did **not** open a code/source modal in the DOM (no `<pre>`, no `<code>`, no `<dialog>`, no `[role=dialog]` after click). The two buttons per card (likely "copy prompt" / "preview") appear to require interaction that wasn't accessible in this quick pass.
- A **Chrome extension** is offered for capturing UI from any live site into the library.

## Gating (honest assessment)
- **Browsing the library + categories + titles: open / no login.**
- **Raw component source code: not exposed on the library page.** The product positions copies as *prompts*, not code. Detail interactions (the per-card buttons) did not yield code in the public DOM in this session — likely login-gated or in-builder-only. Code-level reuse outside the LandingHero builder is **not** the intended workflow.

## MCP server
**None found.** No mention of MCP, Model Context Protocol, or an MCP server anywhere on the homepage, library page, or footer. Product surface is: AI Website Builder + Library + Chrome Extension.

## Library inventory
**Component categories** (from the `COMPONENTS` tab, verified buttons):
ALL, Heroes, Features, Pricing, Testimonials, Headers, Footers, Backgrounds, Docks, Buttons, Cards, Forms, Carousels, Modals, Tables, Loaders, General, FAQ, CTA, Blogs, Social Proof, Meet the Team. (22 categories incl. ALL.)

**Theme categories** (industries — verified from `THEMES` tab):
Beauty Salon, Business, Business: Car Wash Shop, Ecommerce Stores, Engineering Services, Enterprise, Furniture Store, Real Estate / Property, Repairing Services, Utility Services, Design Portfolio, Developer Portfolio, Education, Events, Fitness, Food Services (+ Cafes / Desi Restaurants / Fine Dine), General, Healthcare (+ Hospitals / Wellness Center), Home and Living, Indian Events, Indian Weddings, Lifestyle Service, Marketing Agency, Professional Services (+ Consultants), SaaS, Stores (+ Sneakers Store), Travel, Utility Services, Visiting-Card-Website, Wedding. (~38 theme buckets — heavy India-market focus.)

**Visible on first page of `/library`:** 24 article cards. Site claims **1000+ components** total. No per-category count exposed in DOM; pagination/infinite-scroll loads more.

## 3 representative sections (titles + classification, code gated)
Verified card titles from the live grid:
1. **"hero section with galaxy effect and glass cards"** — Category: Heroes. Aesthetic cue: animated cosmic background + glassmorphism cards.
2. **"Pricing section with glow buttons"** — Category: Pricing. Aesthetic cue: dark UI with luminous CTA buttons (matches site's own orange→pink glow palette).
3. **"Tile grid feature section with card reveal on click"** — Category: Features. Aesthetic cue: interactive tile grid with click-to-reveal interaction.

Other notable titles seen: "Hero section with pixel animation on load", "Animated Code Terminal with Laptop Mockup Tech Stack Display", "Testimonial cards in pastel style", "Animated form", "Hero section with masked images in bottom", "Hero section with dashboard glow".

**Code/markup for these sections is NOT exposed on the public library page** (no `<pre>`/`<code>` in DOM; click-through did not open a code panel). Verified shell markup for each card uses Tailwind:
```
<article class="group relative cursor-pointer overflow-hidden
  border border-[#2b2a2c] bg-[#090909] transition-all duration-300
  hover:-translate-y-1 hover:border-white/15 hover:bg-[#111111]">
  <div class="pointer-events-none absolute inset-x-0 top-0 h-24
    bg-linear-to-b from-[#f97518]/10 via-[#db2777]/5 to-transparent
    opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
  ...
</article>
```

## Aesthetic notes
- **Dark SaaS / AI-startup** aesthetic on the library shell itself: near-black canvas (`#090909`), subtle gray hairline borders (`#2b2a2c`), warm orange→pink glow accents (`#f97518` → `#db2777`) revealed on hover.
- Content (the captured components) skews **broad and eclectic** — heavy on Heroes, lots of "glow / galaxy / glass / pixel / masked / kinetic" effect-driven titles. Strong **animation-forward / decorative** vibe rather than minimalist. Themes show heavy **small-business and local-services / Indian-market** coverage (weddings, salons, car wash, desi restaurants) alongside SaaS — unusual for a component library.
- Naming convention is poetic ("Velvet Precision", "Astral Veil", "Ochre Structure", "Crimson Inkwell") — leans editorial/AI-generated.

## License & attribution
- No license terms visible on the `/library` page or footer. Footer lists: Privacy Policy, Terms & Conditions, Refunds Policy, Contact Us. © 2026 LandingHero AI, Inc.
- Components are described as **"inspired by top websites"** and captured via the Chrome extension. Origin attribution model is unclear from public pages — captured-from-live-sites raises IP/attribution questions that the public surface doesn't address.

## When to reach for LandingHero
- ✅ You're already inside the **LandingHero AI builder** and want a starting prompt for a section style.
- ✅ You need **inspiration / mood-board** for landing pages, especially small-business / local-services / Indian-market verticals that big component libraries underserve.
- ✅ You want to **browse what AI-buildable landing sections look like** across many industries.
- ❌ You want **production-grade copy-pasteable React/HTML code** — go to shadcn/ui, Tailwind UI, Aceternity, Magic UI, 21st.dev. LandingHero ships prompts, not source.
- ❌ You need **clear licensing/attribution** for derivative work — not documented publicly.
- ❌ You want an **MCP server** to feed components to an agent — none exists.

## URLs
- Library: https://www.landinghero.ai/library
- Pricing: https://www.landinghero.ai/pricing
- AI Builder: https://www.landinghero.ai (homepage / "AI Website Builder")
- Blog: https://www.landinghero.ai/blogs
- Chrome extension: linked from library page (`CHROME EXTENSION — Capture UI components from live websites`)
- Login: https://www.landinghero.ai/login

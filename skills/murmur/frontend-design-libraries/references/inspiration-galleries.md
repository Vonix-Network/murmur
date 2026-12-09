# Design Inspiration Galleries & SVG Tools

Six sites used for **visual direction**, not code. Four are inspiration galleries; two are SVG generators. None of them ship an MCP server — these are human-browsing tools, not programmatic APIs.

---

## 1. Godly (now Recent.design)

- **URL:** https://godly.website (redirects to https://recent.design)
- **What it is:** A heavily curated gallery of "godly" websites — bold typography, big interactions, award-bait portfolios and brand sites. Filterable by category (portfolio, agency, SaaS, e-commerce) and by visual tag (3D, brutalist, dark, gradient, etc.).
- **Free vs paid:** Free to browse. No account required.
- **MCP:** None.
- **Best use case:** Early-stage vibe-finding. When a client says "make it feel premium" — open Godly, filter by their industry, screenshot 5 references.
- **Sample:** https://recent.design/?ref=godly

## 2. Httpster

- **URL:** https://httpster.net
- **What it is:** Long-running (since ~2011) curated feed of sites that look interesting *right now*. Less polished/awardsy than Godly, more raw indie/editorial/experimental — closer to a design blog roll than a hall of fame.
- **Free vs paid:** Free, no account.
- **MCP:** None.
- **Best use case:** Trend-spotting and finding work outside the usual Awwwards bubble. Good when you want references that don't already look like every other SaaS landing page.

## 3. Mobbin

- **URL:** https://mobbin.com
- **What it is:** The largest searchable library of real product screenshots — iOS, Android, and web apps from thousands of shipping products (Stripe, Linear, Airbnb, Notion, etc.). Browse by app, by flow (onboarding, checkout, empty state, settings), or by UI element (modal, tab bar, paywall).
- **Free vs paid:** Free tier shows limited screenshots per flow with watermarks/blur. **Mobbin Pro (~$36/mo or ~$288/yr)** unlocks full flows, exports, and high-res. Most serious product designers pay.
- **MCP:** None.
- **Best use case:** Reference for *interaction patterns* and *real product flows*, not visual style. "How does Stripe handle empty states?" → search Mobbin.
- **Sample:** https://mobbin.com/apps

## 4. Cosmos

- **URL:** https://www.cosmos.so
- **What it is:** Pinterest for designers, but better curated. Users build public "clusters" (moodboards) of images — type, color palettes, packaging, UI screenshots, fashion, architecture. The discovery algorithm is unusually good at surfacing visually-coherent rabbit holes.
- **Free vs paid:** Free to browse and save. **Cosmos Pro (~$8/mo)** adds private clusters, larger uploads, and AI search.
- **MCP:** None.
- **Best use case:** Building a moodboard for a brand or landing page. Search "editorial serif", "vaporwave gradient", "swiss grid" and clip results into a cluster you share with the client.
- **Sample:** https://www.cosmos.so/explore

## 5. Haikei

- **URL:** https://haikei.app
- **What it is:** Browser-based SVG **generator** (not a gallery). Produces blobs, waves, layered curves, stacked peaks, low-poly grids, mesh gradients, scribbles — all with live controls for color, complexity, and randomness. Export SVG or PNG.
- **Free vs paid:** Free for personal/commercial use, no signup. Some premium generators behind a one-time Pro license (~$30) but the free set covers 90% of needs.
- **MCP:** None — it's a visual editor.
- **Best use case:** Generating hero-section background shapes and section dividers in minutes. Pair with Tailwind by exporting SVG and pasting inline.
- **Sample:** https://app.haikei.app

## 6. MagicPattern

- **URL:** https://www.magicpattern.design
- **What it is:** SVG **pattern generator** — geometric tiles, hero gradients, mesh gradients, CSS background patterns, and a "placeholder" image generator. Sister product to Magic UI's spiritual neighbors but unrelated.
- **Free vs paid:** Most generators free with attribution or limited export. **Pro (~$8/mo or ~$49 one-time)** unlocks unlimited downloads, commercial use, and the full pattern library.
- **MCP:** None.
- **Best use case:** Tiled background patterns (think Stripe's gradient mesh or a subtle dot grid behind a pricing table) where Haikei's organic blobs feel wrong.
- **Sample:** https://www.magicpattern.design/tools/css-backgrounds

---

## How to use these together

A realistic workflow from blank Figma to shipped component:

1. **Vibe** → Browse **Godly/Recent.design** and **Httpster** to lock the overall aesthetic. Screenshot 5–10 references.
2. **Moodboard** → Drop those screenshots into a **Cosmos** cluster, then let Cosmos's algorithm surface adjacent visuals (type pairings, color palettes, photography style). Share the cluster link with stakeholders.
3. **Patterns** → For specific flows (onboarding, pricing, empty states, settings), search **Mobbin** to see how shipping products solve the same problem. This is where you stop copying vibes and start copying interaction patterns.
4. **Backgrounds** → Generate hero/section visuals in **Haikei** (organic blobs, waves, mesh) or **MagicPattern** (geometric tiles, CSS gradients). Export SVG.
5. **Build** → Drop the SVGs into your component library of choice (shadcn/ui + Magic UI + Aceternity, etc.) and assemble.

Rule of thumb: **Godly/Httpster/Cosmos answer "what should it feel like?"**, **Mobbin answers "how should it work?"**, **Haikei/MagicPattern answer "where do I get the pretty SVG?"**.

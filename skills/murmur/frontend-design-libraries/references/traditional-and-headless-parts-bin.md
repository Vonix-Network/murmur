# Traditional npm libraries, headless primitives, and premium kits — the parts bin

This is NOT a "pick one and ship it" list. It's the **parts bin** for thematic synthesis. When a user asks for a theme ("cyberpunk dashboard," "botanical landing," "brutalist portfolio," "Vonix ops console"), pull a primitive for logic from column A, a headless backend for a11y from column B, an animation source from column C, and a visual reference from column D — then SYNTHESIZE a bespoke UI. The libraries below are raw material, not endpoints.

## Three layers of any modern React UI

Modern stacks separate **behavior + a11y** (headless primitives) from **styling** (your design tokens or a copy-first registry) from **motion/decoration** (animation libs). Match the layer you need to the library that ships it; don't grab a batteries-included library if you only need primitives.

| Layer | Pure plays | Mixed plays |
|---|---|---|
| **Behavior + a11y (headless)** | Radix Primitives, React Aria, Ark UI, Headless UI, Base UI | shadcn/ui (Radix + styles), Animate UI (Radix/Base/Headless + motion) |
| **Visual baseline (styled, prop-driven)** | MUI, Chakra UI, Mantine, Ant Design, NextUI/HeroUI, DaisyUI, Park UI, Tremor | Joy UI, KendoReact |
| **Motion + decoration** | Magic UI, Aceternity, ReactBits, Animate UI, Fancy Components | Skiper UI, Origin UI |

The synthesis move: pick ONE behavior layer, ONE visual baseline (or copy-first reg if you want full control), and bolt on motion/decoration as accent — not as foundation.

---

## Traditional npm component libraries (batteries-included)

These install via npm/yarn/pnpm, ship runtime code, and give you a complete design system. Use when you want **prop-driven DX**, complex data components out of the box, and don't need full source-level customization.

### MUI (Material UI + Joy UI + MUI X)
- **URL:** https://mui.com · Repo: https://github.com/mui/mui-x
- **Install:** `npm i @mui/material @emotion/react @emotion/styled` (Material) · `npm i @mui/x-data-grid` (X components)
- **License:** MIT for Material UI + Joy UI + MUI System + community MUI X. **Commercial (Pro/Premium)** for advanced MUI X features (multi-filter Data Grid, row grouping, Excel export, Scheduler, Chat). See https://mui.com/pricing/.
- **Stack:** React + Emotion (runtime CSS-in-JS) + TypeScript
- **Sub-products:**
  - **Material UI** — Google's Material Design implementation (most popular). 93.9k★, 5.8M weekly npm downloads.
  - **Joy UI** — MUI's in-house design system, less Material-y, more flexible aesthetically.
  - **Base UI** — UNSTYLED headless primitives from the MUI team (now at https://base-ui.com, separated brand).
  - **MUI System** — CSS utility props (`sx` prop) for rapid custom layouts.
  - **MUI X** — Data Grid, Date/Time Pickers, Charts, Tree View, Scheduler (preview), Chat (preview).
- **When to pick:** enterprise dashboard with complex data tables, date pickers, charts. Unmatched for the Data Grid alone (sorting, filtering, editing, virtualization, server-side pagination all built in). Trusted by Spotify, Netflix, Amazon, NASA, Tesla, Apple, Southwest.
- **Theme synthesis use:** pull MUI X Data Grid even on non-Material projects when you need an enterprise table. Wrap it in your own styled card to break the Material aesthetic.
- **Pitfalls:**
  - Emotion runtime CSS-in-JS has real perf cost on cold renders; check bundle size with `@next/bundle-analyzer`.
  - Material aesthetic is hard to fully escape; for non-Material brands, consider Joy UI or override with shadcn baseline.
  - MUI X Pro license is per-developer-per-year. Confirm seat count before committing.
  - v9 (Material UI + MUI X) is current as of late 2025; migration guides exist for v5→v6, v6→v7 if inheriting older codebase.

### Chakra UI (v3)
- **URL:** https://chakra-ui.com · Docs: https://chakra-ui.com/docs/components/concepts/overview · Pro: https://pro.chakra-ui.com
- **Install:** `npm i @chakra-ui/react @emotion/react` then `npx @chakra-ui/cli snippet add`
- **License:** MIT (core) + commercial Pro components
- **Stack:** React + Emotion (today) → Panda CSS (zero-runtime, roadmap) + TypeScript. Min Node 20.x.
- **Inventory (v3):** ~80+ components across Layout (Box, Flex, Grid, Stack, SimpleGrid, Wrap, Center, Container, Group), Typography (Text, Heading, Blockquote, Code, Prose, Highlight, Kbd), Forms (Combobox, Date Picker, Color Picker, Pin Input, Rich Text Editor on Tiptap, Tags Input, Number/Password Input, Slider, Switch, File Upload, Editable, Field, Fieldset), Navigation (Menu, Breadcrumb, Pagination, Tabs, Link Overlay), Disclosure (Accordion, Dialog, Drawer, Popover, Tooltip), Feedback (Toast, Alert, Progress, Skeleton, Spinner), Data Display (Table, Tag, Stat, Avatar, Badge, Card, List, Timeline).
- **When to pick:** you want shadcn-style composable DX with batteries already in (no Radix wrappers to assemble). Strong a11y baked in. Excellent dark mode + theming out of the box.
- **Theme synthesis use:** Chakra's `Box` + style props is the fastest way to prototype any theme. Once locked in, rip the props into Tailwind classes for production.
- **Pitfalls:**
  - v2 → v3 migration is BREAKING — v3 dropped `ChakraProvider` config in favor of system. Don't mix v2 + v3 components.
  - Emotion runtime cost same as MUI; the Panda CSS migration is announced but mid-roll.
  - Chakra's design language has a recognizable "look" (rounded, neutral); overrides are easy but visible defaults can leak through.

### Mantine
- **URL:** https://mantine.dev · Repo: https://github.com/mantinedev/mantine
- **Install:** `yarn add @mantine/core @mantine/hooks` + postcss-preset-mantine. Recommended via official template (`next-app-template`, `vite-template`).
- **License:** MIT (free, full-featured — no premium tier locking advanced components)
- **Stack:** React + PostCSS (NOT runtime CSS-in-JS — faster than Emotion-based libs) + TypeScript. CRA officially unsupported as of v7.
- **Sub-packages:** `@mantine/core`, `@mantine/hooks`, `@mantine/form`, `@mantine/dates`, `@mantine/charts` (Recharts), `@mantine/notifications`, `@mantine/tiptap` (rich text), `@mantine/dropzone`, `@mantine/carousel` (Embla), `@mantine/spotlight` (cmd-k), `@mantine/modals`, `@mantine/nprogress`, `@mantine/code-highlight`.
- **When to pick:** broadest single-vendor coverage at MIT license. ~120 components + ~70 hooks. Form library and date utilities are best-in-class for a free lib.
- **Theme synthesis use:** Mantine's hooks library (`useForm`, `useHotkeys`, `useDisclosure`, `useDebouncedValue`, `useFullscreen`, ~70 total) is portable to ANY theme — bring just the hooks even if you're building visuals with another lib.
- **Pitfalls:**
  - Distinctive teal/blue default palette — restyle aggressively or it screams "Mantine."
  - PostCSS preset is mandatory; can clash with custom PostCSS configs.
  - SSR setup requires `ColorSchemeScript` in `<head>` + `mantineHtmlProps` on `<html>` to avoid hydration warnings.

### Ant Design (`antd`)
- **URL:** https://ant.design · Docs: https://ant.design/docs/react/introduce · Pro: https://pro.ant.design
- **Install:** `npm install antd` (TypeScript types built-in — do NOT install `@types/antd`)
- **Current version:** v6.4.4 (dropped React 16/17 support in v6)
- **License:** MIT (core). Ant Design Pro template is also free.
- **Stack:** React + CSS-in-JS (token-based) + TypeScript. Tree-shaking by default.
- **Ecosystem:** Ant Design X (AI-focused UI), Ant Design Pro (production scaffold), Pro Components (advanced enterprise), Ant Design Mobile, Ant Design Mini (mini-programs), Ant Design Charts, Ant Design Web3, Ant Motion (motion lib).
- **AI tooling:** Official LLMs.txt at `/docs/react/llms`, **MCP server** at `/docs/react/mcp`, CLI at `/docs/react/cli`. First-class agent integration.
- **When to pick:** enterprise admin panels in APAC market. Densest information UIs of any free lib. Form, Table, Tree, Calendar are exhaustive. Excellent i18n support for dozens of languages.
- **Theme synthesis use:** Ant's `Form` + `Table` are unmatched for record-heavy CRUD. Pair with your own visual chrome on top.
- **Pitfalls:**
  - Strong "Ant" visual identity (blue primary, specific corner radii, dense spacing) — recognizable in the wild.
  - Component API verbosity (lots of options) → steep learning curve.
  - Frequent breaking changes between majors (v4→v5→v6); plan migration paths.

### NextUI / HeroUI
- **URL:** https://heroui.com (formerly NextUI before rebrand in 2024–2025)
- **Install:** `npm install @heroui/react framer-motion`
- **License:** MIT
- **Stack:** React + Tailwind CSS + Framer Motion + React Aria (under the hood)
- **When to pick:** Tailwind-first project that needs prebuilt components with motion baked in. Bridges the gap between shadcn (you assemble) and Mantine (batteries-included).
- **Theme synthesis use:** good for sharp, modern dark themes (Linear-ish, Vercel-ish). Less verbose than shadcn for assembly.
- **Pitfalls:**
  - Rebrand confusion: tutorials and Stack Overflow answers still reference "NextUI" — both names refer to the same lib.
  - Theming requires Tailwind plugin setup; not drop-in.

### Tremor
- **URL:** https://tremor.so · Repo: https://github.com/tremorlabs/tremor
- **Install:** `npx tremor add <component>` (or copy-paste blocks)
- **License:** Apache 2.0 (open source)
- **Stack:** React + Tailwind + Recharts (charts) + Radix Primitives (interactive bits)
- **When to pick:** **DASHBOARDS specifically.** Hand-tuned for KPI tiles, area/bar/line/donut charts, sparklines, tables with sortable columns, callouts, badges. Used by Vercel, OpenAI, and lots of analytics startups.
- **Theme synthesis use:** the FASTEST path to "dashboard that looks like Linear or Vercel." Pull the chart components even if you build other UI elsewhere — Tremor's chart palette is the cleanest in the free space.
- **Pitfalls:**
  - Acquired by Vercel in 2024; OSS Tremor library stable, but most new dev energy is going into Vercel's Geist DS now. Active enough for production but watch repo health.
  - Charts assume Recharts data shape; if you're committed to Chart.js or D3, Tremor isn't your fit.

### DaisyUI
- **URL:** https://daisyui.com
- **Install:** `npm i -D daisyui` then add to `tailwind.config.js` plugins array
- **License:** MIT
- **Stack:** Pure Tailwind plugin — semantic class names (`btn`, `card`, `modal`) instead of utility soup. No React-specific runtime; works in React, Vue, Svelte, plain HTML.
- **When to pick:** rapid prototyping in any framework, themed components (built-in `light`, `dark`, `cupcake`, `bumblebee`, `synthwave`, `cyberpunk`, `dracula`, `night`, `corporate`, 30+ themes).
- **Theme synthesis use:** **DaisyUI's built-in themes are a treasure trove** — when the user says "cyberpunk dashboard" or "synthwave landing page," DaisyUI ships a named theme that maps the entire palette in one config line. Lift the theme CSS variables even if you don't use the components.
- **Pitfalls:**
  - Semantic class names obscure the actual Tailwind utilities — can fight tree-shaking and confuse a team that knows raw Tailwind.
  - Component variety lower than React-native libs; works best for landing pages, not data-heavy apps.

### Park UI (Ark UI + Panda CSS)
- **URL:** https://park-ui.com · Repo: https://github.com/cschroeter/park-ui
- **Install:** copy-paste or CLI (`pnpm dlx @park-ui/cli components add button`)
- **License:** MIT
- **Stack:** Ark UI (headless, multi-framework) + Panda CSS (zero-runtime, type-safe tokens). Works in React, Solid, Vue.
- **When to pick:** you want shadcn-style copy-first DX but on TOP of Ark UI (more frameworks supported) and Panda CSS (zero-runtime perf). Future-proof for multi-framework codebases.
- **Theme synthesis use:** Panda CSS + Park UI gives you typed design tokens with zero runtime — ideal for design-system-heavy projects.
- **Pitfalls:**
  - Smaller ecosystem than shadcn; fewer community blocks.
  - Panda CSS has its own learning curve (codegen step).

### KendoReact
- **URL:** https://www.telerik.com/kendo-react-ui
- **Install:** `npm install @progress/kendo-react-grid` (per-component packages)
- **License:** **Commercial** (proprietary). 30-day trial. ~$1000+/dev/year.
- **Stack:** React + multiple theme packages (Default, Material, Bootstrap, Fluent)
- **Inventory:** 120+ components in premium (50+ in free tier "KendoReact Free"). Includes complex enterprise widgets: Scheduler, Gantt, Spreadsheet, PivotGrid, Treelist, Editor, PDF export, Excel export.
- **When to pick:** enterprise contracts where MUI X Pro/Premium isn't enough. You need Spreadsheet, Gantt, PivotGrid out of the box.
- **Theme synthesis use:** rarely the right call for creative work. Mention only when user asks "what about premium enterprise lock-in widgets."
- **Pitfalls:** license cost, vendor lock-in, distinctive Telerik aesthetic.

### Tailwind UI / Tailwind Plus
- **URL:** https://tailwindui.com (rebranded to "Tailwind Plus" as of 2025)
- **Pricing:** **$299–$799** one-time (lifetime). Marketing site components + application UI + e-commerce + templates (Catalyst, Spotlight, Salient, Studio, Syntax, Pocket, Compass, Transmit, Primer).
- **License:** Personal — single-user, any number of personal projects. Team — N developers. NO marketplace resale.
- **Install:** copy-paste raw HTML + React + Vue source from members area
- **When to pick:** marketing landing pages and SaaS dashboards by Steve Schoger's team. Reference-quality Tailwind craft. Comes with React + Vue + plain HTML for every component.
- **Theme synthesis use:** **Tailwind UI is the best teacher in the free/paid tier mix.** Even when you can't use the components directly (license), studying the HTML structure trains your eye for production-grade Tailwind. Pair with a real free lib for shipping.
- **Pitfalls:**
  - Owners regularly cite ROI; doesn't pay for itself on a single project unless it's a billable client.
  - Components are static — no animation library; bring Magic UI or Animate UI for motion.

---

## Headless primitives (behavior + a11y only — bring your own styles)

### Radix Primitives
- **URL:** https://radix-ui.com/primitives
- **Install:** `npm install @radix-ui/react-<component>` (per-package)
- **License:** MIT
- **Stack:** React + zero CSS (you style with anything)
- **Inventory:** Dialog, Dropdown Menu, Context Menu, Popover, Tooltip, Hover Card, Select, Combobox, Accordion, Tabs, Toggle, Switch, Radio, Checkbox, Slider, Toast, Toolbar, Navigation Menu, Scroll Area, Aspect Ratio, Avatar, Progress, Collapsible, Separator, Label, Form, Slot.
- **When to pick:** you're building a custom design system. shadcn/ui sits on top of these; you can do the same.
- **Theme synthesis use:** Radix is the default behavior layer for almost every modern themed UI. Pair with Tailwind for visuals or CSS vars for design tokens.

### React Aria (Adobe)
- **URL:** https://react-spectrum.adobe.com/react-aria
- **Install:** `npm install react-aria-components`
- **License:** Apache 2.0
- **Stack:** React + hooks-based (deep) or react-aria-components (high-level)
- **When to pick:** you need **best-in-class a11y**, internationalization (RTL, locale-aware date/number formatting), and touch + keyboard parity. Adobe-grade.
- **Theme synthesis use:** when the deliverable has accessibility audit requirements (gov contracts, financial UIs), React Aria is the most defensible choice. Combine with Tailwind for styling.

### Ark UI
- **URL:** https://ark-ui.com
- **Install:** `npm install @ark-ui/react` (or `@ark-ui/solid`, `@ark-ui/vue`)
- **License:** MIT
- **Stack:** React, Solid, Vue from one codebase (Zag.js state machine under the hood)
- **When to pick:** multi-framework org, or you want state-machine-driven primitives (more predictable than React-only libs).
- **Theme synthesis use:** Park UI sits on top of this; pick Ark when you want Park's flexibility without Park's specific aesthetic.

### Headless UI (Tailwind Labs)
- **URL:** https://headlessui.com
- **Install:** `npm install @headlessui/react`
- **License:** MIT
- **Inventory:** ~13 components (Menu, Listbox, Combobox, Switch, Disclosure, Dialog, Popover, RadioGroup, Tabs, Transition, Description, Field, Label).
- **When to pick:** Tailwind-first project where Radix feels heavy. Smaller surface, less ergonomic for complex menus, but pairs effortlessly with Tailwind utilities.
- **Pitfalls:** much smaller inventory than Radix; if you need Accordion or Tooltip you'll mix libs.

### Base UI
- **URL:** https://base-ui.com (separated from `@mui/base` in 2024, new brand)
- **Install:** `npm install @base-ui-components/react`
- **License:** MIT
- **Stack:** React + zero CSS
- **When to pick:** Adobe-grade a11y goals + you want the MUI team's design sensibility on top. Newer than Radix; ecosystem still growing.
- **Theme synthesis use:** Animate UI ports primitives across Radix + Base UI + Headless UI; if your theme synthesis wants modular swappable backends, Base UI fits the trio.

---

## How to use this parts bin for theme synthesis

When the user says a theme — "cyberpunk dashboard," "botanical landing page," "Vonix-branded ops console," "Apple-store-y product page" — DON'T just pick one library. Synthesize:

### Step 1: name the theme aloud and decompose it
- **Aesthetic vocabulary:** color palette, typography character, density, surface treatments (glass, neon, matte, paper).
- **UX archetype:** dashboard? marketing landing? app shell? form-heavy CRUD? content reader?
- **Motion intent:** static, subtle micro-interactions, decorative shader, or attention-grabbing chrome?
- **A11y bar:** WCAG AA minimum, AAA for gov/health, locale-aware for international.

### Step 2: pick ONE primitive layer (don't mix headless libs)
- Default → **Radix Primitives** (broadest, fast a11y, 90% of cases)
- Multi-framework or zag-state-machines → **Ark UI**
- Adobe-grade a11y → **React Aria**
- Tailwind-first, minimal surface → **Headless UI**
- MUI team's sensibility, modular → **Base UI**

### Step 3: pick the visual baseline (the "everything else" layer)
- Theme is rare/distinct (cyberpunk, brutalist, retro) → **shadcn/ui copy-first + Tailwind**, or **DaisyUI's named theme** as a starting palette
- Theme is enterprise/dense (admin, B2B) → **MUI Material or Ant Design** (accept the visual identity penalty)
- Theme is dashboard/KPI-driven → **Tremor** for charts + shadcn for chrome
- Theme is fast-prototype, any framework → **Chakra UI** for speed, then port to Tailwind once locked
- Theme is "looks like Linear / Vercel" → **NextUI/HeroUI** or **shadcn + Magic UI accents**

### Step 4: layer motion + decoration LAST
- Animated text, marquees, beams → **Magic UI**
- 3D glow, premium hero → **Aceternity**
- Shader backgrounds → **ReactBits**
- Animated primitives (interaction motion) → **Animate UI**
- Crazy hover/scroll effects → **Skiper UI**
- One-off motion accent → **Fancy Components**
- Pure-CSS micro accent (button, loader) → **Uiverse**

### Step 5: harvest tokens from premium / paid kits as inspiration ONLY
- **Tailwind Plus** components: study HTML structure for production-grade Tailwind craft. Don't copy verbatim unless licensed.
- **MUI X** Data Grid: the only legit reason to install commercial code in a free-tier creative skill — when nothing else does enterprise tables.
- **DaisyUI themes**: lift CSS variables (`--p`, `--s`, `--a`, `--n`, `--b1`, `--b2`, `--b3`) into your own Tailwind config; the themes are the gift, not the components.

### Step 6: assemble + verify
- Build the page in stages (see `visual-appeal-audit-recipe.md`).
- Per-stage commit (see SKILL.md "Audit → iterate → commit → re-audit").
- Vision-pass with brutal-honest prompts after each stage.

---

## Decision lookups by theme keyword

| Theme keyword | Reach for |
|---|---|
| **cyberpunk / synthwave / vaporwave** | DaisyUI theme (`cyberpunk`/`synthwave`) → CSS vars → shadcn for chrome → ReactBits Aurora/Dither for bg → Magic UI Animated Text |
| **brutalist / Swiss / minimalist** | shadcn + raw Tailwind. Headless UI for primitives. Skip motion libs entirely. Pull typography from Design Prompts skill. |
| **enterprise dashboard / SaaS admin** | Tremor for charts + shadcn for chrome + Radix for primitives. MUI X Data Grid if dense tables. |
| **Apple-store / luxury product** | Aceternity hero + shadcn baseline + Magic UI text reveals. Tailwind Plus for HTML structure study. |
| **botanical / organic / soft** | Chakra (rapid prototype) → shadcn (production). Magic UI Marquee for soft scrolling text. Animate UI for primitive motion. |
| **Linear / Vercel / Geist** | NextUI/HeroUI OR shadcn + Tremor. Magic UI for accents. Inspect Vercel's Geist + Linear's site for token reference. |
| **gov / health / a11y-critical** | React Aria primitives + custom Tailwind. Skip decorative motion. Audit with axe-core. |
| **B2B Asian enterprise** | Ant Design (cultural fit) + Ant Design Charts. Avoid Material/Tailwind aesthetics. |
| **mobile-first PWA** | Mantine (form/hooks/notifications) OR NextUI. Pull `@mantine/spotlight` for cmd-k regardless. |
| **landing page (any style)** | LandingHero structure + UI Prompt vibe + Magic UI/Aceternity components. Tailwind Plus marketing components for HTML study. |
| **content reader / docs / blog** | shadcn + Chakra `Prose` component for typography. Mantine `@mantine/code-highlight` for code blocks. Tremor only if data viz embedded. |

---

## Pitfalls of mixing too freely

1. **Two CSS-in-JS runtimes is one too many.** MUI (Emotion) + Chakra (Emotion) + styled-components in the same app DOUBLES runtime cost. Pick one CSS engine and stick.
2. **Headless libs don't compose: don't mix Radix Dialog with Headless UI Dialog in the same project.** Focus traps will fight, escape-key handlers will race. Pick ONE primitive layer per app.
3. **Tailwind versions matter.** Tailwind v3 vs v4 changes utility names (`bg-gradient-to-b` → `bg-linear-to-b`). Magic UI, Animate UI, and HeroUI ship v4-flavored utilities in newer components. Audit before installing into a v3 project.
4. **License sprawl.** Track which deps are MIT vs commercial vs Apache 2.0 vs AGPLv3 (Origin UI). Ship a `LICENSES.md` to the user if any one dep is non-MIT.
5. **AI integrations diverge.** Magic UI MCP, 21st.dev MCP, shadcn MCP, Ant Design MCP, Chakra Agent Skills all exist. Don't install all of them — pick the registry MCP that covers the libs you actually use.
6. **Theme synthesis without verification = visual debt.** Stop at "looks fine in dev" and you'll ship something the user never wanted. Always vision-pass the rendered page with brutal-honest prompts after each stage.

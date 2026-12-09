# Origin UI (now "coss ui")

## What it is
Origin UI has been acquired/rebranded as **coss ui** (the official Cal.com Design System). It is "a new, modern UI component library built on top of Base UI… Built for developers and AI." The current canonical domain is `coss.com/ui`; `originui.com` 301-redirects there. The legacy Origin UI components still live under `apps/origin/` in the monorepo. Tagline emphasizes copy-paste ownership of source code, shadcn-style.

## Tech stack
- React + TypeScript
- **Base UI** (the unstyled primitives — replaces Radix in the new coss generation)
- **Tailwind CSS v4** (explicit prerequisite in docs)
- shadcn CLI for distribution; coss ships its own registries (`@coss/ui`, `@coss/style`, `@coss/colors-neutral`, etc.)
- Migration guide explicitly covers moving from Radix → Base UI

## Install / setup (exact CLI command from docs)
From https://coss.com/ui/docs/get-started, verbatim:

New project setup (recommended):
```bash
pnpm dlx shadcn@latest init @coss/style
```

Add the full UI registry:
```bash
pnpm dlx shadcn@latest add @coss/ui
```

Add styles only / add UI + neutral colors:
```bash
pnpm dlx shadcn@latest add @coss/style
pnpm dlx shadcn@latest add @coss/ui @coss/colors-neutral
```

(Tabs for `bun`, `npm`, `pnpm`, `yarn` all shown — pnpm shown verbatim above.)

## MCP server (if any — install + config snippet)
**❌ NO MCP SERVER.** Instead coss ui ships an **AI Skill** ("Skills") that provides structured component knowledge to AI assistants. Documented at https://coss.com/ui/docs/skills — "Skills provide AI coding assistants with structured knowledge about coss ui components, patterns, and best practices… When installed, your assistant automatically loads it when working with coss ui components." Install command was rendered in a tabbed code block (visible but full string truncated in capture); the page is labeled "Install" and uses the same `pnpm dlx shadcn@latest add ...` pattern. The exact skill registry slug is **unverified** from the captured snippet. There is also a public `llms.txt` resource listed in the sidebar.

So: **MCP availability = NO. AI-assistant integration = YES via "Skills" + llms.txt.**

## Component inventory (grouped list)
Verbatim from sidebar at https://coss.com/ui/docs (Components section, alphabetical):

Accordion, Alert, Alert Dialog, Autocomplete, Avatar, Badge, Breadcrumb, Button, Calendar, Card, Checkbox, Checkbox Group, Collapsible, Combobox, Command, Context Menu *(New)*, Date Picker, Dialog, Drawer, Empty, Field, Fieldset, Form, Frame, Group, Input, Input Group, Kbd, Label, Menu, Meter, Number Field, OTP Field *(New)*, Pagination, Popover, Preview Card, Progress, Radio Group, Scroll Area, Select, Separator, Sheet, Skeleton, Slider, Spinner, Switch, Table, Tabs, Textarea, Toast, Toggle, Toggle Group, Toolbar, Tooltip.

**Component count: 54** primitives in the new coss ui registry.

**Hooks**: `useMediaQuery`, `useCopyToClipboard`.

**Particles** (separate showcase): homepage advertises **"Browse 492 particles"** — these are the variant snippets/blocks (legacy "Origin UI" inventory of dressed-up input/button/avatar variants etc.), accessed at https://coss.com/ui/particles.

**Overview pages**: Introduction, Get Started, Styling, Migrating from Radix, Skills, Changelog, Roadmap.

## 3 representative code snippets (verbatim from docs/registry)

**1. Init a new project with coss style (Get Started):**
```bash
pnpm dlx shadcn@latest init @coss/style
```

**2. Add the full UI registry:**
```bash
pnpm dlx shadcn@latest add @coss/ui
```

**3. Add UI + neutral color palette:**
```bash
pnpm dlx shadcn@latest add @coss/ui @coss/colors-neutral
```

(Individual per-component shadcn `add` snippets exist on every component page — unverified for specific component IDs in this capture, but follow the same `@coss/ui` namespace pattern.)

## Aesthetic notes
Clean, minimal, accessibility-first, design-system-grade. Visual language closely tracks Cal.com / modern Linear-era SaaS: tight typography, subtle shadows, restrained color, neutral palettes, light/dark first-class. Where MagicUI/Aceternity flex animation, coss ui flexes consistency, accessibility, and primitive composability. Particles section is where you find the "**492 variants**" of dressed-up inputs/avatars/buttons that built Origin UI's original reputation.

## License & attribution
Repository: https://github.com/origin-space/originui — licensed **GNU AGPLv3** (verified from raw `LICENSE`). README confirms the rebrand to coss.com/ui as the official Cal.com Design System. Source is open; consumers copy/own the component code (the shadcn ethos). Legacy Origin UI components remain at `apps/origin/` in the monorepo. Maintained by the Cal.com team / coss.com org.

## When to reach for it (vs ReactBits/MagicUI/Aceternity)
- **Reach for coss ui (Origin UI)** when you need a *complete, production-grade primitive set* with accessibility, Tailwind v4, Base UI, and AI-skill integration — i.e., the "shadcn replacement" tier. Also the right answer when you want hundreds of polished input/button/avatar **variants** (Particles) for forms-heavy products.
- **Prefer MagicUI** for animated marketing components on top of your primitives.
- **Prefer Aceternity** for landing-page hero blocks.
- **Prefer ReactBits** for one-off motion showcase pieces.
- coss ui is closer to **shadcn/ui + a Cal.com-grade design system** than to the "fancy" libraries.

## URLs
- Canonical homepage: https://coss.com/ui (originui.com 301 → here)
- Docs index: https://coss.com/ui/docs
- Get Started: https://coss.com/ui/docs/get-started
- Skills (AI integration): https://coss.com/ui/docs/skills
- Particles (variant gallery, 492): https://coss.com/ui/particles
- llms.txt: https://coss.com/ui/docs/llms.txt
- GitHub: https://github.com/origin-space/originui (AGPLv3)

# Animate UI

- **URL:** https://animate-ui.com
- **Docs:** https://animate-ui.com/docs · Components index: https://animate-ui.com/docs/components
- **Repo:** https://github.com/imskyleen/animate-ui (MIT, recognized by Vercel OSS Program)
- **Author:** Skyleen ([@imskyleen](https://x.com/imskyleen) · [@animate_ui](https://twitter.com/animate_ui))

## What it is

An **open component distribution** (NOT an npm library) of fully animated React components — same copy-first philosophy as shadcn/ui. Components land in your repo as source you can edit; no wrapper runtime.

Stack: **React + TypeScript + Tailwind CSS + Motion (motion.dev) + shadcn CLI registry**.

Positions itself as **complementary to Magic UI and shadcn/ui**, filling the animation-focused gap with primitives ported across multiple headless libraries.

## What's included

1. **Primitives (animated)** — Building blocks with animation baked in. Authored by Animate UI or ported from Radix UI, Base UI, and Headless UI. This is the differentiator: same animated primitive, multiple headless backends.
2. **Components** — Higher-level UI pieces with shadcn-flavored baseline styles, built on the animated primitives.
3. **Icons** — Animated Lucide icons.

### Component sections (from `/docs/components`)
- Animate UI (in-house)
- Radix UI (ports)
- Base UI (ports)
- Headless UI (ports)
- Buttons
- Backgrounds
- Community

## Install

Same flow as shadcn/ui:

```bash
# 1. Initialize shadcn in a Next.js / Vite / React project (if not already)
npx shadcn@latest init

# 2. Add an Animate UI component
npx shadcn@latest add <component-url-or-name>
```

The docs link the shadcn `add` command for each component. Animate UI components register through the standard shadcn registry pattern, so they coexist with Magic UI, Aceternity, and ReactBits in the same `components.json`.

### Import example (from docs)

```tsx
import { SlidingNumber } from '@/components/animate-ui/primitives/texts/sliding-number';

export default function Home() {
  return (
    <div>
      <SlidingNumber />
    </div>
  );
}
```

Components install into `@/components/animate-ui/...` by default, segregating them from your shadcn/ui and Magic UI directories — useful for keeping registries straight when mixing.

## MCP

**No first-party MCP server.** Use the official **shadcn MCP** (`npx shadcn@latest mcp init --client claude`) to let an AI assistant add Animate UI components via the registry pattern, same as ReactBits/Aceternity/Magic UI.

## License

**MIT** (verified in repo `LICENSE.md`). Safe for commercial use without the Aceternity-style ambiguity. No Commons Clause unlike ReactBits.

## When to pick Animate UI over neighbors

| You want… | Pick Animate UI when… |
|---|---|
| Animated headless primitives | You need the SAME animated UX on top of Radix / Base UI / Headless UI without reauthoring per backend. This is the unique value vs Magic UI. |
| Counters, sliding numbers, text reveals | Strong primitives section (e.g. `SlidingNumber`); pair with Magic UI when you also need decorative backgrounds. |
| Pure shadcn-vibe project | The baseline styling matches shadcn/ui exactly, so additions don't fight your existing design tokens. |

Pick **Magic UI** instead when you need the broadest catalog of decorative effects (marquees, beams, animated backgrounds). Pick **Aceternity** for premium 3D/gradient hero sections. Pick **Animate UI** when the design system is shadcn-based and the animation work is *interaction primitives*, not chrome.

## Pitfalls

1. **Component count is smaller than Magic UI / ReactBits.** Don't expect 70+ effects — Animate UI's value is *quality and primitive coverage*, not catalog breadth. Audit `/docs/components` before promising a full landing page from it alone.
2. **Two install paths share a registry namespace.** The docs example installs under `@/components/animate-ui/...`. If you've customized your shadcn `aliases.components` to a non-standard path, Animate UI's import paths in the docs won't match — adjust imports or the alias before shipping.
3. **Motion is a peer dep.** Components import from `motion/react`. Make sure `motion` is installed (`pnpm add motion`) — older codebases on `framer-motion` need to migrate or alias.
4. **Tailwind v4 assumed in newer components.** Like Magic UI, expect v4-flavored utility classes (`bg-linear-to-b`, etc.) in recent additions. Older Tailwind v3 projects may need manual rewrites.

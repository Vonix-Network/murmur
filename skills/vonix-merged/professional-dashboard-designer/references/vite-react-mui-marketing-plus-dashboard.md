# Vite + React 18 + React Router + MUI v6 (marketing site + customer dashboard)

Companion to the Next.js scaffold notes. This stack is a **client-side SPA** (Vite,
not Next), so the App-Router-specific advice (AppRouterCacheProvider, `.next/static`
deploy, `NEXT_PUBLIC_*`) does NOT apply. What follows is the Vite/CSR equivalent,
verified building a polished storefront + dashboard for a reseller gateway
(`apps/web` in an npm-workspaces monorepo, MUI v6.1, TS strict). Build passed clean.

## Monorepo build ORDER matters
- Web app imports a workspace `@scope/shared` package (types + pricing math + brand
  constants). That package emits to `dist/` via its own `tsc`. **Build shared FIRST**,
  or the web build can't resolve `@scope/shared`:
  `npm -w packages/shared run build && npm -w apps/web run build`.
- The repo-root `package.json` `build` script may chain apps that don't exist yet
  (e.g. `apps/gateway` before P1–P3 land). Root `npm run build` then fails on the
  missing app. Build the target workspace **directly** (`npm -w apps/web run build`)
  and call out the broken root script in the handoff instead of "fixing" it.
- `npm install` at root hoists all workspace deps to root `node_modules`; a near-empty
  "added 1 package" line after adding a new workspace is normal (deps were cached) —
  verify with `test -d node_modules/@mui` etc., don't assume it silently skipped.

## The `tsc -b` project-reference trap (REAL fix)
Vite's default React-TS template ships `"build": "tsc -b && vite build"` with
`tsconfig.json` `references: [{ "path": "./tsconfig.node.json" }]`. If your
`tsconfig.node.json` (the one that type-checks `vite.config.ts`) is a plain
`noEmit` config, `tsc -b` fails hard:
```
error TS6306: Referenced project '.../tsconfig.node.json' must have setting "composite": true.
error TS6310: Referenced project '.../tsconfig.node.json' may not disable emit.
```
Two clean fixes — prefer the first for a build-only typecheck:
1. Drop the reference and typecheck the app config directly:
   `"build": "tsc -p tsconfig.json --noEmit && vite build"` and remove the
   `references` array from `tsconfig.json`. `tsconfig.node.json` stays standalone
   for editor tooling of `vite.config.ts`.
2. Or make `tsconfig.node.json` a real composite project (`"composite": true`,
   emit a `.tsbuildinfo`) — heavier, only worth it if you actually want incremental
   project builds. Add `*.tsbuildinfo` to `.gitignore` either way.

## Layout WITHOUT Grid2 — CSS grid on `Box`
The Next notes say "use `Grid2` for the `size` prop." Equally valid and lighter for
bento/card layouts: skip Grid entirely and use MUI `Box` with `sx` display grid:
```tsx
<Box sx={{ display: "grid", gap: 3,
  gridTemplateColumns: { xs: "1fr", sm: "repeat(2,1fr)", lg: "repeat(3,1fr)" } }}>
```
Fewer imports, no Grid/Grid2 version confusion, trivially responsive. Use it for
model grids, KPI rows, pricing columns, feature grids.

## Bundle discipline for a CSR SPA (do this, don't ship one 1.1MB chunk)
A single-chunk MUI+recharts+framer-motion build is ~1.1MB / 331KB gzip — the whole
thing loads before the landing hero paints. Two moves cut it dramatically:
- **Route-level `React.lazy` + `<Suspense>`** in the router. Keep the landing page
  eagerly imported (it's the entry); lazy-load Auth/Dashboard/Docs/Billing/etc. Each
  page becomes its own small chunk.
- **`build.rollupOptions.output.manualChunks`** to split vendors:
  ```ts
  manualChunks: {
    "react-vendor": ["react","react-dom","react-router-dom"],
    "mui-vendor": ["@mui/material","@mui/icons-material"],
    "chart-vendor": ["recharts"],      // ~382KB — now loads ONLY on the dashboard
    "motion-vendor": ["framer-motion"],
  }
  ```
Result: landing ships its small app chunk + react/mui/motion vendors; recharts is
deferred to the dashboard route. Verified split with the vite build size table.

## "Renders with no backend" — the CSR analog of the Next mock gate
Same acceptance bar ("build + look right with no live API"), different mechanism —
there's no server render, so lean on React Query + a demo-data fallback:
- One typed fetch client (`lib/api.ts`) hitting relative `/api/*`; JWT bearer from an
  in-memory token synced to `localStorage` by an auth context. Normalize failures into
  a typed `ApiError { status, message, body }`.
- Vite dev `server.proxy` maps `/api` and `/v1` → the gateway (`:8080`) so the SPA
  talks to it without CORS in dev.
- A `lib/demoData.ts` with DETERMINISTIC sample balance/usage/keys/plans. Pages do
  `const balance = balanceQ.data ?? demoBalance;` and show a small info Alert when
  `query.isError` ("showing sample data — API unreachable in this preview"). The
  storefront/dashboard then renders fully for visual QA before the gateway exists,
  but a live error never silently masquerades as real data (the Alert is the tell).
- **Never substitute demo data for a successful-but-empty live response** — only on
  error/unreachable. Keep the fallback in the page, not the api client.

## Serving the built SPA (no Next `start`)
Vite `dist/` is static files. Ship a tiny zero-dep `server.mjs` (node `http`) that
serves `dist/` with an **SPA history fallback** (unknown paths → `index.html`) and
immutable caching for hashed `assets/*`. Multi-stage Dockerfile: `node:20-alpine`
build stage runs the monorepo install + shared build + web build, runtime stage
copies only `dist/` + `server.mjs`. `BrowserRouter` REQUIRES the history fallback or
deep links (`/app/dashboard`) 404 on refresh.

## Fonts self-hosted, no CDN
Use `@fontsource/<family>` imports in `main.tsx` (e.g. `@fontsource/inter/700.css`)
so there's no runtime Google-Fonts dependency; Vite fingerprints and bundles the
woff2. Set the same family in the MUI theme `typography.fontFamily`.

## Asset references with graceful fallback
Reference brand assets by public path (`url("/assets/logo.svg")`) layered OVER a CSS
gradient / inline-SVG glyph, so the UI looks authored even before real assets are
dropped in — a missing background image just renders transparent and the gradient
shows through. If a sibling process has already placed real assets in
`public/assets/`, align your references to the filenames that actually exist
(check first) rather than the ones you assumed.

## "Designed, not vibe-coded" theme moves that carried this build
- One `theme.ts` with brand tokens + exported `gradients`/`glassSx` objects reused
  everywhere (accent gradient on primary buttons with hover-shift + lift, glassmorphic
  cards via `backdrop-filter`, gradient text-fill headings, custom scrollbar, tab
  indicator as the accent gradient, dialog/table/chip overrides). Nothing one-off.
- Small primitive components (GradientText, GlassCard, SectionHeading, CodeBlock with
  copy button, CopyButton, ModelCard, PricingTable) keep every page thin and consistent
  — same discipline as the Next `components/ui.tsx` layer, just for a marketing+app SPA.

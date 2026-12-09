# Front-end audit playbook (Tecton dashboard)

For any review-only front-end audit of `dashboard/` — performance, a11y, or bug-class
sweep. The dashboard is Next.js 14 App Router + MUI v6 + MUI X DataGrid v7, all under
`src/` (`app/` routes, `components/`, `lib/`). Deliverable is a RANKED report (P0→P3)
with `file:line` refs written to `/tmp/review-*.md`. Do NOT edit source during a review.

## Get REAL numbers before writing anything (method — cost time this session)

The checked-in `.next/` is almost always a **dev build** (`eval-source-map`,
`react-refresh`, multi-MB chunks). Its absolute byte sizes are meaningless for a perf
report; only the *relative* ranking survives. Do NOT quote dev chunk sizes as prod.

1. Confirm it's dev: `head -c 300 .next/static/chunks/app/page.js` → if you see
   "eval-source-map"/"ATTENTION devtool", it's dev.
2. A prod build over a stale dev `.next` **corrupts** (`TypeError: e[o] is not a function`,
   "Error occurred prerendering"). Always `rm -rf .next` first.
3. Build with mock ON for a green build with no backend, mock OFF to inspect what really
   ships to prod:
   ```
   rm -rf .next && NEXT_PUBLIC_USE_MOCK=1 NEXT_PUBLIC_CONTROL_PLANE_URL=/api npx next build
   ```
   The final table gives authoritative gzipped **First Load JS** per route + the shared
   baseline. That table is what you cite in the report.
4. To prove what leaks into prod client chunks, build with `NEXT_PUBLIC_USE_MOCK=0` and
   grep the chunks for fixture-only strings:
   ```
   grep -rl "Token rejected (401)" .next/static/chunks   # fixture string → present = leaked
   ```

## Baseline facts about THIS dashboard (as of the audit)

- Shared First Load JS ≈ **87 kB** (MUI/emotion/React floor).
- `/app/activity` is the heaviest route (~331 kB) — the **MUI X DataGrid** dominates
  (`app/app/activity/page.tsx:17` static import). Everything else ~210–230 kB.
- Public `/` and `/pricing` are ~150–172 kB and are marked `'use client'` despite being
  100% static presentation — biggest cheap win to convert to RSC.
- All routes prerender **Static (○)** except `/app/servers/[id]` (dynamic `ƒ`). Good.
- Fonts: pure system-font stack, **no webfont download** (`lib/theme.ts:30-33`) — good
  for perf; named brand fonts silently fall back. Not a perf issue.
- No `next/image`/raster images; all visuals are inline SVG (hand-rolled `UsageAreaChart`
  deliberately avoids `@mui/x-charts`). No image-optimization debt.
- `next.config.mjs` has `modularizeImports` for `@mui/icons-material` (good) but not
  `experimental.optimizePackageImports`.

## Durable structural findings (recur across audits)

- **Every page is `'use client'`** (33/35 `.tsx`). Two are pure static (`app/page.tsx`,
  `app/pricing/page.tsx`) and should be Server Components. Extract only interactive leaves
  (e.g. a mobile-menu toggle) into small client children.
- **AppShell is rendered INSIDE each page** (`components/AppShell.tsx`, imported per-page)
  instead of a shared `app/app/layout.tsx`. Its mount `useEffect` (~line 285) fetches
  orgs/usage/entitlement, so it **refetches on every in-app navigation** (refetch storm +
  chrome flicker). Fix = hoist into `app/app/layout.tsx`; App Router keeps the layout
  mounted across child navigations.
- **Mock fixtures ship to prod** (verified). `lib/api.ts` statically imports the whole
  `__fixtures__/index.ts` at top level; `useMock()` is a runtime `process.env` check.
  Webpack inlines `"0"==="1"` to false but can NOT tree-shake the `mockX` bindings because
  they're captured in the `api` object's method closures — they stay as live references and
  ship on every route that imports `api` (incl. the public `/` page). Fix = move mock
  branches into `api.mock.ts` behind a dynamic `import()` so webpack code-splits/drops them.
- **Near-zero memoization** across the app (0 `React.memo`; `useMemo`/`useCallback` rare).
  Unmemoized `.filter()/.reduce()` in `activity/page.tsx:80-100` recompute every keystroke
  and hand DataGrid a new array identity each render (defeats its internal memo). Mapped
  row/bubble components (`chat/page.tsx` `MessageBubble`/`ToolActionCard`,
  `ActivityTimeline`) aren't `React.memo`'d → O(n) re-render per new item.

## Ranking discipline

P0 = real, measured perf hit on a hot path (public-page hydration, per-nav refetch storm,
dead bytes shipped to every user). P1 = significant but narrower (heavy dep on one route,
missing memo that breaks a library's own optimization). P2 = moderate. P3 = hygiene
(config flags, dead redirect routes like `/dashboard`, micro-opts). Every finding carries
`file:line` + a concrete fix, not just a diagnosis.

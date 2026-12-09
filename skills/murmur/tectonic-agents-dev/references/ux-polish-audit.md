# Tecton dashboard — UX / animation / polish audit playbook

Companion to `frontend-audit-playbook.md` (that one = perf/a11y/bug-sweep). THIS one = the
motion/spacing/micro-interaction/perceived-performance pass. Review-only unless asked to fix.

## Existing motion primitives — USE THESE, don't add framer-motion
`framer-motion` is NOT installed and does not need to be. `dashboard/src/components/ui.tsx` already exports:
- `PageTransition` (fade + rise on mount, reduced-motion-safe) — currently ONLY used by `AppShell`
  (`<PageTransition key={pathname}>{children}</PageTransition>`), so every route change crossfades once.
- `StaggerList` (per-child cascade fade/rise, wraps children in `PageTransition` with increasing delay)
  — **written but used NOWHERE.** The single highest-ROI polish fix is wrapping list/grid `.map()`
  output in `<StaggerList>` (servers list, agent grid, keys cards, invoice rows, team/session rows).
- `usePrefersReducedMotion()` — gate any new CSS/SVG animation on this for a11y.
Theme (`lib/theme.ts`) already has: amber focus-visible rings on Button/Input/Link, CssBaseline
reduced-motion kill-switch, ≥44px touch targets, WCAG-tuned muted text. Baseline is HIGH — findings are refinements.

## MUI `sx.borderRadius` gotcha (MEASURED, cost a wrong finding)
`sx={{ borderRadius: 4 }}` on a Paper does NOT mean 4px. MUI multiplies by `theme.shape.borderRadius`
(=10 here) → **40px**. Verify computed radius live before claiming a radius inconsistency:
`getComputedStyle(document.querySelector('.MuiPaper-root')).borderRadius`. Real inconsistencies found this way:
- StatCard/SectionCard comments say "~16px" but render 40px (doc drift).
- `MuiPaper.rounded` theme default = 16px; explicit cards = 40px → any Paper WITHOUT `sx.borderRadius` looks less round.
- Bare `<Paper elevation={0}>` wrappers around `ErrorState`/`EmptyState` (agents/keys/connections) have
  NO rounded class and NO sx.borderRadius → render **0px square corners** inside a 40px-rounded UI. Add `borderRadius:4` to them.

## Reliable live-audit browser mechanics (learned the hard way)
- Session token lives in **localStorage** keys `session` + `tecton.session`. So `page.goto()` (full reload)
  PRESERVES login in the Playwright MCP browser (localStorage persists per context). Prefer the
  **Playwright MCP** (`mcp__playwright__*`) over the browserbase `browser_*` stack for multi-page sweeps —
  the browserbase context expired session on hard nav and its `browser_type`/`browser_click` hit a
  CSS-selector-escaping bug on some refs. Fill/submit via `browser_evaluate` (native value setter +
  input/change events, then click the Sign-in button by text) when the ref-based type/click errors.
- Login creds used for the QA tenant this session: `visualqa2026@demo.tecton` (BYOK, 0 usage — good for empty states).
- **Best measurement is code + computed-style, not vision.** The shared vision API key (browser_vision AND
  vision_analyze both) returned 401 mid-session after the first call. Don't depend on it. DOM snapshots +
  `getComputedStyle` + reading the source give exact spacing/transition/radius values, which is more precise
  for a polish audit anyway. One good vision pass on the busiest page is enough for gestalt.
- **Responsive sweep in one shot:** `browser_run_code_unsafe` loop over `[1440,768,390]` ×
  page-list; per page `page.goto(waitUntil:'networkidle')` then `page.evaluate` to compute
  `documentElement.scrollWidth > innerWidth+1` (page h-overflow) and collect elements with
  `getBoundingClientRect().right > vw+2` (overflow culprits). Result this session: NO page-level
  h-overflow anywhere (the `overflowX:hidden` guards on html/body/AppShell hold); DataGrid content is
  wide but contained in its own scroll region (expected), chat quick-prompt chips overflow an
  intentional `overflowX:auto` strip, onboarding FaultLine SVG is decorative + clipped.
- Console-error check: run the live sweep, then `browser_console_messages(level:error)`. Ignore
  localhost:3010 / old-dev-server 404s and transient 401s from an earlier expired session — only the
  CURRENT prod navigation's count matters (was 0).

## Recurring polish findings (check these every audit; ranked P0→P3)
P0 (breaks the "polished" promise):
- Unused `StaggerList` → lists pop in as one block.
- Skeleton→content is a HARD swap on every `loading ? <Skeleton> : <content>` page → visible flash. Fix:
  crossfade the boundary (`<PageTransition key={loading?'sk':'data'}>` or `<Fade>`).
- `keys` page `KeyCard.save()`/`runTest()` had `try/finally` with NO `catch` → dead "Saving…" spinner +
  fail-honest gap. And BYOK-discount `Switch` + per-agent provider Selects mutate local state only (silent discard).
P1: SVG `Gauge` + `UsageAreaChart` render instantly (no stroke-dashoffset draw-in / area fade); overview
  cap panel shows contradictory 0%-gauge next-to-"Unlimited" on BYOK; empty StatCard delta caption dangles
  ("vs. last month" with no pill when delta undefined); overview daily-usage empty state is a bare centered
  line instead of the designed `EmptyState`; confirm-dialog `slotProps` styled on billing but default on
  server-detail (inconsistent); chat typing indicator is static italic text (no animated dots).
P2: activity DataGrid cramped on mobile (hide low-value cols < sm); settings Team/Security lists lack
  empty states + per-section skeletons; success actions toasted as `severity="info"` (billing/server) vs
  green `success` (agents/settings); hover-lift applied unevenly (server rows lift, overview server tiles
  don't); rail expand-on-hover overlays content with no scrim.
P3: top-bar search routes everything to /app/activity regardless of term; Notifications menu is hardcoded
  demo content shown on a fresh 0-usage tenant; disabled "coming soon" CTAs lack a consistent tooltip;
  determinate LinearProgress bars jump 0→value on mount (add transition).

## Report discipline
Write to `/tmp/review-ux-polish.md`, ranked P0→P3, every finding with `file:component:Lxx` + a concrete
MUI/CSS fix (no new deps). Lead the report by acknowledging the HIGH baseline so the ranking reads as
refinement, not rescue. Prove global claims (no overflow, 0 console errors, actual radius px) with measurement.

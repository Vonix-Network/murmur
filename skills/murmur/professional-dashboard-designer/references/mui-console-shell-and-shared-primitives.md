# Reusable App Shell + Shared UI Primitives (MUI v6 multi-surface console)

Captured building the full Tectonic Agents console (12 authed `/app/*` pages +
public landing + legal) in one pass. The point: when you must ship MANY surfaces
that all have to feel like one product, build a small shared layer FIRST, then
every page is thin. This keeps spacing/empty-states/secret-handling identical
across the whole app instead of drifting page to page.

## 1. `AppShell` as a per-page wrapper component (not a route-group layout)

Pattern that worked: `components/AppShell.tsx` is a `'use client'` component that
renders the persistent sidebar + top bar and takes `{children}`. Each `/app/*`
page does `return <AppShell>…</AppShell>`. Reasons to prefer this over an
`/app/layout.tsx`:
- One surface legitimately needs DIFFERENT chrome (the first-run **onboarding
  stepper** uses its own minimal centered chrome, NOT the sidebar). A shared
  layout forces every child into the same shell; a wrapper component lets
  onboarding opt out by simply not using `AppShell`.
- Pages stay self-contained and independently reasoned about.

Shell must include, at minimum:
- Permanent left sidebar `≥ md`; off-canvas `<Drawer variant="temporary">` `< md`
  toggled by a hamburger in the top bar (`display:{ xs:'block', md:'none' }` /
  inverse). `ModalProps={{ keepMounted:true }}` on the drawer.
- Grouped nav (`Operate` / `Configure` / `Account`) with an `isActive(pathname,href)`
  helper — exact match for the index route (`/app`), `startsWith` for children so
  `/app/servers/xyz` still lights up "Servers". Active item gets a left amber bar
  (`&::before`) + tinted bg + white text.
- Top bar: org switcher (Menu), a **usage pill** (clickable → billing, mini
  LinearProgress of cap %), notifications (Badge dot → Menu), account avatar Menu.
- **Mobile top-bar emptiness is a real QA finding.** When the org switcher +
  usage pill are `display:{xs:'none'}`, the mobile bar looks empty between the
  hamburger and the avatar. Fix: show the org NAME (`<FaultMark/> + display_name`,
  `noWrap`) in that gap on `xs` only.

## 2. Consolidate primitives in one `components/ui.tsx`

Ship these once and import everywhere — this is what makes 12 pages look authored:
- `PageHeader({title, subtitle, actions, backHref, backLabel})` — breadcrumb +
  title + subtitle + right-aligned action cluster. Every page's top.
- `SectionCard({title, subtitle, icon, action, children})` — the card vocabulary
  (icon chip + title + optional header action). Every content block.
- `EmptyState` / `ErrorState({onRetry})` / `ListSkeleton({rows,height})` — the
  three states the visual-QA bar demands, designed ONCE.
- `StatusPill({status})` — a single `Record<string,tone>` map (connected/online/
  active/valid/applied/paid/ok → success; starting/pending/proposed → amber;
  offline/untested/unknown → muted; error/invalid/denied/past_due → danger).
  One component renders every status across servers, connections, keys, billing,
  activity, incidents — so "connected" and "paid" and "online" all look the same.
- `MaskedTokenField` (see §3), `CopyChip` (click-to-copy masked refs/ids).

## 3. `MaskedTokenField` — the write-only secret input (do this for EVERY secret)

A real SaaS never displays a saved secret back. The component:
- If a masked ref is on file AND not rotating → render ONLY the masked chip +
  an "On file · write-only" badge + a **Rotate** button. No input.
- Rotate (or no existing key) → a `type="password"` field with helper text
  "Stored envelope-encrypted (KEK). We never display it back."
- Never bind the real value into the field; the input starts empty on rotate.
Use it for Discord/Telegram bot tokens, BYOK provider keys, panel API keys,
onboarding bot token — anywhere a credential is captured.

## 4. Trust-gated action buttons

For power actions gated by a permission/tier (e.g. only `trust==='act'` tenants
may start/stop/restart a server directly): render the button `disabled` and wrap
it in a `<Tooltip title="Set trust tier to 'act' to enable…"><span>…</span></Tooltip>`
(the `<span>` is required — MUI tooltips can't attach to a disabled button). Also
surface a small `observe/propose` chip in the header so the gate is visible, not
just felt. Destructive variant (Stop) gets danger-tinted border/hover.

## 5. Batched incremental typecheck between page waves

When generating many pages, run `npx tsc --noEmit` after every 3–4 pages, not
only at the end. Each checkpoint was EXIT 0 here and caught type drift early
(e.g. `icon: typeof SomeIcon` → use `SvgIconComponent` from `@mui/icons-material`
for icon-in-interface fields; aliased default-import identities are fragile).
Final `next build` with `NEXT_PUBLIC_USE_MOCK=1` confirmed all 23 routes green.

## 6. Sibling-subagent mid-write warning

`write_file`/`patch` may return a warning that another agent modified the file
after your last read ("modified by sibling subagent … Re-read before writing").
When YOU are the designated single owner of the deliverable, your full-file write
is authoritative — re-assert it (the warning is informational, not a failure).
If you were doing a surgical `patch`, re-read first. Note the collision in the
final report so the user knows another actor touched the tree.

## 7. Marketing landing ≠ app; route restructure

- Public front door lives at `/`; the app moved to `/app/*`. Old `/dashboard`
  routes become one-line `redirect('/app')` server components (build shows them
  as tiny `○ /dashboard 148 B`). Login → `/app`; signup → `/app/onboarding`.
- Root `layout.tsx` metadata carries the marketing SEO (title/description/OG)
  since `/` is the front door; a `'use client'` landing page can't export
  `metadata`, so put it in the (server) layout.
- Shared `MarketingNav` + `MarketingFooter` components keep `/` and `/legal/*`
  consistent; legal pages (`/legal/terms`, `/legal/privacy`) are required for a
  real Stripe SaaS — a shared `LegalPage({title,updated,intro,sections})` renders
  both from data.

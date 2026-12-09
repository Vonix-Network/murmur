# App-like dashboard flow and Venary Admin direction

Session-specific detail from WeedMeister/Pargon's dashboard-design guidance.

## Core correction
The user clarified that “dashboard flow” means more than copying dashboard screenshots. The target is an admin that feels like **navigating a real web app**:

- Persistent shell with sidebar/topbar/breadcrumbs.
- Predictable routes and deep links.
- Resource list pages that open resource detail/editor pages.
- Complex workflows in full pages, tabs, and cards — not large add/edit modals.
- Contextual actions in page headers/card headers.
- Grouped product modules that match how admins think, not implementation folders.

## Reference priorities

1. **Smart Home** — strongest app-like web UI reference.
   - Use for the feeling of navigating an application: rooms/devices/control panels, persistent shell, cards that represent controllable resources, toggles, right-side control panels, and app-module grouping.

2. **Nickelfox** — strongest visual direction for Venary Admin itself.
   - Use for dark enterprise polish: compact/sidebar-oriented shell, clean topbar/search, mature KPI cards, dashboard tables, subdued aqua/mint/orange/pink/blue accents.

2b. **Modernize Next dark** (owner-selected 2026-07-16 for `betaadmin` MUI rebuild).
   - Demo: `https://modernize-nextjs-dark.vercel.app/dashboards/ecommerce` (AdminMart **PRO** — do **not** copy proprietary source into VenaryAdminMUI).
   - Free MIT sibling (`adminmart/Modernize-Nextjs-Free`) is only ~6 pages and is **not** the dark ecommerce demo.
   - Adopt layout language via live inspection: Plus Jakarta Sans; blue-charcoal surfaces (`#2A3447`); ~270px sidebar; ~8px cards; soft dark elevation; colored KPI tiles; welcome/hero panel; dense chart + activity bento.
   - Keep Venary amethyst (`#A78BFA`) as brand/action accent; Modernize blue (`#5D87FF`) is optional layout accent only.
   - HTTrack/curl of public HTML/CSS/JS for token measurement is fine; never vendor the PRO source tree.

3. **Soft UI Dashboard 3** — strongest direction for Discord panel redesign.
   - Use for softer rounded cards, KPI strips, project/resource tables with icon/logo rows, progress bars, activity/timeline columns, help/documentation cards, and approachable panel hierarchy.

4. **Dashtreme** — important secondary enterprise admin reference.
   - Use for dense mature admin-console feel, practical stats, tables, and darker operations-console layouts.

## Normal dashboard entry flow
When an admin first enters a dashboard, they should see:

1. **Orientation** — app shell, breadcrumbs, title/subtitle, profile/actions.
2. **Operational snapshot** — KPI/stat cards answering “what is healthy, active, or needs attention?”
3. **Primary work surface** — the major table/chart/resource grid for the current area.
4. **Recent activity/timeline** — audit-like stream, orders overview, jobs, server events, Discord events, etc.
5. **Clear next actions** — primary CTA and card-level actions.

## Resource page flow
For CRUD/admin resources, prefer:

`Module overview -> Resource list -> /resource/new or /resource/:id -> cards/tabs -> save/back/audit`

Example for Minecraft servers:

- `/minecraft`: registry dashboard + KPI strip + table.
- `/minecraft/new`: full create page.
- `/minecraft/:id`: full edit/detail page with preview, core fields, links, images, metrics, feature toggles, audit.

## Media/image workflows
For resources with branding images:

- Keep icon/logo and hero/background independent.
- Support scraped candidates from project links when possible.
- Support uploads.
- Support manual image URLs.
- Show current selections and live preview before save.
- Candidate gallery tiles should have explicit `Set icon` and `Set hero/background` actions.

## Coordination workflow
For broad dashboard redesign work, split by domain with subagents when possible:

- One agent for the main admin shell/app-flow audit.
- One agent for resource-specific implementation (e.g. Minecraft editor).
- One agent for Discord panel if the user asks for Discord-specific work, using Soft UI as the dominant reference.

Main agent should keep ownership of final integration and verify subagent self-reports before claiming deployment success.

## Pitfalls learned

- Do not treat “dashboard” as only analytics cards. The user expects app navigation and module flow.
- Do not hide complex add/edit workflows in modals when a full page would feel more like a real web app.
- Do not over-generalize references: Smart Home informs app feel, Nickelfox + Modernize dark inform Venary Admin visual language, Soft UI informs Discord-panel polish.
- Horizontal-only overflow checks miss nested sidebar scrollbars — measure Drawer scroll ownership before calling shell polish done.
- When the worktree is dirty, make surgical scoped changes and avoid broad rewrites.

# Which "admin dashboard" is which

When the user says "my dashboard is broken" with no other context, it could
mean **either** the Venary admin dashboard OR the mcpanel/ops dashboard.
These are different codebases — loading the wrong skill wastes a triage
cycle (seen 2026-06-28: loaded `mcpanel-dev` for what turned out to be a
bug in Venary's `public/js/admin/pages/dashboard.js`).

## Triage table

| User says / screenshot shows | Codebase | Skill to load |
| --- | --- | --- |
| "admin dashboard", `admin.vonix.network`, panel titles like "Recent admin activity", "Concurrent users online", "Online now", URL like `/admin/...`, dark purple bento layout with `.admin-card` / `.admin-activity-row` classes | `/var/www/VenaryService/public/admin-pages/` + `public/js/admin/pages/*.js` (static HTML+JS served by Venary at :3199) | `venary-admin-api` |
| "mcpanel", "ops console", `mcpanel.vonix.network`, `ops.vonix.network`, tenant/panel/server tables, Next.js shell | `/root/DEV/vonix-ai-ops-web` (Next.js 15) + `/root/DEV/vonix-ai-ops-control` (Rust/Axum) | `mcpanel-dev` |
| Homepage, marketing, server list cards, BlueMap embeds | `/var/www/VonixNetworkHome-v13-work` (Astro) | `vonix-network` (this skill) |

## Quick disambiguator from a screenshot alone

- **Venary admin dashboard**: `.admin-card`, `.admin-activity-row`,
  `.admin-bento` class names; `<svg><use href="#i-activity"/></svg>` sprite
  icon next to panel titles; dark purple gradient bento layout; static
  HTML served at `/admin/...`.
- **mcpanel / ops**: React/Next surface, Tailwind-style utility classes,
  no `admin-card`; routes under `/p` (free panel) or `/c` (paid console);
  served by `vonix-ai-ops-web.service` at :3220.
- **Vonix.Network homepage**: Astro-rendered marketing pages, no admin
  controls at all.

## House rule

When triggered by an ambiguous "X is broken" report with a screenshot:
1. Read the screenshot for class names / panel titles / URL FIRST.
2. Pick the right skill from the triage table.
3. Only then start grepping code.

Loading `mcpanel-dev` for a `.admin-card`-flavoured screenshot will
produce a wasted triage cycle — the codebases share zero source files.

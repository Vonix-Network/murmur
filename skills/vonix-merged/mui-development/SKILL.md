---
name: mui-development
description: Build or debug MUI React apps; use for Vite/Next dashboards, DataGrid, Charts, Date Pickers, themes, builds, and visual QA.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/mui-development sha256:be38af7fcd4d2778; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# MUI-development router

Use for React apps using Material UI/MUI X: dashboards, admin panels, consoles, CRUD editors, marketing/auth surfaces, themes, DataGrid, Charts, Date Pickers, Grid API, or App Router cache issues. Pair with `professional-dashboard-designer` for information architecture and visual direction.

## Contract

- Choose Vite SPA for authenticated consoles by default; choose Next App Router when SSR/SEO/public content genuinely requires it. Pin package versions from the target repo.
- Treat MUI APIs as version-sensitive. Verify installed types/source for Grid, DataGrid, value formatters, charts, pickers, icons, theme providers, and Next cache integration before patching.
- Production UI must use real data or explicit development fixtures that cannot ship. No fake success toasts, swallowed failures, or optimistic state without rollback.
- Verify `tsc --noEmit`, production build, browser rendering at at least three viewports, keyboard/focus/contrast, loading/error/empty states, and console/network output.
- Do not deploy or alter external services without separate owner authority.

## Route by need

| Need | Reference |
|---|---|
| DataGrid version/clipping | `references/datagrid-v9-render-clipping.md` |
| dashboard shell/design | `professional-dashboard-designer` |
| build/runtime/deploy | relevant repo-local build/deploy procedure |

Use current installed MUI source and repo configuration as authority; load only the selected branch.

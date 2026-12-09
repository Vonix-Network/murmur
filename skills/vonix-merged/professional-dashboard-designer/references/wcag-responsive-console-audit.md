# WCAG and Responsive Audit for Next.js / MUI Consoles

Use this reference for accessibility reviews spanning public marketing, authentication, and authenticated dashboard routes.

## Audit order

1. Inventory shared primitives first: theme, app shell, public navigation/footer, auth shell, page header, form wrappers, table styling, dialogs, drawers, charts, and toast/status components.
2. Search all routes for `Switch`, raw `Select`, `IconButton`, `role="button"`, `DataGrid`, `Dialog`, `Drawer`, `Snackbar`, animation/transition declarations, `aria-*`, and landmarks.
3. Review cross-cutting defects before page-local issues. A missing label pattern in a shared shell or suppressed focus style in shared DataGrid styling has greater reach than an isolated page defect.
4. Run the hydrated app at 390 and 768 CSS px. Check keyboard flow, focus visibility, accessible names, drawer/dialog focus return, page and descendant overflow, and short-height mobile layouts.
5. Compute contrast from actual foreground/background tokens. Distinguish text contrast from non-text control-boundary and focus-indicator contrast.
6. Rank findings by blocked user task and blast radius, not merely by WCAG criterion count.

## High-value source checks

### Labels and names

- Adjacent visible text does not name a standalone MUI `Switch`; use `FormControlLabel`, `aria-label`, or `aria-labelledby`.
- Raw MUI `Select` needs `InputLabel` + `labelId`, or an explicit accessible name.
- Repeated icon-only actions need object-specific names such as `Remove user@example.com`, not generic `Remove`.
- Tooltips are supplemental. Do not rely on hover-only text as the sole accessible name or instruction.

### Keyboard and focus

- Prefer native links for route navigation and native buttons for actions.
- A custom `role="button"` must support Space as well as Enter, but replacing it with native semantics is usually better.
- Never remove DataGrid cell/header outlines without a visible `:focus-visible` replacement.
- Test arrows in tabs, selects, and grids; Escape and focus restoration in menus, drawers, and dialogs.

### Screen-reader semantics

- Require one main landmark and one H1 per page; label multiple nav landmarks.
- Add a skip link for persistent app/public navigation.
- Dynamic chat history should use log/live-region semantics without repeatedly announcing the full transcript.
- Async completion, loading, and failure states need deliberate `status` or `alert` behavior.
- Pointer-tooltipped charts need an accessible summary/table or keyboard-operable data points exposing exact values.

### Responsive behavior

- `overflow-x: hidden` can conceal clipping. Check both document overflow and descendants whose bounding boxes exceed their containers.
- Audit fixed horizontal rows containing long emails, user agents, tokens, statuses, and action clusters. Add mobile column/wrap behavior and `minWidth: 0`.
- For chat/workspaces, test width and height. `100vh` plus a large `minHeight` can push the composer below mobile browser chrome; prefer `100dvh` and shell-derived available height.
- Validate touch targets, especially `size="small"` icon buttons and clickable chips.

### Reduced motion

Search theme and route styles for transitions, transforms, smooth scrolling, skeleton/progress animation, and rotating icons. Add a global `prefers-reduced-motion: reduce` policy and use instant programmatic scrolling when requested.

## Evidence discipline

- Separate **code-confirmed**, **runtime-confirmed**, and **not verified** claims.
- If hydration or the test server fails, do not report empty DOM or zero overflow as a passing result. Record the blocker and continue with source-confirmed findings.
- Do not convert transient cache/build failures into durable product findings.
- Cite exact files and narrow line locations for every finding.
- Report positive controls too: named icon buttons, native MUI modal behavior, valid text-token contrast, or verified no-overflow routes.

## Suggested severity model

- **P0:** a core workflow is unusable or materially ambiguous for keyboard/screen-reader users across one or more major routes, especially repeated unnamed controls, invisible grid focus, or inaccessible dynamic primary content.
- **P1:** serious conformance or responsive degradation with a workaround, narrower scope, or requiring adverse content/device conditions.

Before finalizing, ensure each finding includes impact, WCAG mapping, evidence, and a concrete remediation.

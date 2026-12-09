# Astro Starlight shared-header layout

Use this reference when repairing a Starlight site header, search control, theme selector, or mobile navigation shell.

## Procedure

1. Read the installed framework components before editing:
   - `node_modules/@astrojs/starlight/dist/components/Header.astro`
   - `node_modules/@astrojs/starlight/dist/components/PageFrame.astro`
   - `node_modules/@astrojs/starlight/dist/components/MobileMenuToggle.astro`
2. Build once or inspect an existing generated page and print the `<header>` subtree from `dist/index.html`. Starlight commonly has an outer fixed `<header class="header">` and an inner component `<div class="header">`; style the inner component with `.page > header > .header`.
3. Use a bounded desktop three-zone grid:
   - `minmax(0, 1fr)` for the title zone;
   - a bounded center search zone such as `minmax(18rem, 32rem)`;
   - `minmax(0, 1fr)` for the right controls.
   Keep the title left, the search centered, and the theme/social controls right.
4. Constrain long titles at both wrapper and text-span level with `min-width: 0`, `overflow: hidden`, and `text-overflow: ellipsis`. Do not hide overflow on the whole page or header to mask a collision.
5. Target the search wrapper by a stable class-token selector such as `[class~="print:hidden"]:not(.right-group)` when framework classes contain punctuation. If a backslash selector is used, inspect the compiled CSS and prove that the intended selector survived minification.
6. Use a two-column mobile layout for title/search, keep the title truncation rules, and verify the separate Starlight mobile menu toggle rather than assuming it is inside the inner header.
7. Run the candidate gates:
   ```bash
   npm run check
   npm run build
   git diff --check
   ```
   Then parse representative generated HTML/CSS for the title, search, controls, grid, truncation, and route markers. Exercise a local preview with `curl` for `/`, one documentation route, and an unknown route.
8. Keep browser visual review separate from static proof. A successful build, HTTP 200, or compiled selector does not establish visual acceptance; record browser unavailability explicitly rather than inferring a pass.

## Pitfalls

- Do not style `.page > header > .header` as if it were the only header node; the outer and inner nodes can share the `header` class but have different responsibilities.
- Do not let the title's intrinsic `white-space: nowrap` width determine the whole grid; use `minmax(0, 1fr)` and span-level truncation.
- Do not widen the search to `100%` without a bounded center grid column; it can consume the title or right-control zones.
- Do not validate only the source stylesheet; inspect the compiled selector because Astro/Vite minification rewrites escaped class tokens.

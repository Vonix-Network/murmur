# Modernize dark dashboard reference extraction

Session-derived recipe for using a public dashboard demo as a visual reference without copying a paid template's proprietary source.

## Scope and licensing boundary

The Modernize dark demo at `https://modernize-nextjs-dark.vercel.app/dashboards/ecommerce` is a preview for a paid PRO template. The public page can be inspected for visual direction, but its bundled Next.js chunks are not the template source. Do not transplant minified JS, component structure, or proprietary assets into the client project. Recreate the visual language in the existing app and keep the client's brand palette.

## Ground-truth extraction workflow

1. Search for an official free sibling repository or license before attempting source acquisition.
2. If the user wants only the look/feel, use HTTrack or curl to capture the public HTML/CSS/chunk metadata into `/tmp` for analysis, not production reuse:
   ```bash
   mkdir -p /tmp/reference-mirror
   httrack 'https://example.invalid/dashboard' -O /tmp/reference-mirror -r2 -%P
   ```
3. The mirror may be shallow because of robots rules and Next.js runtime loading. Pull the CSS chunks listed by the HTML and inspect public computed styles in a browser.
4. Use browser evaluation as the source of truth for layout tokens: `getComputedStyle`, `getBoundingClientRect`, card widths/heights, sidebar width, font family, background, border radius, and shadow.
5. Record only design tokens and layout patterns. Reimplement them with the client's existing components/theme.
6. Verify the result at 1440/768/390 CSS px and check `document.documentElement.scrollWidth > innerWidth + 1`.

## Modernize visual tokens observed

- Plus Jakarta Sans typography.
- Blue-charcoal dark canvas; reference body computed to `rgb(42, 52, 71)` / `#2A3447`.
- Approximately 270px persistent sidebar.
- Compact 8px card radius.
- Soft dark card elevation rather than heavy borders.
- Blue welcome/hero card, colored KPI tiles, chart cards, and activity/timeline panels.
- Dense bento-like dashboard composition with useful content filling the fold.

## Integration rule

Adopt the reference's layout language, not its literal palette: preserve the client's brand accent (for Venary, amethyst) and adapt the reference's blue/teal/orange/pink accents to the client's semantic colors. Keep auth, API, MCP, and permission behavior unchanged during a visual pass.

## MUI v9 notes encountered

- Some icon filenames require variants such as `HelpOutlineOutlined`; verify the actual package filename when an import fails.
- MUI v9 `TextField` uses `slotProps.input` for input adornments; legacy `InputProps` typing may fail.
- Call feature gates such as `useMock()` once at the top of the component, never inline inside conditional JSX, so hook order remains valid.

<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Themes are complete design systems, and CSP is never the reason to weaken policy

This owner adds dashboard themes repeatedly and supplies standalone HTML components
to adopt. Two standing requirements:

**"We shouldn't be blocking anything, just making it optimal."** When a supplied
component trips the production CSP (`default-src 'self'`), the fix is to remove the
reason the policy matters — self-host the font, compile the CSS once, move inline
blocks to external files — never to relax the policy. Done properly the result is
faster than the original: a Tailwind CDN runtime JIT was replaced by 23KB of the
utilities actually used. Every substitution is a delivery detail; say explicitly
when component logic was untouched.

**"The actual template" means the template.** Styling your own class names with a
kit's colours is not installing the kit — the layout, spacing and component rules
never apply. Adopt the kit's own class names and structure, then map the console's
existing ids onto it. Likewise a "theme" that overrides half the base stylesheet is
a skin; measure the overlap before claiming otherwise.

- **A theme must style every component, enforced mechanically.** Generate the
  inventory from the markup and JS, diff against the sheet, and fail on a gap. A
  hand-written list missed 123 classes.
- **`[hidden] { display: none !important }` belongs in every theme.** Without it a
  component's own `display: grid` outranks the attribute, so every modal renders open
  on load and Close does nothing.
- **Apply the theme from a synchronous `<head>` script**, resolving `?theme=` →
  `localStorage` → a server-stamped `data-theme`; a deferred sheet flashes the wrong
  theme on every page load.
- **Measure what the CSP permits instead of assuming.** Inline `<style>`, `style=""`
  attributes and style attributes set via `innerHTML` are blocked under
  `style-src 'self'` — but `el.style.x = y` and `setAttribute('style', …)` **work**,
  because the CSSOM is not governed by that directive. Verify with a probe page behind
  the real header before concluding a component needs rewriting.
- **Adding a route is a startup risk.** An invalid axum path (two parameters in one
  segment) panics at router construction and the whole service returns 502, not a 404.
  After any route change require `is-active` plus a journal scan for `panic`.

Mechanics — theme completeness checker, Tailwind compilation, Google-font subset
fetching, and the CSP capability probe: `references/console-theming-and-csp-assets.md`.

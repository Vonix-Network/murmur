# Nexus UI sweep — where the old Venary look still hides

The rebrand is applied theme-layer-first, so surfaces that do not read theme
tokens keep their old look long after the theme file looks right. Work this
list top-down; each entry names the file that fixes it.

## Surfaces that carry their own hardcoded palette

Style rules scoped to `body.vx-stage` (in `public/css/vx/stage.css`) only reach
markup rendered inside the SPA. Anything with its own background or a raw hex
keeps the old colour regardless of `data-theme`, so sweep these explicitly:

- **Rail blocks.** `public/index.html`'s `#main-rail` contains a
  `section.vx-rail-block` **and** a `div.card.rail-card`. The `.rail-card`
  brings `.card`'s filled surface and border with it, so a rail shows a filled
  box even after `rail-list-row__icon`'s background is stripped. The home site's
  rail is plain text on the field — override to `background: transparent;
  border: 0; padding: 6px 0` for `#main-rail .card` / `.rail-card` on nexus.
  Rail content comes from the shell (`loadGlobalRail()` in
  `public/js/core/app.js` fills `[data-slot="live-worlds"]`), not from the feed
  page.
- **`public/landing/`** — the ported home export ships its own `--vn-*` token
  set. It renders correctly but is a second design system until rebuilt on the
  nexus tokens. This is the biggest remaining gap.
- **`public/css/base/tokens.css`** — the amethyst-purple base. Nexus overrides
  the variables it needs; the other theme files keep their own palettes, so a
  sub-page that reads a token nexus never redefines will still look Venary-era.

## Decorative motion to remove, not just theme

The owner rejects atmospheric animation outright, so these are deletions rather
than palette swaps:

- `ambient-mist.js` / `ambient-mist-host.js` and `/assets/smoke_puff.png` — the
  animated smoke canvas. Its mount was removed from `app.js`; a contract test
  asserts it stays out.
- The `<canvas id="bg-particles">` / `<canvas id="bg-webgl">` pair in
  `public/index.html`. Canvas count 0 is the assertion.
- The mist preferences UI in `public/pages/settings.html`
  (`mist-enabled`, `mist-custom`, `mist-swatches`).
- `auth-side__bg`, the `.auth-side::before/::after` orb animations, and the
  drifting conic mesh in `public/css/pages/auth.css`. The nexus auth grid
  replaced the whole full-bleed split; do not reintroduce a moving layer with it.

## Auth surfaces — the shape to match

The home site renders `/login` as an `auth-grid` inside the normal shell:
`nx-rail` label, left `auth-pitch` panel (eyebrow, title with one periwinkle
span, body, tick bullets), right `auth-card` (eyebrow + title + form). All four
fragments follow it. What must not return: `auth-side__bg`, `auth-form-wrap`,
`auth-tabs`.

Anything still open: the home export has a `/login/2fa` step the SPA does not
route, and the shell's auth fragments were rebuilt without porting the home
site's compiled Svelte auth components (they are build artifacts, so the layout
and copy are reproduced in the no-build SPA instead).

## Sweeping order that worked

1. `grep -rn 'venary\|amethyst\|#a78bfa\|#7c3aed' public/css public/pages public/js`
   to find palette leftovers, ignoring `public/landing/` and `references/`
   (both are separate lineages, not app surfaces).
2. Fix the shared layer first (`nexus.css`, then `vx/stage.css`), then each
   page fragment's own hardcoded values.
3. Re-run `tests/nexus-brand-contract.test.js` and
   `tests/network-stage-contract.test.js`, then `tests/probe-layout.js` and the
   screenshot probes — a palette sweep routinely breaks geometry.
4. Keep a running done/open list for the owner; he accumulates the defects he
   reports and expects them held, not rediscovered.

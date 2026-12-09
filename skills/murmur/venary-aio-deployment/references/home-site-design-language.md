# Vonix home site — design language ("Vonix Nexus")

Reference for porting or redesigning `vonix.network` into the Venary2 app.
Source: `/var/www/VonixNetworkHome-v13-work/dist/` (built Astro; ~47KB landing
HTML, its own `_astro/*.css`). Pull a text-only copy with rsync:

```bash
rsync -az --include='*/' --include='*.html' --include='*.css' --exclude='*' \
  root@<host>:/var/www/VonixNetworkHome-v13-work/dist/ ./home-ref/
```

## Route inventory (what the home project owns)

`/` landing · `/about` · `/ai` · `/donations` · `/legal` · `/support`
`/login`, `/login/2fa`, `/register`, `/forgot-password`, `/reset-password`
`/minecraft` + `/minecraft/{server,leaderboard,build-of-the-week,panel/*}`
(panel sub-pages: index, map, settings, rescue, homes, inventory, deaths)
`/account/link-minecraft` · `/social` (pointer to the app)

## Visual identity

Dark, editorial, **numbered-section** layout — not a conventional hero+cards
marketing page. Distinctive devices to preserve if porting faithfully:

- **Section indexing**: `WORLD / 01`, `WORLD / 02` … as structural labels.
  This is the device the app's server rotator reproduces; keep the stamp, the
  `NN of TT` counter and the oversized ghost number together or it stops
  reading as the Nexus plate.
- **Aphoristic section headers** in caps: "THE NETWORK IS A DOOR, NOT A FEED.",
  "Three doors / one identity", "PLAY · LINK · RETURN".
- **The three doors** framing: WORLD (live MC) / PEOPLE (social) / IDENTITY
  (profile) — the site's core IA metaphor. Reusable as the app's front-door IA.
- **Live pulse widget**: counts players across servers, with honest failure copy
  ("Live player counts unavailable") rather than fake numbers.
- **Three user-facing toggles**: Style (Colorway: Dark/Graphite), Motion
  (Cinematic/Still), and Ctrl-K search. Motion toggle pairs with
  `prefers-reduced-motion`.
- Brand wordmark renders as `VONIX` + `Nexus`.

## The auth pages carry the same grid

The home site's `/login`, `/register`, `/forgot-password` and `/reset-password`
are **not** standalone marketing screens — each renders an `auth-grid` inside
the normal Nexus shell: a periwinkle `nx-rail` label above (`Sign in`,
`Create account`, …), then a two-column grid of

- a **pitch panel** — eyebrow (`Welcome back`), a large two-tone headline whose
tail is periwinkle (`Pick up where *you left off.*`), a body line, and tick
bullets;
- a **form card** — a `SIGN IN`-style eyebrow, a title, then the fields.

Stacks to one column below ~920px with the form card first and the pitch panel
hidden. Reproduce this structure when building or restyling any auth surface in
the app; the app's own fragments are the canonical implementation
(`public/pages/auth-*.html` + `public/css/pages/auth.css`).

## Measured tokens (what the app's `nexus` theme is built from)

```
graphite #0b0d11 · surfaces #14181f / #1b2129 / #242b35
text #f3f5f8 / #aab2bd
accent #6e88e6 (periwinkle) · warm signal #d48970
branded violet gradient linear-gradient(135deg,#7c3aed,#a78bfa,#c084fc)
type Inter (display and body) / JetBrains Mono
background: restrained STATIC lighting — no animated haze layer
```

The older `--vn-*` variable table that used to live here was a different
colourway and is not authoritative. Do not re-introduce the purple
ambient/smoke canvas or its appearance controls — that first preview was
rejected explicitly.

## Contrast with the Venary app aesthetic

The app still carries the purple/amethyst token system (122 tokens, 12 themes;
`public/css/base/tokens.css`) as its base. The `nexus` theme overrides it and is
the default on the rebuilt tree, but the other eleven theme files keep their own
palettes — a surface styled only against `tokens.css` will read purple again.
Style new surfaces against the nexus tokens; touch the base sheet only when you
mean to change every theme.

## Port vs redesign

Porting faithfully is a multi-hour design + asset job (the page carries its own
CSS and imagery). Confirm which the user wants before starting; "redesign based
on X" usually means absorb the *feel*, not copy the markup.

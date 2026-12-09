# UI & visual concern (antislop-ui)

Depth for interfaces: color, layout, components, decoration, app/dashboard screens, motion. Every entry has the shape **Tell** (the pattern), **Why** (why it reads as slop), **Fix** (what to do instead), with the governing core rule. Implement UI features in source, never by patching CSS with a script (R-33).

## Visual & color

- **Generic blue-purple gradient** — blue-to-purple/cyan, purple-to-pink as the primary treatment, or a full-page colored glow. The most over-represented color treatment in training data; signals "no brand identity". Fix: pull the palette from `DESIGN.md` or the product's identity; keep a gradient only as a hierarchy function with the reason written (R-01). Same family: harsh or rainbow gradients, purple-and-black, neon or pastel palettes, blurred radial orbs behind the hero.
- **Excessive glassmorphism** — blur on navbar, cards, modals, sidebar at once. Blur removes texture and flattens hierarchy; when every surface is glass nothing is foreground. Fix: glass as accent, dose cap 1-2 elements (R-10).
- **Excessive border radius** — every element pill-shaped. Erases the visual language of "input" vs "card". Fix: a small set of radii applied deliberately (R-11).
- **Overly soft shadows** — every component carries a large shadow. When everything is elevated, elevation communicates nothing. Fix: shadow as elevation marker only, reason written (R-12).
- **Glow everywhere** — glow on cards, buttons, icons, badges, backgrounds, borders at once. An attention amplifier applied everywhere amplifies nothing. Fix: 1-2 elements max as focus accent (R-13).
- **Background grid** — grid squares, blueprint lines, graph paper, dot grids. A default way to feel "technical" without doing work. Fix: texture only when it supports identity, reason written (R-07). A real identity motif beats a stock grid.
- **Dark mode default for no reason** — dark because it "looks tech". Fix: theme from brand identity, product type, audience (R-21); no strong reason means build a working toggle.
- **Too many palette colors** — 5-7 colors with no design system. Fix: 2-3 core + 1 accent (R-29), one core being the neutral base.
- **Excessive accent color** — the accent on buttons, icons, badges, links, lines, backgrounds, glows at once. It stops being an accent. Fix: the accent at the key moment only; zero accents is sterile, everywhere is slop.
- **Sterile default** — flat white/near-white, thin grey borders, small radius, no texture, generic font, no identity. The "safe" result of over-filtering without direction. Fix: this is a direction problem; resolve the Design Read and raise the dials (R-37). Never fix it with more bans.

## Layout & components

- **Monotonous template layout** — hero, subtitle, 2 CTAs, screenshot, feature grid, testimonials, FAQ, CTA, footer, every time. Fix: structure from content needs (R-05, C-3); a product with no testimonials has no testimonials section; match the RHYTHM dial.
- **Copy-paste feature cards** — identical size, height, icon, layout, padding. Fix: variation reflecting content hierarchy, reason written (R-14); the flagship may be full-width, supporting features a list.
- **Bento grid** — mosaic of differently-sized cards filling a section. The default "app-like" layout of recent years. Fix: only when content genuinely has different sizes to show (R-05); if every cell is similar, a grid or list is more honest.
- **Uniform spacing** — identical padding/margin/gaps across every section; rhythm is a tool and one value removes it. Fix: whitespace as structure, varied with the RHYTHM dial.
- **"How It Works" always 3 steps** — round icon + 1/2/3 + short text. The real process is rarely a tidy three-step list. Fix: the shape the real workflow takes, including two or five steps (R-05).
- **"Trusted By" logo bar** — generic logos below the hero, a trust claim with no evidence. Fix: only real, verifiable logos (R-18, R-36, C-5); no customers means no bar.
- **"Most popular" pricing card** — middle tier always highlighted with a capsule badge, because the template does. Fix: highlight the tier that serves the product's goals and write why (R-31); no tier deserving emphasis means highlight none. Three columns is part of the same tell (R-05).
- **Demo without a product** — sells a product never shown working: no real demo, no Terms of Service, no Privacy Policy. Fix: show the real product, or say honestly it is not shipped (R-38, C-5); signups or payment require the legal pages.
- **4-column template footer** — Product / Company / Resources / Legal with no variation. Fix: structure around what the product actually links to; one useful column beats four half-empty ones.
- **Uniform section rhythm** — every section is centered title + subtitle + identical card grid. Fix: vary composition with the RHYTHM dial (R-05).

## Decorative elements

- **Generic AI icons** — sparkle, star, magic, lightning, diamond, cube, robot, AI orb as feature icons. Generic vocabulary of "AI product". Fix: relevant icons with the relevance written; no appropriate icon means none (R-04).
- **Lucide icons** — every icon from the same thin-stroke rounded library (or a clone). A single default library makes every AI site's icons identical. Fix: relevance first, then decide whether the library's weight and stroke suit the product (R-04).
- **Emoji as decoration** — emoji in copy, headings, badges, buttons (rocket in a headline, check beside every bullet). The loudest shorthand for "generated, not written". Fix: remove from UI text; if a concept needs a mark, a real relevant icon with the reason written, or nothing.
- **Small arrows on every button** — `→` / `↗` as pure decoration. The arrow becomes a pattern, not a signal. Fix: keep for the action that benefits from a direction cue, proportional size, purpose written (R-08).
- **Colored left stripe** — thin colored vertical bar on card/row/header edges. Adds color without meaning. Fix: it must carry information (active, warning, new) or go (R-01, R-31).
- **AI capsule badges** — pill + thin border + glow + small dot + uppercase + "AI Powered"/"Beta"/"New". A self-referential badge. Fix: badges only when functionally needed, need written, never the full combination (R-09).
- **Eyebrow badge above the headline** — small pill above the H1, often with a dot and thin border, holding a category label the headline already says. It duplicates the headline and lands in the same spot on every generated page. Fix: cut it and let the headline work; fold real information into the headline or subheadline (R-09, R-31).
- **Decorative status dot** — small colored dot beside a heading, eyebrow, nav item, or label, usually glowing and pulsing on a loop, marking nothing. Fix: a dot must mark a real state; if it does, keep one, drop the glow and the endless pulse (R-19); if it marks nothing, remove it (R-31).
- **Generic AI typography** — large monospace headings, uppercase with extreme letter-spacing. Fix: typeface from brand character, reason written (R-06). Default roster to be suspicious of: Inter, Geist, Space Grotesk (sans); Geist Mono, JetBrains Mono, Fira Code (mono). None are banned; each is valid with a brand reason.
- **Fake terminal window** — styled terminal with traffic-light dots and typed commands as hero or feature visual. The generic "developer tool" costume. Fix: a real working screenshot if it genuinely is a terminal, otherwise the actual product UI (R-06, C-5).
- **Illustrations with no connection** — Undraw, Storyset, 3D blobs. Fix: direct product connection written down, else real screenshots or none (R-22).

## Structural & flow

- **Dead navigation** — navbar links to pages or sections that do not exist. Fix: every nav item has a real destination; unbuilt features are omitted or clearly labeled (R-24).
- **Non-functional controls** — buttons do nothing, dropdowns will not open, forms cannot submit. The difference between a mockup and a product. Fix: real behavior or remove; otherwise `// TODO` plus a visible "Coming soon" label (R-26).
- **Sections that fill a template** — a section exists because every AI landing page has one. Fix: every section earns its place from the content (C-3); fewer purposeful sections beat all the defaults.

## App & dashboard (the signed-in equivalents)

The patterns above are landing-page shapes; these are what an agent reaches for on a dashboard, admin panel, or any signed-in view. Same rules, new shape.

- **Default dashboard shell** — left sidebar, top bar, four stat cards, a chart, a table, chosen before anyone asked what the screen is for. Fix: name the screen's job and the one decision the user makes there, then build hierarchy around it (C-3, R-20); if the job is "spot the failing job and retry it", the failing jobs are the page and the stat row is a footnote.
- **Stat cards with invented numbers** — four cards reading 12,483 / 94.2% / $48.2K / 1,204 with green "+12% this week" deltas. The numbers are decoration and the deltas are a trend claim with no series. Fix: real numbers or none (R-17, R-38); a delta only when the comparison period is real and named; prototype values labeled as placeholder.
- **Filler activity feed** — "Sarah Chen updated a document, 2 hours ago" with rotating names and avatars. Invented people, invented events. Fix: real events or no feed (R-18, R-38); an honest empty state tells the user what to do first (R-27).
- **Charts without a question** — a line or donut placed because the space looked bare, generic title, no actionable axis. A chart is an answer; without the question it is texture. Fix: write the question before drawing it and put it in the title ("Failed jobs per hour, last 24h"); if a sentence answers it better, write the sentence (C-3). Chart segments need 3:1 contrast against neighbours (R-25).
- **Generic table columns** — Name, Status, Date, Actions whatever the rows are, three-dot menu on every row. Columns from the component, not the data. Fix: columns from the decision the user makes here, deciding field early; row actions that exist only (R-26).
- **Filler data in fields and columns** — `John Doe`, `johndoe@example.com`, "Let's build something", phone numbers belonging to nobody. Fabricated content disguised as real, the strongest tell of generation. Fix: leave empty, or honest placeholders (`Your Name`, `email@example.com`, `Drop your message here...`, `[REAL DATA]`) (R-23, R-38); generic filler copy is buzzword slop (R-16).
- **Placeholder empty and loading states** — "No data available" with an illustration, a bare spinner, or a skeleton mimicking a layout real data never fills. Technically present, informs nothing. Fix: empty state says why it is empty and the one action that fills it; loading says what it loads; error says what failed and what to do next (R-27). First run, filtered-to-nothing, and permission denied are different screens.

## Motion

- **Endless pulses and loops** — elements pulsing, bouncing, floating forever with no trigger. Perpetual motion is noise. Fix: motion with a clear UX purpose written down (R-19); if MOTION is 1, an endless loop is a FAIL against the declared dial.
- **Template animations stacked** — every element using Fade Up + Fade In + Floating + Scale + Bounce at once. Motion becomes wallpaper. Fix: choreograph to the MOTION dial; not everything moves; claimed "cinematic" pages must actually move.

## UI skill checklist (run alongside the Delivery Gate, all must be yes)

- Palette derived from `DESIGN.md` or a written brand identity, not the default gradient set? (R-01, R-29)
- Accent used at the key moment only? (core Part 3)
- Copy free of decorative emoji in headings, bullets, buttons? (R-04)
- Section compositions vary per the declared RHYTHM dial instead of repeating one template? (R-05)
- Layout free of default AI shapes: bento mosaic, fake terminal, three pricing columns, meaningless left-edge stripes? (R-05, R-01)
- Space above the H1 clear of a pill badge holding a label the headline already says? (R-09)
- Every navigation item and interactive element has a real destination or behavior, or a visible "Coming soon" label? (R-24, R-26)
- Motion follows the declared MOTION dial with a written purpose and no endless loops? (R-19)
- Glass, glow, shadow, radius within their dose caps, not page-wide defaults? (R-10, R-11, R-12, R-13)
- Every colored dot and status light marking a real state, with no decorative glow or endless pulse? (R-13, R-19, R-31)
- On an app screen, layout built around the decision the user makes there, not the sidebar + stat row + chart + table default? (C-3, R-20)
- Every number, delta, feed entry, and table row real or a labelled placeholder? (R-17, R-18, R-38)
- Empty fields and cells empty or honest placeholders, not fake-looking data? (R-23, R-38)
- Empty, loading, and error states naming cause and next action instead of "No data"? (R-27)
- Page holds up at every breakpoint, theme, and state, and passes keyboard-only use? (R-03, R-34, C-4)

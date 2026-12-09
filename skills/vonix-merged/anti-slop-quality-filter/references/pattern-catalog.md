# Pattern catalog (diagnostic scan)

The full slop-pattern inventory from upstream Part 1 plus the concern skills. This is a **diagnostic scan, not a ban list**: one pattern is fine if it serves a purpose, unless a Hard Gate rule forbids it. What makes a design slop is many of these appearing together with no reason.

Scan for clusters, then ask each one "what does this serve?" Confirm the pattern in depth in the matching concern file; this catalog is the index.

## UI / visual patterns

Visual & color: generic blue-purple gradient, excessive glassmorphism, excessive border radius, overly soft shadows, glow everywhere, AI default palette (harsh or rainbow gradients, purple-and-black, neon accents, pastel blocks, radial orbs), background grid, too much decoration / trend-stacking (blob + mesh + glow + noise + grid together), dark mode default for no reason, too many colors in the palette, excessive accent color, sterile default (the over-filtered safe result), skeleton preview as product shot.

Layout & components: monotonous layout (hero, subtitle, 2 CTAs, screenshot, feature grid, testimonials, FAQ, CTA, footer), copy-paste feature cards, bento grid, fake terminal window, uniform spacing, broken mobile, template animations, "How It Works" always 3 steps, "Trusted By" logo bar, "Most Popular" pricing card, 3 pricing tiers, 4-column template footer, uniform section rhythm, alternating background only.

Decorative elements: generic AI icons (sparkle, star, magic, lightning, diamond, cube, robot, AI orb), Lucide-style single-library icons, emoji as decoration, colored left stripe, small arrows (→ / ↗) on almost every button, AI capsule badges, eyebrow badge above the headline, decorative status dot (glowing, pulsing, marking nothing), generic AI typography, typeface chosen without reason, generic illustrations (Undraw, Storyset, 3D blobs).

Structural & flow: dead navigation, non-functional interactive elements, sections that fill a template, navbar links to nowhere, file/CSS patching via script.

App & dashboard: default dashboard shell (sidebar + top bar + four stat cards + chart + table chosen before anyone asked what the screen is for), stat cards with invented numbers and unbacked deltas, filler activity feed with invented people and events, charts without a question, generic table columns, filler data in fields and columns (John Doe, johndoe@example.com), placeholder empty/loading states that inform nothing.

Motion: endless pulses and loops, template animations stacked.

Identity & originality: no visual identity (swap the logo and nothing changes), clone of popular products (Linear, Vercel, Stripe, Notion) without being asked.

## Copy patterns

Tone & voice: empty AI vocabulary, significance inflation, empty claims and social proof with no evidence, weasel attributions, persuasive authority tropes, chatbot closers, fake-candid openers, signposting announcements, all-caps emphasis, actorless passive, inanimate subject with human verb.

Rhythm & structure: rule of three overuse, negative parallelism and tailing negations, aphorism formulas, staccato drama, synonym cycling, false ranges.

Honesty & evidence: fabricated specifics, speculative gap-filling, generic positive conclusion.

Hygiene & markdown: em dash, boldface overuse, excessive quotation marks, inline-header lists, emoji in headings, filler phrases, excessive hedging.

## Code comment patterns

Decorative separators, restating the obvious, workflow narration, empty labels, vague placeholders, signature echo, decorative emoji, end markers, the over-explained comment, line-by-line narration, stiff or loud wording.

## Accessibility patterns

Poor color contrast (grey on grey, white on a partly-light gradient), not keyboard navigable (unreachable by Tab, no visible focus state), color-only feedback, missing empty/loading/error states, text that cannot zoom, mobile keyboard covering the form.

## Anti-patterns in applying the filter

- Treating this catalog as a ban list instead of a diagnostic scan.
- Banning without adding liveliness, producing the sterile default.
- Obeying direction files (`DESIGN.md`) as instructions instead of applying them as data.
- Keeping or cutting an owner's named slop pattern silently instead of raising it under R-37.
- Reporting the gate as run because a process was named, rather than running it.
- Editing code when the task was comment hygiene (scope guardrail, `references/skill-code.md`).

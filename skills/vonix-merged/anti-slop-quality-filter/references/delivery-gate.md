# Delivery Gate (mandatory, run before delivering)

Output its status with the deliverable as a **PASS/FAIL report**: one line per item, and every PASS backed by concrete evidence. Example lines from the source: "R-26 PASS: every button has a real `href` or `onClick`; no dead controls", "R-35 PASS: ran the build and clicked every control: Signup -> /signup, empty form -> validation, mobile menu -> opens, no console errors".

If any item is FAIL (Block 1, 2, 4) or any answer is "no" (Block 3), **do not deliver**: fix it first, then re-run. A report containing a FAIL must never be shipped. This gate cannot be delegated or replaced by another workflow's own wrap-up; a deliverable handed over without it is unfinished, not approved.

## Block 1: Hard Gate (absolute) — every answer must be NO

- Em dash (`—`) anywhere in the text, outside the R-02 carve-out and any voice sample the owner approved under R-37? (R-02)
- Horizontal overflow, text escaping its container, or broken layout on mobile? (R-03)
- Statistics without a real source (10K+ Users, 99.9% Uptime)? (R-17)
- Fictional testimonials (AI avatars, random names or job titles)? (R-18)
- Visual assets (logo, avatar/profile photo, statistics, testimonials, navigation structure) created without explicit instructions or confirmation, and without an honest placeholder? (R-23)
- Navbar links pointing to sections or pages that do not exist? (R-24)
- Text with contrast below WCAG AA (4.5:1 normal, 3:1 large)? (R-25)
- Buttons, dropdowns, or forms that do nothing, with no real behavior and no `// TODO` + visible label? (R-26)
- UI lacking an empty, loading, or error state? (R-27)
- FAQ containing generic questions not relevant to the product? (R-28)
- UI not navigable by keyboard (Tab, Enter, Escape), or no visible focus state? (R-32)
- Any feature added by patching source/CSS with an external script instead of writing it in source? (R-33)
- A theme toggle where one mode (light or dark) breaks styles, fonts, or layout? (R-34)
- App delivered without being run or built, or without a recorded click-through of every interactive element? (R-35)
- Fabricated security, compliance, performance, or customer claims? (R-36)
- Design built without direction and not labeled *"draft without direction"* with honest default dials ENERGY 1 / RHYTHM 1 / MOTION 1? (R-37)
- Realistically-styled content that was fabricated (testimonials, features, statistics, ghost links, fictional team) without a real source? (R-38)

## Block 2: Purpose-Gate — FAIL if a technique appears as a default without purpose, or the reason is not written down

- Gradients/glows as a default with no stated hierarchy or brand purpose? (R-01)
- Generic icons (sparkle, star, magic, lightning, diamond, robot, orb), an icon set picked for its library look (Lucide-style), or icons irrelevant to their content with no written relevance? (R-04)
- Large monospace font, uppercase label with wide tracking, or a typeface chosen without a written brand-character reason? (R-06)
- Background grid, blueprint, graph paper, or dot pattern without a written visual-identity purpose? (R-07)
- Arrows (`→` / `↗`) on almost every button purely as decoration, with no written purpose? (R-08)
- Capsule badges ("AI Powered", "Beta", "New", "Secure", "Fast") with no real function, the full capsule + thin border + glow + uppercase combination, or a pill above the H1 holding a label the headline already says? (R-09)
- Glassmorphism on more than 1-2 elements simultaneously (navbar + card + modal + sidebar)? (R-10)
- Large shadow on every component with no written elevation reason, making the page float? (R-12)
- Glow on cards, buttons, badges, icons, backgrounds, and borders simultaneously? (R-13)
- All feature cards identical in size, icon, padding, layout, with no written hierarchy reason? (R-14)
- All elements using template animations simultaneously (Fade Up + Floating + Scale + Bounce) without a written UX purpose, or motion contradicting the declared MOTION dial? (R-19)
- Generic illustrations (Undraw, Storyset, 3D blob) with no written product connection? (R-22)

## Block 3: Liveliness — every answer must be YES

- Dials set and explicit (ENERGY / RHYTHM / MOTION declared)?
- Output consistent with the claimed dials? (RHYTHM 3 but uniform sections = FAIL)
- At least one clear focal point per screen?
- Whitespace structural (separating and setting rhythm), not leftover?
- One deliberate accent (not zero, not everywhere)?
- An identity motif (one specific, repeated pattern, gesture, or typographic voice)?
- A Design Read declared before generation?

## Block 4: Craftsmanship & Quality Locks — every answer must be NO

- C-1: any visual or copy decision whose only justification is "it's the AI default"?
- C-2: any interactive element that does nothing, with no clear label?
- C-3: any section existing only to fill an AI template, not to serve the product's content?
- C-4: does the UI break in any state, theme, breakpoint, or without a mouse?
- C-5: any testimonial, statistic, or claim fabricated?
- Layout following an AI template (generic Hero+cards, "How It Works" always 3 steps, "Trusted By" logo bar, bento mosaic, fake terminal window, 3 pricing columns, 4-column footer with no variation, uniform section rhythm), or section rhythm contradicting the declared RHYTHM dial? (R-05)
- All elements (buttons, cards, inputs, badges) pill-shaped with no radius variation? (R-11)
- CTAs still generic (Get Started, Learn More, Try Now, Explore, Discover)? (R-15)
- Any AI marketing buzzwords (AI Powered, Seamless, Revolutionary, Cutting Edge, etc.)? (R-16)
- Does the design still feel generic if the logo and product name are swapped? (R-20)
- Dark mode forced as a default without a branding/user reason, or a required light/dark toggle deferred with an excuse? (R-21)
- Palette exceeding 2-3 core colors + 1 accent without a clear design system? (R-29)
- Overall design looking like a clone of another popular product (Linear, Vercel, Stripe, Notion)? (R-30)
- Any major visual decision (color, layout, typography, spacing, cards, illustration) whose reason cannot be written in one line? (R-31)

## Per-concern supplements

Run the relevant checklist alongside the core gate: UI checklist (`references/skill-ui.md`), Copywriting checklist (`references/skill-copywriting.md`), Human checklist (`references/skill-human.md`), Layoutmobile checklist (`references/skill-layoutmobile.md`), Code Comment checklist (`references/skill-code.md`).

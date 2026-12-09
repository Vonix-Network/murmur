# Customer-facing product roadmap pattern

Use this pattern when converting internal plans into a public SaaS roadmap.

## Separate internal and public roadmaps

- Internal roadmap: infrastructure, vendors, prices, purchasing assumptions, security-sensitive implementation details, and operational thresholds.
- Public roadmap: customer outcomes, current availability, active work, prioritized direction, and discovery-stage ideas.
- Never expose internal procurement or security context merely because an internal `ROADMAP.md` exists.

## Honest status taxonomy

Use four explicit states:

1. **Available now** — verified customer-path behavior, not merely source code or an inactive feature flag.
2. **In progress** — active work whose scope may change during testing.
3. **Planned next** — prioritized direction without a promised date.
4. **Exploring** — discovery-stage ideas, explicitly not commitments.

Avoid dates unless the owner approved a real delivery commitment. Mark gated capabilities honestly and explain the gate in customer language.

## Navigation contract

A roadmap is not complete as an orphan route:

- Add it to the shared desktop and mobile marketing navigation.
- Add it to the shared footer.
- Link roadmap → pricing/docs/signup where appropriate.
- Link pricing → roadmap contextually.
- If a pricing page bypasses shared chrome, fix it to use the shared navigation/footer rather than adding only a fragile back link.

## Implementation shape

For a static first version, keep approved roadmap copy source-controlled. This avoids inventing an admin CMS or API. A future read-only content endpoint can use:

```text
id, title, summary, status, category, customer_visible, updated_at, detail_url
```

Never serialize internal tickets, findings, provider details, or unannounced commercial plans into a public endpoint.

## Verification

1. Typecheck and production build with production mock mode disabled.
2. Confirm roadmap and pricing routes return HTTP 200.
3. Verify desktop and mobile navigation expose both routes.
4. Inspect desktop and 390px screenshots after animations settle.
5. Check page-level horizontal overflow and touch targets.
6. Verify pricing has coherent return/navigation paths.
7. Diff-check and commit only scoped files in a dirty tree.

### Reveal-animation screenshot pitfall

Headless screenshots taken immediately can capture CSS/IntersectionObserver reveal elements in their hidden initial state, making a complete page appear blank. Do not redesign from that false signal. Cross-check DOM geometry/content, then capture again with a short virtual-time budget (for Chromium, e.g. `--virtual-time-budget=3000`) or otherwise wait for the reveal animation to settle. Treat settled screenshots plus DOM measurements as ground truth.

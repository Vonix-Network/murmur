# Owner visual correction and successor workflow

Use this reference when a preview candidate passed automated gates but the owner reports that the rendered composition is visibly wrong.

## Why this exists

Automated tests can prove route wiring, absence of page overflow, and non-overlap while still missing a poor visual hierarchy: controls can be technically outside a rectangle yet read as embedded in a card ring, or a navigation container can be one `nowrap` flex row while the surrounding app bar wraps in an unintended way. A direct owner screenshot/finding is therefore a material UI defect signal, not a cosmetic comment to defer after deployment.

## Reproduction and finding log

Before editing source:

- Reopen the exact live URL and route/state from the owner report.
- Reproduce the rendered state at the reported viewport and at representative desktop/tablet/mobile widths.
- If an arrival/launcher overlay exists, explicitly transition into the target state before measuring geometry. Do not measure retained inert/hidden arrival nodes as if they were visible world content.
- Save screenshots and record selectors/labels, bounding rectangles, computed layout properties, overflow state, and the desired visual relationship.
- Separate the observed defect from hypotheses about its cause.

A compact finding record should answer:

```text
STATE=<route/hash or user state>
VIEWPORT=<width>x<height>
OBSERVED=<what the owner can see>
MEASURED=<rectangles, row count, overlap, clipping, overflow>
DESIRED=<intended hierarchy/relationship>
SCOPE=<allowed UI/design/test paths>
```

## Console top-bar checks

Treat the top bar as named regions rather than one generic flex container:

- brand/presence regions must not intersect the destination rail;
- destination links must have one computed row and `flex-wrap: nowrap`;
- narrow screens may expose horizontal scrolling inside the rail, but must not create document/page overflow;
- a deliberate compact mobile app-bar tier must be distinguished from accidental wrapped destination items;
- the last destination must be reachable by pointer/touch after rail scrolling;
- check focus outlines and accessible purpose labels after visual compaction.

Measure the rail after the target state is active and record both its viewport rectangle and its content/scroll width. Do not fail a candidate solely because the rail content is wider than its narrow viewport when the rail is intentionally scrollable and the page itself has no overflow.

## Rotator/control checks

Compute the union of all landmark/card rectangles and compare the previous/next control rectangles with:

- the card union;
- the sight plaque or selected-card panel;
- the primary CTA;
- the mobile touch/controller deck.

At wide widths, prefer controls outside the card union or clearly framing its sides. At narrow widths, lateral flanking is acceptable if controls remain reachable and all protected-element overlap tests are false. Also inspect the screenshot: a mathematically clear control can still be visually ambiguous if its spacing, contrast, or alignment makes it look like part of the card ring.

## Successor and acceptance boundary

If the owner finding is material:

1. Keep the current accepted/deployed release active and rollback-safe.
2. Branch/copy from the accepted predecessor commit, not from an unreviewed dirty tree.
3. Limit the successor to the owner-confirmed UI/design/test scope.
4. Run deterministic tests, build, diff checks, entered-state browser geometry, route interactions, reduced-motion, focus/accessibility, and network-boundary checks.
5. Capture candidate-bound screenshots at the target matrix.
6. Pin the successor with canonical JSON/hash rules and obtain one fresh independent read-only verifier.
7. Record Hermes acceptance separately from owner effect authority and deployment.

Never reuse the predecessor acceptance merely because the successor is “just CSS,” and never edit the active release in place to make a screenshot look better.

## Deployment closeout reminders

For an authorized preview overlay, preserve the prior release, overlay only the pinned generated files, verify unchanged-file parity and webserver-user readability, atomically switch the pointer, and restart only the named preview service. If an activation wrapper exits nonzero after the pointer changed, classify the effect as unknown until a bounded read-only reconciliation confirms pointer, PID/cwd, listener, origin marker, public fingerprinted assets, and browser behavior. Do not blindly rerun the restart.

Cloudflare may transform public HTML or inject inherited telemetry/challenge resources. Compare candidate identity with stable markers and fingerprinted asset hashes rather than raw public HTML bytes alone; report the edge transformation as a residual.

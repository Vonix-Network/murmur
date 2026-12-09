# Visual composition review for console and radial UIs

Use this reference when a console shell, carousel, rotator, radial menu, or HUD-heavy interface passes ordinary browser tests but still looks crowded or wrong in a screenshot.

## 1. Enter the real visual state first

A fresh page may begin in an arrival/loading chamber. Do not measure the world scene from a fresh `#world` URL or assume a hidden route has rendered the intended composition.

1. Open the base origin.
2. Wait for the app mount and initial media/state transition.
3. If the arrival stage is visible, activate its real skip/enter control.
4. Wait for the intended scene and confirm the visible scene marker (`#world`, a route-specific heading, or an equivalent state attribute).
5. Exercise representative route changes before collecting geometry.

Record the final route/state with the evidence; state-aware automation is part of the visual proof.

## 2. Review the composition at fixed viewports

At minimum use:

- `1440x900` — desktop hierarchy;
- `1024x768` — compact desktop/tablet transition;
- `768x1024` — portrait tablet;
- `430x932` and `390x844` — narrow mobile and touch-safe layout.

Capture screenshots after the intended state is visible. If vision is available, inspect the screenshots directly. If vision is unavailable, use computed styles, bounding rectangles, row detection, and accessibility structure, but label that as geometry-assisted review rather than claiming a complete visual pass.

## 3. Measure the composition, not only the viewport edges

For a typical console shell, collect rectangles for:

```text
.brand
.presence
.route-compass
.route-compass .compass-link
.world-ring
.world-ring .landmark
.rotor-controls
.world-console
.sight-plaque
.enter-sighted
.hud
.sys-launch
```

Useful checks:

- Route row count: collect the distinct `top` values of visible compass links. A route rail specified as one line fails if it produces two or more rows, even when `scrollWidth === innerWidth`.
- Top-band collisions: test intersections among brand, route rail, and presence capsule; also compare their visual separation and z-index.
- Focal composition: compare the rotator/card-ring bounds with the primary CTA, plaque, and hero artwork. Side controls should be outside the outer ring at desktop/tablet widths; controls below the ring are suspect when they visually compete with the hero.
- Occlusion: test rectangle intersections, not just page overflow. A fixed HUD or control row can cover a card or CTA without increasing `scrollWidth`.
- Focus: keyboard-focus each route/control and verify its focus ring is visible inside the viewport and not hidden under another layer.
- Reduced motion: rerun with `prefers-reduced-motion: reduce`; confirm the layout remains stable and only motion behavior changes.
- Network boundary: capture external requests separately; a visual polish candidate must not silently introduce live API or telemetry behavior.

## 4. Interpret failures correctly

- `clippedInteractive=[]` means controls fit within the viewport. It does not mean the composition has good hierarchy.
- `pageOverflow=false` means the document fits. It does not mean controls, cards, or headings are not overlapping.
- A passing browser matrix can still miss a wrapped navigation rail if it checks only overflow and link reachability.
- A worker screenshot claim is not acceptance. Parent Hermes must read the actual screenshot/audit and rerun the checks against the frozen candidate.
- An owner-provided screenshot showing a broken hierarchy supersedes a previous “looks good” assumption. Preserve the prior evidence, create a successor candidate, and require fresh visual and deterministic gates.

## 5. Evidence record

For each viewport, retain:

```json
{
  "viewport": "1440x900",
  "state": "world",
  "screenshot": "/absolute/path/to/candidate-screenshot.png",
  "route_row_count": 1,
  "top_band_intersections": [],
  "rotator_control_relationship": "outside-ring-side-framed",
  "focal_occlusions": [],
  "page_overflow": false,
  "focus_visible": true,
  "reduced_motion_checked": true,
  "external_requests": []
}
```

A final report must distinguish:

- visual review performed versus geometry-only review;
- inherited desktop residuals versus candidate-introduced defects;
- static candidate acceptance versus deployment/effect authority.

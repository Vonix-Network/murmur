/**
 * Layout-precision probe — paste into `browser_console(expression=...)`.
 *
 * USE WHEN: you need to verify centering, alignment, gaps, edge-flushness,
 * or any other pixel-precision layout claim. DOM math is authoritative;
 * browser_vision is unreliable for these.
 *
 * USAGE — minimal:
 *   browser_console(expression: "(<paste this whole IIFE, edit SELECTORS>)()")
 *
 * Edit the SELECTORS array at the top to whatever you need to measure.
 * Returns a JSON-serializable object with viewport bounds, per-selector
 * bounding rects, and computed gaps + centering verdicts.
 */
((selectors) => {
  const SELECTORS = selectors || [
    // EDIT THESE — example: a 3-zone header
    { name: 'left',   sel: '.vn-hud-zone-left'   },
    { name: 'center', sel: '.vn-hud-nav'         },
    { name: 'right',  sel: '.vn-hud-zone-right'  },
  ];

  // clientWidth = what users actually see (excludes scrollbar gutter).
  // innerWidth  = raw viewport (includes scrollbar gutter; headless lies here).
  const vpClient = document.documentElement.clientWidth;
  const vpInner  = window.innerWidth;
  const scrollbarGutter = vpInner - vpClient;

  const measure = (s) => {
    const el = document.querySelector(s.sel);
    if (!el) return { ...s, found: false };
    const r = el.getBoundingClientRect();
    return {
      ...s,
      found: true,
      left: Math.round(r.left),
      right: Math.round(r.right),
      width: Math.round(r.width),
      center: Math.round((r.left + r.right) / 2),
    };
  };

  const zones = SELECTORS.map(measure);
  const byName = Object.fromEntries(zones.map(z => [z.name, z]));

  // Common derived metrics for a left/center/right HUD pattern.
  const derived = {};
  if (byName.left && byName.center && byName.right && byName.left.found) {
    derived.gapLeftOfCenter  = byName.center.left  - byName.left.right;
    derived.gapRightOfCenter = byName.right.left   - byName.center.right;
    derived.gapAsymmetry     = derived.gapLeftOfCenter - derived.gapRightOfCenter;
    derived.centerOffsetFromViewport = byName.center.center - Math.round(vpClient / 2);
    derived.leftEdgeInset    = byName.left.left;
    derived.rightEdgeInset   = vpClient - byName.right.right;
    derived.edgeInsetAsymmetry = derived.leftEdgeInset - derived.rightEdgeInset;

    derived.verdict_geometric_centered =
      Math.abs(derived.centerOffsetFromViewport) <= 1
        ? 'YES — center element sits at viewport midpoint'
        : `NO — center element is ${derived.centerOffsetFromViewport}px off viewport midpoint`;
    derived.verdict_optical_centered =
      Math.abs(derived.gapAsymmetry) <= 2
        ? 'YES — equal breathing room between left and right cluster edges'
        : `NO — gap-left=${derived.gapLeftOfCenter}px vs gap-right=${derived.gapRightOfCenter}px (Δ ${derived.gapAsymmetry}px)`;
    derived.verdict_edges_flush =
      derived.edgeInsetAsymmetry === 0 || Math.abs(derived.edgeInsetAsymmetry) <= 1
        ? `YES — both clusters ${derived.leftEdgeInset}px from viewport edges`
        : `NO — left inset=${derived.leftEdgeInset}px, right inset=${derived.rightEdgeInset}px`;
  }

  return {
    viewport: { clientWidth: vpClient, innerWidth: vpInner, scrollbarGutter, center: vpClient / 2 },
    zones,
    derived,
    note: scrollbarGutter > 0
      ? `Headless scrollbar gutter is ${scrollbarGutter}px — clientWidth is what real users with overlay scrollbars see; innerWidth is what raw window APIs report.`
      : 'No scrollbar gutter detected.',
  };
})()

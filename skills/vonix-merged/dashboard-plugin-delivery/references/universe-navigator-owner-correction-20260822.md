# Owner-corrected Universe Navigator delivery

## Trigger
Use this reference when an owner says a Hermes/OroBoard dashboard feels too flat, too SaaS-like, or too much like a command deck and explicitly asks for a game-like Universe Navigator.

## Reusable correction

Treat the feedback as a material visual requirement, not a copy tweak. Create a successor candidate from the exact prior candidate and preserve the prior preview as rollback. Make the validated spatial navigator the default visual center, with Board/admin modes still reachable as secondary surfaces.

The target interaction language is piloting through a real topology:

- atmospheric depth and non-coplanar sector/district shells;
- deterministic orbital layers tied to real node kinds;
- selected-system framing and focus/zoom/fly-to/fit controls;
- a minimap and legend that project only validated nodes/relations;
- compact navigation HUD derived only from snapshot counts/state;
- explicit void/unavailable states with disabled navigation controls when the snapshot is unavailable, invalid, empty, or `no_roots`.

Do not satisfy “gaming” with neon wallpaper, fake missions, fabricated agents, invented coordinates, fake activity pulses, or a decorative force-directed graph. Decorative background stars must be visually and semantically distinct from real topology objects, non-pickable, and never presented as Hermes activity.

## Candidate and review gates

1. Pin the successor against the exact prior candidate; recompute the complete tree digest after every material change.
2. Keep the worker scope to dashboard assets/tests unless a new backend/data contract is separately classified and pinned.
3. Require deterministic layout checks, closed-schema validation, no-roots/unavailable tests, shared 2D/list/inspector selection tests, reduced-motion/forced-colors checks, source/dist twins, and production-purity scans.
4. Use a fresh independent read-only review against the successor. No blocker/major advisory verdict is still not Hermes acceptance when real browser/GPU evidence is unavailable.
5. If the owner authorizes a review preview, stage only the exact runtime assets, snapshot the prior live plugin tree, reload only the dashboard service, and read back the plugin registry, served asset hashes, plugin API auth boundary, and loopback route. Record `PREVIEW_ACTIVE_UNACCEPTED` when visual browser QA is absent.
6. Keep the prior preview backup until owner review completes; report the exact rollback root and do not touch the gateway, public DNS, publication, credentials, or unrelated plugins.

## Live local read-back

- Dashboard plugin registry: `GET /api/dashboard/plugins` should report the enabled user plugin and current manifest copy.
- Browser assets: `GET /dashboard-plugins/<name>/dist/index.js` and `/dist/style.css`; compare served SHA-256 bytes to the exact candidate. This route is intentionally unauthenticated for browser loading but remains gated by enabled plugin state.
- Plugin API: first fetch the SPA HTML and extract the ephemeral `__HERMES_SESSION_TOKEN__` in memory; never print or persist it. Probe the plugin API without the `X-Hermes-Session-Token` header (expect `401`), then with the header (expect the closed schema `200`).
- Service readiness: read the dashboard unit state/PID and loopback `/oroboard` HTTP status. HTTP 200 alone is not visual acceptance.

## Known residuals to check

- Responsive CSS based only on viewport breakpoints can fail when the dashboard host column changes without a window resize; use `ResizeObserver` or equivalent container-aware sizing for canvas/layout where appropriate.
- Unavailable relation state should be visibly dashed, attenuated, or otherwise distinct in the primary 3D renderer, not only in 2D/inspector views.
- Keep collector/validator enum drift out of a UI-only candidate unless the data-contract repair is separately pinned; report it as a pre-existing residual when current data does not trigger it.
- A missing browser/GPU session is evidence-blocked, not evidence of a visual pass or a reason to invent screenshots.

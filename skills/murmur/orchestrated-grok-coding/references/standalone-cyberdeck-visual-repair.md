# Standalone cyberdeck visual-repair loop

Use this reference when a Grok-built standalone operator UI passes static tests but has been visually rejected or needs responsive correction.

## Why this matters

A worker's exit code, browser test summary, or screenshot claim is not visual acceptance. A polished desktop render can still conceal mobile clipping, ambiguous controls, contradictory evidence wording, or an interface that remains a dashboard skin instead of the requested standalone product.

## Parent-owned loop

1. Freeze the current candidate identity before repair. Compute a deterministic source manifest that includes source, tests, configuration, package metadata, and untracked acceptance-relevant files, while excluding dependencies, browser binaries, generated output, and caches. Record its digest.
2. Inspect real rendered screenshots with a visual reviewer at desktop and 390px mobile. Use the DOM/browser records for overflow and console state, but treat visual output as a separate required gate.
3. Record concrete defects, not aesthetic impressions alone. Typical defects include:
   - a clipped or ellipsized mobile navigation item;
   - icon-only controls that are technically accessible but visually ambiguous;
   - compact inspection links below a practical mobile hit area;
   - evidence text that conflates mission-scoped evidence with separate pending records;
   - local fixture/API readiness worded as live Hermes health;
   - topology or relations presented as completed activity without timestamps/provenance;
   - a cyberpunk palette wrapped around the old dashboard information architecture.
4. For a material repair, issue a successor pin. Do not edit acceptance-relevant files in place while treating the previous pin or gates as current. Resume the same implementation lineage for coherent repairs when the route, scope, and authority remain unchanged.
5. Re-run all affected parent gates after the repair: typecheck, unit tests, production build, source purity, browser route/viewport checks, and screenshot read-back. Recompute source and artifact manifests.
6. Require a fresh independent read-only review against the final successor pin. Never reuse a prior verdict across a repaired candidate, and never treat the implementing Grok lineage as its own verifier.

## Mobile visual checklist

At 390x844, verify all of the following in the current screenshot and DOM:

- product title is not truncated;
- primary section chips fit without a clipped label; move overflow sections into an intentional More control;
- More visibly reaches every omitted route;
- utility controls have a visible affordance as well as accessible names;
- interactive inspection rows and links have approximately 44px hit height;
- no horizontal overflow or footer overlap;
- evidence and adapter labels distinguish local, fixture, read-only, unavailable, stale, and live states truthfully;
- no invented counts, timestamps, telemetry, activity, or success states.

## Evidence-state checklist

Keep these scopes separate in the UI:

- evidence pinned to the focused mission;
- pending evidence belonging to another mission or unattached gate;
- evidence unavailable because the source cannot prove it;
- proposed relations that are not completed activity.

Use explicit copy such as `none pinned`, `not attached to this mission`, `timestamps unavailable`, or `plugin events unavailable` rather than a reassuring aggregate.

## Purity scan pitfall

Do not scan bundled browser binaries or dependency trees for secret-like strings; they contain unrelated vendor text. Scope the purity scan to candidate source, tests, config, documentation, and explicitly reviewed artifacts. Record the excluded dependency/browser/generated paths so a false positive is not mistaken for a candidate leak.

## Closure

The candidate remains unaccepted until the exact final digest, fresh parent gates, visual read-back, and independent verifier verdict all agree. Acceptance does not authorize preview deployment, publication, plugin installation, gateway restart, Discord effects, or production changes.

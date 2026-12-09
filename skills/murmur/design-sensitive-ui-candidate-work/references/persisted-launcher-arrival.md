# Persisted launcher-arrival verification

Use this reference when a console/launcher UI should visibly show a loading or arrival state on page load.

## Failure pattern

A state machine may correctly start at arrival when `entered=false`, while browser storage restores `entered=true` on later visits. If the boot path uses the stored flag for a hashless URL, reloads can jump directly to the world and make the cinematic loader appear missing.

A server log such as `Vite ready` is only transport/process readiness. It is not evidence that the rendered page is showing arrival.

## Reproduction matrix

1. Fresh context, hashless URL, no storage: assert arrival scene, arrival visible, world hidden.
2. Persisted context, hashless URL, `entered=1`: assert the product-required initial scene. If hashless entry is the launcher, it must still show arrival.
3. Explicit `#world`: assert direct world deep link remains valid.
4. Explicit district hash: assert direct district deep link remains valid.
5. From arrival, click/press skip: assert `#world` and entered state.
6. Reduced-motion hashless load: assert arrival is visible first, then the short auto-entry completes.

## Evidence to record

- Browser context storage setup and exact URL/hash.
- Initial and settled scene/state.
- Arrival/world visibility flags.
- Exact preview/loading notice and primary control text.
- Immediate and settled screenshots at desktop and mobile widths.
- Scroll-width/viewport containment and page-error results.
- Explicit-route results and skip/auto-entry result.
- Candidate commit/pin plus fresh parent gate and verifier evidence after any repair.

## Design boundary

Fix the initial-entry decision at the launcher boundary. Do not delete persistence globally, weaken explicit deep links, invent live data, or change backend/auth/deployment behavior to solve a visual loading complaint.

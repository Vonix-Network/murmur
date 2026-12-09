# Loopback live responsive QA

Use after the frontend build and before accepting a dashboard plugin candidate.

## Preconditions

- Start the actual local backend and the built frontend preview on loopback only.
- Wait for both endpoints to return success before capturing screenshots.
- Do not use prior screenshots that show offline/request-failed state as success evidence.

## Browser checks

At desktop and `390×844` mobile:

- Navigate to every high-value route in the live success state.
- Capture full-page screenshots.
- Assert `document.documentElement.scrollWidth === document.documentElement.clientWidth`.
- Collect console errors.
- Measure `getBoundingClientRect()` for icon-only/mobile-critical controls; enforce the ticket’s minimum target size (normally 44px).
- Inspect primary content before auxiliary panels: filters, legends, drawers, and inspectors must not consume the whole mobile viewport by default.

## Teardown

Stop every temporary backend/preview process and confirm their loopback ports are no longer listening. Record process cleanup with the candidate evidence.

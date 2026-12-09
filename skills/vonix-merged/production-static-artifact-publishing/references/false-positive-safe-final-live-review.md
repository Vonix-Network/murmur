# False-positive-safe final live browser review

Use this reference after an accepted static UI deployment, especially when the backend is intentionally unavailable or the site is behind Cloudflare.

## Required distinctions

1. **Truthful API failure is not automatically a UI defect.** If the public contract requires `503 wiki_not_configured` or another unavailable response, assert the rendered unavailable copy, visible retry action, retry request delta, and route-specific behavior. Record the browser's generic `Failed to load resource` entries as expected API residuals instead of failing the review solely on those messages.
2. **Separate search entry from submitted search.** Navigating to `/search` without a query should render the search-entry form and normally should not call `/api/wiki/search`. Submit a bounded query separately, then assert the API response, unavailable copy, retry action, and retry request.
3. **Separate informational status from detailed recovery notice.** If a page has a short status bar and a detailed notice, assert that the status is distinct (for example, `Read-only public surface.`) and that the detailed notice appears exactly once. Do not reject a page merely because both roles explain the same overall state.
4. **Filter only known edge residuals.** Cloudflare Insights or other edge-injected CSP/analytics blocking may appear as console errors outside the app's control. Keep raw console/page-error events in the evidence artifact, classify only exact known residual patterns, and fail on page errors or unknown console errors. Never blanket-ignore all console errors.

## Minimal browser matrix

At 1440x900 and 390x844, capture and assert:

- home unavailable copy, distinct status, one detailed notice, visible retry, and retry request delta;
- `/search` entry form without a query;
- submitted search unavailable/retry behavior;
- compatibility unavailable/retry behavior;
- no horizontal overflow (`scrollWidth <= innerWidth` and body width within viewport);
- no GraphQL or direct Wiki.js requests;
- no unhandled page errors and no unexpected console errors;
- desktop navigation and mobile menu state.

Persist screenshots, response status/content types, API request URLs, raw events, filtered residuals, and the exact check list. A clean live browser gate does not prove editorial content exists when the backend remains unconfigured.

## Visual defect recovery

When a real rendered defect is confirmed by both DOM/evidence and visual inspection, roll back atomically to the retained prior release before repairing forward. Create a successor pin, rerun parent gates and one independent verifier, redeploy the successor, and repeat this review. Never mutate or reuse the rejected pinned candidate.

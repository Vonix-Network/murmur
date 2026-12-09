# Post-deploy visual closure loop

Use after deploying an accepted web/UI successor.

## Evidence discipline

Treat screenshots, vision reports, and automated browser failures as hypotheses. Recheck the current live DOM, exact user-visible copy/state, computed layout and overflow, source branch, API/network contract, and edge response. Classify truthful expected residuals separately from product defects: for example, an intentional API `503 wiki_not_configured` and CSP-blocked third-party telemetry are not UI failures when the application state, retry path, and same-origin API contract are correct. Harnesses must whitelist only residuals that were independently confirmed; never suppress unexplained errors broadly.

## Required live checks

- Home, search, and compatibility unavailable states show the unified truthful copy and a visible retry action.
- Status-bar and notice wording are not duplicate or contradictory.
- Retry produces the expected same-route API request.
- Desktop and 390px mobile layouts have no horizontal overflow or clipping.
- Browser requests stay on same-origin `/api/wiki/*`; no GraphQL/direct Wiki.js access occurs.
- Distinguish an intentionally empty/search-entry route from a failed route before flagging missing content.

## Verified visual defect response

If the live DOM/source review proves a real defect, do not patch the failed release in place. Atomically roll back to the retained pre-deploy release, preserve the failed release and evidence, create a successor candidate with a new pin, rerun fresh parent gates, obtain one fresh independent read-only verifier, then redeploy and repeat the live review. Do not reuse the failed candidate’s acceptance record or treat static gates, worker exit status, or HTTP 200 alone as completion.

Effects remain separate from acceptance; retain rollback handles until owner cleanup authority is explicit.

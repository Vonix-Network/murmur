# Post-deployment UI visual closure loop

Use this reference after an accepted UI has been exposed through a real public edge. Deployment is an intermediate effect; completion requires a successor review loop.

## Evidence recipe

Run a fresh browser context against the exact public HTTPS URL with:

- desktop viewport at least `1440x900`;
- mobile viewport `390x844`;
- a cache-busting query string;
- screenshot capture for both viewports;
- DOM capture of title, body text, headings, key controls, bounding rectangles, computed visibility, `scrollWidth`, `scrollHeight`, and document overflow;
- response capture for changed HTML/CSS/JS and every `/api/wiki/*` route the page calls;
- console and page-error capture;
- interaction checks for mobile menu, search dialog, search submit, route navigation, and return-home behavior.

A compact Playwright probe can use `sync_playwright`, the cached Chromium executable, `page.goto(..., wait_until="networkidle")`, `page.evaluate(...)`, and `page.screenshot(full_page=True)`. Keep screenshots and JSON evidence beside the deployment record, not in a worker prompt if they contain protected data.

## Defect classification

Reconcile each screenshot finding with current DOM geometry and live API responses:

- classify only confirmed clipping, overflow, overlap, unreadable text, broken interaction, duplicated/confusing user messaging, or missing recovery guidance as UI defects;
- use computed-style/contrast checks before recording a contrast defect;
- a truthful backend `503`/unconfigured-source response is an environment residual, not permission to add mock data or pretend pages are published;
- console entries caused by expected non-2xx API responses are evidence to classify, not automatically a frontend defect;
- edge-injected third-party script/CSP warnings remain infrastructure/edge residuals unless a separately scoped proxy repair is authorized.

## Same-lineage repair loop

When the owner requires the same worker/model lineage:

1. freeze the deployed candidate identity and preserve the original rollback handle;
2. send one consolidated packet containing every confirmed UI defect and the clean behavior to preserve;
3. restrict the worker to the UI paths and result contract; forbid backend, credentials, proxy, DNS, databases, mocks, and effects;
4. wait for worker quiescence and read its durable result;
5. create a successor pin because any material repair invalidates the prior pin;
6. rerun parent syntax/source/static/runtime gates and obtain one fresh independent read-only verifier;
7. deploy only the accepted successor with the retained rollback path;
8. repeat the same public desktop/mobile DOM/network/console review.

Do not send piecemeal UI fixes, reuse the prior acceptance evidence, or report completion from HTTP 200 alone. Completion requires exact public artifact identity, no unresolved material UI defects, truthful live-data/error states, and explicit residuals/owner actions.

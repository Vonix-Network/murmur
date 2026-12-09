# Public-site candidate verification: replayable evidence packet

## Scope

Use this packet pattern for a delegated public website redesign or Mobile Edition candidate. It keeps design-worker output, parent-owned build evidence, fresh browser verification, and effect authority separate.

## 1. Freeze the candidate before verification

Bind all of the following in a successor pin after any source, test, report, or artifact change:

- absolute origin and isolated candidate paths;
- complete changed/new source manifest with byte counts and SHA-256;
- worker lineage and report path;
- design/advisory packet path;
- route inventory and viewport matrix;
- forbidden effects: preview, production, API mutation, CORS mutation, auth mutation, DNS, deploy, publish, commit, push;
- verifier path and durable output directories.

A local copied candidate is not a Git commit. Do not invent a commit pin or call a static build a deployment proof.

## 2. Parent-owned deterministic gates

Run from the candidate root:

```text
npm run build
npm run typecheck
```

Treat build success and typecheck separately. Build success proves generated output only. For typecheck failures, map each diagnostic to changed paths or declared dependency scope. Preserve unrelated baseline diagnostics as inherited residual blockers; never repair unrelated source just to make the candidate green.

After every repair, issue a successor identity and rerun the affected parent gates.

## 3. Fresh route/viewport packet

Capture every scoped public route at minimum:

```text
1440×900 desktop
390×844 mobile
430×932 mobile
```

For each capture, persist:

- full-page screenshot;
- HTTP status/navigation result;
- visible text/headings and external hrefs;
- document/client width for overflow;
- fixed dock and scrollport geometry;
- visible interactive element sizes;
- page errors, failed requests, and console errors;
- live API resource trace.

For live public data, use the real read-only API path. If local preview origin blocks CORS, an ephemeral local CORS proxy may help inspect live payloads, but label it strictly as local-proxy evidence. It does not prove deployed preview-origin behavior, and it never licenses fabricated telemetry.

## 4. Mobile shell and dock assertions

For each mobile route:

- require no horizontal overflow (`scrollWidth == clientWidth`);
- require primary controls to be at least 44px in both dimensions where applicable;
- measure the actual scroll container, not only document height;
- prove the scrollport ends at or above the fixed dock top;
- include bottom scrollbar/content padding;
- inspect the terminal content/action at the end of the scroll container, not only the first screenshot;
- verify the mobile first viewport presents the route’s primary object/task before explanatory prose.

A page can have correct DOM geometry and still fail visually; inspect the screenshot and the scrolled terminal state.

## 5. Interaction matrix

Do not treat route HTTP 200 as functional acceptance. Run a small, route-specific matrix against a fresh candidate preview:

- search opens and accepts input;
- filters visibly change loaded content, not merely exist;
- refresh triggers a state transition or request;
- copy/join controls are tested against loaded data and their resulting feedback;
- external product bridges expose the exact destination and explicit handoff copy;
- auth forms render real controls and required-field validation;
- gated submission controls expose the actual signed-in/guest contract;
- error/empty/loading states are intentionally asserted.

If live data is unavailable, record the control as present-but-unproven rather than passing content-change or copy behavior.

## 6. Auth markup smoke check

A static build can pass while a malformed framework component renders an empty form. For every auth route:

- inspect rendered DOM for actual `input`, `button`, and `form` elements;
- verify expected labels/placeholders are visible;
- submit empty forms and assert field-level validation;
- take a fresh screenshot and visually confirm the fields are not absent or replaced by raw markup;
- inspect the source for malformed opening tags when DOM controls disappear.

This catches the class of defect where `<input>` is accidentally closed/opened as text or attributes become detached from the element.

## 7. Console and upstream noise

Do not collapse all console errors into “known noise.” Classify them per route:

- expected signed-out auth 401;
- known upstream/resource 404;
- font/network abort;
- candidate-owned runtime exception;
- unclassified application error.

Page errors and candidate-owned runtime exceptions fail the gate. Expected auth/upstream noise may remain a residual, but a “console clean” claim is unavailable until explicitly filtered and rechecked.

## 8. Acceptance disposition

Use a structured report with:

```text
disposition
candidate identity and evidence match
parent gates
fresh verifier matrix
candidate defects
inherited residuals
unavailable runtime/effect evidence
separate effect-authority status
```

Return `BLOCKED` when any required interaction matrix is incomplete, when live-origin behavior is unproven, when exact independent review is required but missing, or when a fresh candidate repair has not received fresh evidence. Never update preview merely because the candidate builds or the worker reports completion.

## Reproduction lessons from the Vonix whole-site candidate

- A 20-route × 3-viewport packet can prove route delivery, overflow, touch-target, and API-trace properties while still missing loaded-state interaction semantics.
- The auth form defect was found only by combining `astro check`, rendered DOM inspection, and screenshot review; the source contained a malformed opening username `<input>` tag.
- When a worker’s route-source inspection says “all routes pass,” independently read the current rendered DOM; worker prose is not acceptance.
- Keep the original v1 packet/report and create v2 after repair. Do not relabel old evidence as current.

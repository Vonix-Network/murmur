# Live Frontend Migration Audit Reference

Use this reference for read-only audits of a live admin/frontend rename or migration where the user wants exact candidate edits, backend compatibility, and validation gates without build/publish/restart.

## Evidence layers

1. Capture `git status --short --branch`, recent relevant history, and dirty-file boundaries for the frontend and backend. Do not overwrite, clean, format, build, or publish.
2. Inspect frontend source and all user-facing labels/routes/API calls.
3. Inspect backend mount points and router registrations. A handler-looking file is not enough; prove it is mounted in the live app.
4. Inspect the served artifact (`dist/`, static bundle, or deployed output) separately. Source and artifact may be at different revisions.
5. Keep candidate findings separate from applied changes. Under an explicit read-only request, do not run build/restart/publish actions.

## Contract matrix columns

For each frontend request record:

- frontend file and line
- HTTP method + exact path
- request body/query/header
- auth principal and credential type
- success status
- response envelope and field names
- error/status shape
- backend mount + route registration
- capability: `live`, `unavailable`, `synthetic`, or `missing`

Pay special attention to `{ ok, data }` wrappers, `items` versus `rows`/`entries`, renamed counters, timestamp seconds versus milliseconds, and query parameters accepted by the client but ignored by the server.

## Safe rename pattern

- Change visible labels first.
- Add canonical UI routes under the new product/agent name.
- Preserve old UI routes as aliases/redirects when bookmarks or external links may exist.
- Preserve legacy backend endpoint constants until the backend explicitly supports the new path.
- Keep internal component/type names unchanged initially unless there is a proven runtime or maintenance benefit.
- Do not expose a page as live when its backend route is absent; hide it or render an explicit unavailable state.

## PAT-specific gates

Do not infer PAT behavior from comments or fixtures. Prove:

1. mint route is registered and returns the exact one-time plaintext field;
2. requested scope is accepted and enforced by the downstream route;
3. live tool discovery and invocation use `Authorization: Bearer <PAT>`;
4. browser-cookie access and PAT access have intentionally distinct status semantics;
5. expiry/revocation are enforced;
6. plaintext is not persisted in localStorage, fixtures, audit payloads, logs, or normal list responses;
7. UI copy says exactly where to mint, which scope is required, where to paste, what session-only means, and that the token is shown once.

Use generic token copy unless the prefix is confirmed by the live mint contract. Never put a secret value in the audit report.

## Authorization and direct-route gates

Build a route × credential × permission matrix, not just a navigation matrix:

- Compare every frontend `can(...)`/nav permission with the backend permission catalog's exact key.
- Trace inherited router middleware separately from handler middleware. A broad `requireAdmin` is not equivalent to `requireAdminScoped('settings.edit')`.
- Treat hidden navigation as presentation only. Manually entered SPA URLs and direct API calls must still be denied by the backend.
- Review destructive operations and one-time secret endpoints independently. Config disable/kill switches, HMAC rotation, credential minting, and delete routes require action-specific authorization even when ordinary reads are intentionally broad.
- Compare role aliases across login token issuance, frontend gates, permission lookup normalization, and coarse middleware (`mod` versus `moderator` is a common split-brain failure).

A page can therefore have two separate findings: its displayed permission gate may be correct while its backend mutations remain under-authorized.

## Response-envelope and false-state probes

For each live response, follow the actual JSON through the component's defaulting logic. Wrapped-response bugs become dangerous when defaults imply healthy state:

- Backend `{ok:true,data:{enabled:false}}` plus frontend `response.enabled !== false` displays **enabled**.
- Backend `{ok:true,data:{items:[...]}}` plus frontend `response.items ?? []` displays an empty production list.
- A mutation may return HTTP 200 and trigger a success banner even though the subsequent refetch is parsed into stale or fabricated state.

Also inspect success semantics inside the backend. A 2xx `{ok:true}` after catching token-storage, email-delivery, audit, queue, or downstream-effect failures is a false-success contract even if the frontend's HTTP handling is technically correct. Require the UI to interpret meaningful result fields when the backend supports partial outcomes.

## Missing-capability proof

When a page appears to target an absent backend:

1. Search the exact frontend base path and all method/path suffixes.
2. Trace the app's mount table and nested routers; a similarly named file is not proof.
3. Search for the credential issuer/validator, schema migration, and permission enforcement the page claims to use.
4. Run focused existing tests when they are non-mutating. A test importing a missing server module is strong repository evidence, but distinguish it from a live environment that may have uncommitted/out-of-tree code.
5. Check deployment proxy rules for a separately routed service before declaring the capability absent.

Group endpoints that share one absent capability (for example PAT mint/list/revoke plus PAT-authenticated MCP discovery/invoke) into one finding rather than inflating the count.

## Production fixture and one-time-secret checks

Compile-time mock flags do not guarantee fixture removal. Static fixture imports can survive tree-shaking when the flag is hidden behind a runtime helper.

- Count production page imports from fixture/mock modules.
- Inspect the actually served bundle for a few distinctive **fake-only sentinel strings** (never real secrets).
- Report separately whether fixtures are merely packaged or actively rendered; packaged-only leakage is lower severity than fallback-to-fixture production UI.
- Tie artifact claims to a known-current build, or label the artifact revision uncertain. Under read-only scope, do not rebuild merely to refresh evidence unless the user explicitly permits generated-artifact writes.

One-time credentials need more than non-persistence. Verify explicit confirmation before rotation, a dedicated non-accidentally-dismissible reveal, reliable copy affordance/feedback, and a recovery path. `window.alert()` is insufficient for a credential that invalidates the old key immediately.

## Candidate packet format

Report:

- current repository/artifact state;
- release-blocking missing routes or contract mismatches;
- exact file:line and current string/path/field;
- minimal candidate replacement or compatibility-preserving route strategy;
- backend paths/constants that must remain unchanged;
- validation gates not run because of the read-only scope;
- explicit statement that no files/build/publish/restart were performed.

A green typecheck/build is not proof of compatibility or user-visible correctness. Require route registration, response-shape, auth, and browser-flow gates before release.
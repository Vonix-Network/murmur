# Static profile and route-integrity review notes

Use this reference with `candidate-pinned-cli-review` for R3 web/server candidates that combine external CLI verification with a restricted static profile.

## Route evidence

Use the launcher transcript header as authoritative for CLI version, model, provider, sandbox, approval mode, and reasoning effort. A verifier's JSON `route_observed` field is advisory and can be wrong. If it conflicts with the transcript, preserve the mismatch as evidence debt and do not silently accept the JSON field.

For a fresh Terra/Routera review, reproduce the plain default Codex route first when owner policy requires it, inspect the banner, then run the exact verified Terra route. After every material candidate repair, repeat the route probe and fresh verifier; never reuse the prior verdict.

## Static-surface closure

An HTTP/API allowlist does not prove a restricted profile is isolated when `express.static` runs before SPA fallback. Inspect and probe:

- direct HTML shells and manifests;
- page fragments;
- nested JS/CSS subtrees;
- singular and plural aliases (`appeal`/`appeals`, etc.);
- host-specific shells (`admin.*`, `disadmin.*`, `messenger.*`);
- unknown routes and direct asset paths.

Prefer an explicit static allowlist. If using deny rules, use segment-aware matching rather than a handful of exact paths, and test all restricted product families. Use low-level `http.request` with an explicit `Host` header for host-routing tests; browser-like `fetch` harnesses may normalize or discard synthetic Host headers.

## Successor discipline

A verifier finding is a candidate-state transition, not permission to edit the reviewed tree in place:

1. preserve the rejected verdict;
2. create a successor branch/pin;
3. apply the smallest scoped repair;
4. rerun parent syntax/tests/schema/route/secret gates;
5. recompute candidate hashes;
6. dispatch one fresh independent verifier.

Keep Hermes acceptance, deployment/publication, migration/data movement, and owner effect authority separate.

## Skill-loading discipline

Load only the smallest sufficient skill/reference for the active branch. Do not reread unrelated broad skills at every context boundary. Re-read when the relevant skill is pruned/inaccessible, the review branch changes, or a new referenced procedure is needed. This reduces prompt noise without weakening mandatory evidence gates.

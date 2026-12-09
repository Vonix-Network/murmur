# Live UI successor closure

Use after an accepted static/web candidate has been exposed on its real public edge and a rendered review finds material UI defects.

## Closure contract

A live screenshot is a hypothesis. Reconcile each finding with the public DOM, computed rectangles/styles, actual resource/API responses, console/page errors, and the candidate source before classifying it as a defect. Review at a wide desktop viewport (for example 1440x900) and a narrow mobile viewport (390x844); assert page-level horizontal containment, not only individual element bounds.

Run one review pass across all required states before dispatching repair: home, article/published state when available, search, compatibility, host-root/path behavior, loading, error, empty, unpublished, and verification states. Exercise visible actions and keyboard/mobile navigation. Keep environment residuals (for example an intentionally unavailable backend or edge-injected script policy warning) separate from UI defects.

## Same-session repair wave

Consolidate every confirmed UI defect into one bounded packet. When the task requires same-worker continuity, resume the exact implementation session/lineage; a new session, provider, or model is not equivalent. Restrict the worker to the UI-owned paths and its candidate result/evidence file. Forbid backend, database, credentials, nginx, DNS, service, publication, and production effects.

The repair packet must state:

- exact deployed candidate pin/digest and review evidence paths;
- every confirmed defect, with the corresponding DOM/network/source evidence;
- clean behavior to preserve;
- explicit synthetic-fixture versus live-data boundaries;
- required deterministic gates and the candidate-only result schema.

Do not send piecemeal UI prompts. A worker exit code or self-reported pass is not acceptance.

## Successor and acceptance order

1. Wait for worker quiescence and read the actual log/result.
2. Freeze a successor manifest and candidate digest. Any material repair invalidates the prior pin and acceptance; never mutate or reuse the old acceptance record.
3. Re-run parent gates against the successor: syntax, static HTTP, source/security/API-only contract, responsive/interaction fixture behavior, and affected backend regressions. A disposable 503 fixture may prove truthful unavailable/retry behavior, but it is not live backend proof.
4. Dispatch one independent read-only verifier against the exact successor digest. Require candidate identity, changed-path scope, deterministic checks, findings/blockers, `mutations_made:false`, and `effects:NOT_PERFORMED`. Keep Hermes acceptance separate from deployment authority.
5. Deploy only after the fresh verifier passes and a separately scoped owner effect authority covers the successor. Preserve the currently live release as rollback, replace only accepted runtime paths, and read back exact live hashes/markers.
6. Re-run the real public-edge desktop/mobile DOM/network/console review. Completion requires the final accepted artifact to be live, no unresolved material UI defects, truthful unavailable/published states, and no new responsive or runtime errors. If defects remain, preserve evidence and create another successor.

A public 200, a local build, a synthetic fixture, or a clean fresh-browser screenshot alone never closes this loop.

## Playwright fallback for visual evidence

If the desktop/browser-control surface is unavailable, use the installed/cached Playwright Chromium in an isolated headless process rather than declaring the visual gate impossible. Capture full-page desktop and 390px screenshots, inspect `document.documentElement.scrollWidth` versus `innerWidth`, collect console/page errors and `/api/` responses, and test visible interactions. Record visual-fixture or live-edge scope explicitly; never label a local synthetic fixture as production evidence.

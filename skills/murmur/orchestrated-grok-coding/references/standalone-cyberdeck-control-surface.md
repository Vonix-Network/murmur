# Standalone cyberdeck control-surface workflow

Use this reference when an owner rejects an embedded dashboard skin and asks for a separate Hermes-connected control tool with a neon/cyberdeck interface and team-bot plugins.

## Owner preference signals

- Keep the user-facing conversation and UI copy in English. Never mirror unexplained Chinese or other language from image metadata.
- Treat “looks horrible,” “still looks like the old one,” or “separate from Hermes” as a product-direction rejection, not a small CSS polish request.
- Prefer a standalone control surface with its own shell, process/origin boundary, and plugin model. Hermes is a runtime/adapter source; it is not the parent UI.
- Use Grok CLI workers for substantive eligible builds after fresh route proof. Hermes remains the planner, candidate state owner, verifier dispatcher, and acceptance/effect authority.

## Product-shape gate

Before implementation, pin:

1. the standalone product boundary;
2. the Hermes adapter boundary;
3. the team-bot plugin manifest/events/intent contract;
4. allowed candidate paths and forbidden production/effect paths;
5. a visual contract with a signature focal experience.

A neon palette on a conventional sidebar + hero + equal card grid is not sufficient. Require one dominant operational object such as a mission vector, route/gate canvas, command queue, or bot-to-task workspace. Supporting roster, evidence, and relation surfaces must reinforce that object.

## Truthful-state gate

Local `healthz` success with `mode: local-demo` proves only that the local adapter/API is reachable. Use precise copy such as `LOCAL ADAPTER READY` or `FIXTURE MODE`; do not display `HERMES CONNECTED`, `adapter live`, or equivalent runtime claims unless the source proves them.

Keep these distinctions visible:

- adapter connection ≠ bot activity;
- plugin presence ≠ Hermes runtime health;
- relation/edge presence ≠ completed handoff/activity;
- proposal ≠ acceptance/effect;
- missing/stale evidence ≠ pass/healthy;
- unavailable timestamps/events must stay unavailable.

When multiple records are shown, make scope explicit. Never simultaneously show “mission evidence unavailable” and “pending evidence pinned” without saying whether the pending record belongs to the selected mission or is a separate record.

## Visual QA loop

Run parent-owned browser QA against the built candidate at 1440×900, 1024×900, 768×900, and 390×844. Inspect screenshots, not only Playwright assertions. Check:

- one focal surface is obvious within three seconds;
- the UI does not read as an old Hermes admin shell with neon paint;
- unavailable/fixture copy is consistent and does not imply fake live activity;
- mission blocker/evidence state has enough content to justify its visual weight;
- proposed relations are not presented as an activity stream when timestamps/evidence are unavailable;
- mobile title, nav, menu affordances, touch targets, footer/safe-area padding, and text contrast are intentional;
- no horizontal overflow, console/page errors, or clipped footer;
- reduced-motion and focus behavior remain intact.

A worker screenshot claim is candidate evidence only. Read back the image and artifact JSON independently.

## Repair routing

If visual QA finds a material product defect, create a successor pin with the exact pre-repair candidate digest. Resume the same Grok CLI lineage with a compact repair brief naming concrete findings and required gates. Do not patch the candidate in place, launch a duplicate worker, or accept the worker’s self-reported repair.

After each repair, rerun typecheck, unit tests, production build, browser matrix, and screenshot inspection. Then obtain a separate read-only verifier when the acceptance profile requires it. Preview, integration, deployment, publication, and production effects remain separate owner-authorized actions.

## Plugin contract minimum

The first standalone candidate may implement types and UI only. Keep the future plugin boundary closed-schema and fail-closed:

- manifest identity, version, capabilities, trust boundary, source, connection;
- event ID, plugin ID, source timestamp, and provenance reference;
- intent/proposal commands only (`openBot`, `openMission`, `requestHandoff`, `requestReview`, `requestApproval`);
- no credential values in manifests/events/logs/screenshots;
- unknown schema, missing provenance, stale events, or unproven freshness → unavailable.

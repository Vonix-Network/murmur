# From-scratch model builds via Hermes worker lanes

For owner-directed from-scratch builds ("build it with GLM via Deploy"), dispatch a one-shot worker
through a probed credential lane and verify from disk — the workflow gates stay parent-owned.

## Invocation

```bash
hermes -z "$(cat brief.txt)" --provider <slug> -m <model-id> --reasoning max --yolo --cli \
  --in <candidate-root> > run.log 2>&1   # start via terminal(background=True, notify=True)
```

- Probe the lane first with a marker brief (`Reply with exactly: WORKER_OK`) and require the exact
  marker back before a long dispatch.
- `--reasoning max` is the standing worker bar for build passes.

## Lane map (verify against `hermes auth list`; pool labels)

- `deploy-openai` → model id `zai-org/glm-5.3-flash` (and `deepseek-ai/deepseek-v4.1-flash-1017`).
- `g0i-openai` → model id `glm-5.3-flash` (plain). Some pool accounts on the same gateway are
  plan-restricted to deepseek-only and 403 other models — if a 403 names the plan, move to another
  pool credential hosting the model (check the profile's `provider_models_cache.json` for every
  gateway serving it) instead of retrying the blocked account.
- Model ids must match the gateway's catalog exactly (`zai-org/` prefix on some gateways, bare on
  others); a wrong prefix fails without a useful error.

## Completion semantics

- The worker's run.log can end up ZERO BYTES (transcript lost on drain) while all artifacts exist.
  Process exit is the completion signal; verify outputs on disk — never report from the log.
- Worker-reported gates are untrusted: re-run connectivity/axis/measure gates from the parent, then
  the real-editor acceptance shot, then the independent art reviewer.

## Brief template for creature builds (hard gates to demand in the brief)

Axis-aligned cubes only (rotation absent or [0,0,0]); minimum cube/plate dimension >= 3 and decorative
plates >= 5; one connected body (AABB contact tol 0.1) with weld overlaps >= 4 units in >= 2 axes;
head not buried below the chest line (trapezius welds so the front view has no doorway notches);
backdrop-agnostic palette (darkest luma >= ~40) with 4+ luminance bands; renders on a light backdrop
with per-view fit and >= 15% ink; no-background-column scan through the body bbox; geometry parse and
cube-count equality across geo.json and .bbmodel; SHA manifest outside the hashed tree; worker self-audit
report naming what it would still fix.

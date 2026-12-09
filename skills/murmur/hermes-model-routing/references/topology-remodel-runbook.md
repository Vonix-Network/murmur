# Topology-remodel runbook

Use for an owner-approved Hermes face/planner/delegation change. This is a reusable evidence pattern, not a substitute for the live CLI/docs or the risk/effect gates.

## 1. Advisory and live audit

- Ask the exact proposed route for a bounded, non-sensitive advisory.
- Treat the response as a candidate recommendation, never as authority or acceptance.
- Inspect, without printing credentials:
  - `hermes status`
  - `hermes fallback list`
  - parsed `model.default` / `model.provider`
  - parsed `delegation.model` / `delegation.provider`
  - provider API modes and registered exact model IDs
  - active profile/session boundary

Keep provider names, model IDs, API modes, permissions, and structural types; redact values and payloads.

## 2. Reversible config edit

- Back up `~/.hermes/config.yaml` with mode `0600` before editing.
- Preserve provider blocks and credential-bearing structure; do not print or transmit credential values.
- Update `model.*` and explicit `delegation.*` together when native children must use the new planner.
- Keep `fallback_providers` empty unless every rung has been independently probed and preserves the full lane contract. A fallback is transport continuity, not a role or verifier change.
- Validate YAML and assert exact intended model/provider/API-mode values.

## 3. Doctrine synchronization

Patch the canonical constitution and class-level routing/delegation skills in the same change. Search active and linked references for stale claims about:

- owner-facing face or planner;
- delegation defaults and inherited routes;
- implementation/correctness ownership;
- classifier, reviewer, verifier, and effect authority;
- costs, multipliers, fallback routes, or G0I eligibility.

Do not delete useful historical evidence blindly. Mark truly historical material as non-authoritative, but patch any active-looking contradiction that could steer a model incorrectly.

## 4. Route and delegation evidence

Run separate non-sensitive no-tool probes for:

- the planner/face;
- the implementation/correctness lane;
- the independent verifier lane.

Then run one bounded native delegation smoke test that requests an exact marker and performs no tools or side effects. A successful direct `hermes chat` probe does not prove that `delegation.*` is wired correctly.

## 5. Runtime boundary and report

- Do not restart the gateway merely because config/doctrine changed unless separately authorized.
- Verify fresh-session behavior with a new one-shot planner probe and `hermes status`.
- Re-read config structure, permissions, backup existence, fallback state, and active-doctrine scan.
- Report: advisory result, live selectors, changed paths, backup path, probe markers, stale-doctrine scan, and any remaining owner action.

## Failure rules

- Provider failure never lowers risk or silently selects a weaker role.
- Missing native delegation evidence means the remodel is not verified.
- Existing long-lived sessions may retain old prompt/model state; do not claim they changed in place.
- Acceptance of the config candidate does not authorize deploy, publish, messaging, credentials, billing, destruction, migration, DNS, or other external effects.

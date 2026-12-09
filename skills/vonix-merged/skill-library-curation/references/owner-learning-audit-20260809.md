# Owner-learning audit — 2026-08-09

Session-specific detail for the reusable curation rule in `SKILL.md`.

## Observed learning

- An interrupted/orphan-recovered Sol transport was initially treated as sufficient. The durable output and process state later showed that transport status was not a verdict. A complete structured Sol result, exact candidate pin, and output read-back are required.
- A durable Kanban task was used for work that the owner meant as general gateway restart continuity. The owner corrected the mechanism: gateway/session lifecycle recovery is the continuity path; Kanban is for durable work items.
- Owner stop/correction signals must close the current frontier. Async results do not reopen it without explicit owner reopening.
- Candidate-affecting repairs require successor identity and fresh gates; predecessor review is stale.

## Reusable rule

Before changing Hermes doctrine or another active governing procedure during an audit/learning pass:

1. Freeze the exact candidate paths and proposed text.
2. Obtain actual read-only Sol advisory review when the change affects material identity, safety, effects, routing, acceptance, or an active procedure.
3. Keep Sol advisory only; require explicit owner approval separately.
4. Do not mutate protected, bundled, pinned, hub-installed, or user-owned skills.
5. If the owner stops or corrects the work, stop immediately. Later async output cannot reopen the work.

## Evidence boundary

This reference records historical observations, not live system state. Do not treat it as proof of current gateway behavior, provider health, skill ownership, or acceptance. Recheck live state before acting.

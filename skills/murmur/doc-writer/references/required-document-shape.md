<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Required document shape

### Contract

1. Status banner: candidate/proposed/accepted; say whether the artifact is local-only, deployed, or live-proven.
2. Authority chain: source paths and precedence when docs, brief, and code disagree.
3. Identity/classification: tenant vs platform, trust, metering, and write authority.
4. Allowed input surfaces and explicit denied surfaces.
5. End-to-end lifecycle with deterministic gates before model/join/global/effectful work.
6. Transactional state machine, retry policy, read-back, and purge/retention behavior.
7. Volatile source, license, freshness, and provenance rules.
8. Stop conditions, escalation owners, and no-workaround rule.
9. Deterministic invariants plus implementation/evidence gaps.

### Evaluation matrix

Use explicit evidence labels:

- `T` — target design; not executed proof.
- `O` — offline deterministic execution; proves local behavior only.
- `P` — panel/artifact/disposable integration evidence; scope-limited.
- `L` — authorized deployed/live evidence with read-back.
- `GAP` — missing, stale, contradictory, or unavailable evidence.

For every role, include rows for golden, adversarial, authority-denial, stale-source, timeout, budget, tenant-isolation, and evidence. Every executed row records the exact command/request, commit/release, fixture scope, expected result, actual result, read-back, privacy result, reviewer, artifact, and status.

### Production SKILL.md

Keep the name class-level and reusable. Required sections:

- valid frontmatter (`name`, `description`, `version`, `category` at minimum);
- identity/scope and triggers/counter-triggers;
- prerequisites and exact tool boundary;
- stable knowledge versus volatile research triggers;
- numbered procedure with a checkable completion criterion for each step;
- decision tree and stop conditions;
- failure modes and escalation;
- output/evidence schema;
- secret/privacy prohibitions;
- deterministic positive, negative, stale-source, timeout, budget, authority, and isolation fixtures/invariants;
- maintenance owner and cadence.

<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Classification

- **Real**: active implementation exists and the relevant path was exercised successfully. Qualify scope, such as `Real (local)` or `Real (offline structural test)`.
- **Partial**: meaningful implementation exists, but a required path, integration, proof, or operational control is missing.
- **Stub**: a route/UI/seam exists but returns synthetic, empty, unavailable, shape-only, or success-without-effect behavior.
- **Absent**: no active implementation or route was found.

Treat these patterns as Stub unless a real external path is proved:

- `ok: true` without an effector call.
- Synthetic console/log output.
- Empty list because persistence/pipeline is missing.
- Credential format/shape validation presented as connectivity validation.
- Fixture-backed UI operations.
- In-memory audit or env-seeded resolver where production durable wiring is required.
- Explicit 501/503/not-available handlers.

An honest 503 is preferable to fabricated success, but it is still not a working feature.

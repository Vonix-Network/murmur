# Docker Runtime Verifier Bridge

Use this reference when an exact independent runtime verifier must inspect a Docker-backed candidate but the strict verifier sandbox cannot reach `/var/run/docker.sock`.

## Evidence boundary

- Keep the candidate pin immutable and candidate-readable only.
- A parent Docker read-back or same-family delegated runtime result is supplemental evidence, not a replacement for the contracted independent verifier.
- Preserve `EVIDENCE_BLOCKED` until the independent verifier returns a complete candidate-matched structured verdict.
- If the owner directs continuation, use a disposable verifier workspace and the exact required model/provider route.

## Host-access verifier lane

If the strict sandbox cannot access Docker, a host-access verifier lane may be used only as a bounded read-only execution. The prompt must explicitly forbid:

- Compose lifecycle commands (`up`, `down`, `start`, `stop`, `restart`, `build`, `pull`);
- Docker API `POST`, `PUT`, `PATCH`, and `DELETE` operations;
- fixture, database, model-cache, or candidate writes;
- secrets, credentials, publication, deployment, or activation effects.

Allow only the exact checks required by the acceptance profile: Compose config/ps/port/logs, image and metadata inspection, `redis-cli ping`, and bounded typed read-only queries from a worker container. `danger-full-access` is a capability setting, not effect authority. Do not accept a host-access run from its prompt alone.

## Correct worker probes

A container cannot read a host-only pin path. To prove running source equality:

1. Read the pin manifest on the host.
2. Build a literal in-memory manifest containing only relative paths, byte counts, and SHA-256 values.
3. Pipe a bytecode-disabled Python script through `docker compose exec -T worker python -`.
4. Have the container read `/app/<relative-path>` and emit per-file matches plus `all_match=true`.
5. Never mount or copy the candidate into the worker merely for comparison.

For an internal HTTP Qdrant service, construct the typed client explicitly with `https=False` when the service is HTTP, and pass only the configured empty/placeholder API-key header. A failed probe caused by a missing option or an inaccessible host path is a verifier-procedure blocker; issue a corrected same-pin brief rather than changing the candidate or calling it defective.

## Transcript and post-run audit

After the verifier exits:

1. Read the exact durable JSON and route transcript from that invocation.
2. Confirm model/provider, exact candidate ID/digest, structured verdict, `mutations_made:false`, blockers, and unproven fields.
3. Extract actual command records from the transcript—not merely the prompt—and scan for forbidden lifecycle or mutation commands.
4. Require zero forbidden command matches and a fresh parent read-back of service state, health, ports, Redis ping, fixture absence, candidate pin digest, and any cleanup/read-back gate.
5. Keep non-blocking warnings (for example, empty internal API-key transport, telemetry persistence, or model-cache permissions) explicitly separate from compatibility or security defects.

A complete verdict with all required checks passing can support Hermes acceptance for the exact isolated candidate only. Acceptance never authorizes deployment, publication, messaging, credentials, production mutation, or live Hermes integration.

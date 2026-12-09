# Isolated Sidecar Runtime and Benchmark

Use this reference for an accepted isolated vector-memory or Docker-backed sidecar candidate.

## Exact Sol Docker runtime bridge

When strict Sol read-only mode cannot reach `/var/run/docker.sock`, preserve the blocked result initially. If the owner directs continuation, use a disposable verifier workspace and exact Sol route with host access only for a bounded read-only command allowlist: pin/file hashes, Compose config/ps/port/log/image inspection, Redis ping, and bounded worker probes. Forbid Compose lifecycle commands, Docker API POST/PUT/PATCH/DELETE, fixture/database/model/candidate writes, secrets, deployment, publication, and activation.

After execution, read the exact JSON and transcript, verify model/provider, exact candidate ID/digest, `mutations_made:false`, and scan actual command records—not prompt prose—for forbidden lifecycle or mutation commands. Require zero matches and fresh parent state read-back. `danger-full-access` is a capability setting, not effect authority; behavioral read-only evidence and post-run state must both pass.

A worker container cannot read a host-only pin path. Read the pin manifest on the host, build an in-memory expected list of relative paths/byte counts/SHA-256 values, and pipe a bytecode-disabled Python probe through `docker compose exec -T worker python -`. For HTTP Qdrant, explicitly use `https=False` and the configured empty/placeholder API-key header. Missing probe options or host-path assumptions are verifier-procedure blockers; correct the same-pin brief rather than changing the candidate.

## Temporary vector benchmark

1. Create a unique temporary collection with the candidate's actual dense and sparse schema.
2. Ingest only curated source-bound records.
3. Generate document/query vectors with the candidate's real dense and BM25 functions.
4. Query the real hybrid RRF path using an exact expected-source matrix; record top-1/top-k hits and bounded latency.
5. Force the backend unavailable in a separate disposable host-side probe and verify fallback level, expected source recovery, telemetry, and lineage behavior.
6. Exercise prompt-injection/control-character sanitization in the actual retrieval/context helper.
7. Delete the temporary collection in `finally`; verify absence and prove the main collection point count is unchanged before/after.
8. Clean disposable `/tmp` artifacts and write a non-self-referential report digest.

Report this as retrieval-quality proxy evidence only. It does not prove generated answer quality, multi-turn usefulness, decay/reflection, production performance, or Hermes integration. Record temporary collection creation/upsert/deletion and disposable files as effects even when cleanup succeeds. Keep cache, telemetry, transport, and permission warnings separate from benchmark failures.

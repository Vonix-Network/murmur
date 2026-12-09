# Hermes test-only external-memory integration

Use this reference when an accepted external-memory canary should be exercised through Hermes without changing the live profile.

## Contract

- Keep Hermes native hot memory, canonical project records, routing, safety doctrine, acceptance state, and owner authority authoritative.
- Use a separate `HERMES_HOME` with its own `SOUL.md`, `MEMORY.md`, `USER.md`, config, and provider plugin. Never copy live credentials or the live Hermes home into the test profile.
- Keep the provider tools-only by default: `prefetch()` returns an empty string, turn synchronization is a no-op, automatic ingestion is false, and retrieval results are explicitly non-authoritative.
- Scope every external-memory result to a project/namespace and attach source/provenance fields. Current repository, configuration, executable, runtime, and acceptance evidence outrank retrieved text.
- Apply only a separately authorized isolated test effect. Hermes acceptance never authorizes live plugin registration, gateway/profile/model changes, publication, credentials, production mutation, or public exposure.

## Procedure

1. **Back up before applying the test effect.** Copy the original sidecar source, curated data, locks, pins, and evidence to mounted storage. Exclude only explicitly documented reproducible venv/model caches, runtime stores, logs, and transcripts; run a secret scan on the included scope and record the archive SHA-256, byte count, entries, and exclusions. A backup of source/config/data does not authorize deleting or overwriting the source.

2. **Freeze the test candidate.** Pin the isolated Hermes home, provider adapter, embedding helper, Compose override, exact base candidate, allowed/denied effects, sidecar collection, namespace, backup, and verifier contract. Hash canonical JSON with `pin_digest` omitted, sorted object keys, compact separators, UTF-8, and preserved list order.

3. **Treat every successor change as material.** Any provider repair, verifier-brief change that changes the acceptance contract, cleanup artifact, support-file change, or runtime path-scope correction creates a successor pin. Do not reuse a predecessor runtime report when its pin digest or allowed-path inventory differs, even if the source files are byte-identical.

4. **Verify actual transport, not rendered configuration.** If Hermes runs outside an internal sidecar network, inspect the actual Docker port table and bind address. A rendered Compose `ports` entry is not proof of a host listener. Prefer no host ports; when a test-only host path is required, use a pinned loopback-only bridge (`127.0.0.1`) and record its target, PID/process state, and post-run listener read-back. Never bind the sidecar publicly.

5. **Preserve API header semantics.** For Qdrant or similar local APIs that require an empty placeholder header, use a client that preserves `api-key: ""` (for example `urllib.request.Request(..., headers={"api-key": ""})`). Some command-line HTTP clients omit blank headers; a resulting 401 is transport evidence for that client, not proof that the configured candidate is unauthorized. Do not acquire or guess a credential to repair this test.

6. **Run parent-owned gates.** Check candidate hashes, Python/YAML syntax, provider discovery, tool catalog, no-write boundaries, namespace filter, loopback-only exposure, collection health/counts, expected retrieval ranks, malformed-tool denial, empty prefetch, no-op sync, sanitizer behavior, and final candidate/runtime read-back. Query a dedicated test collection and verify the accepted/main collection remains unchanged.

7. **Run independent verification against the exact pin.** Start with the approved strict read-only route. If that verifier cannot create loopback sockets, preserve `EVIDENCE_BLOCKED`; do not relabel it or silently reuse parent results. A bounded alternate verifier may use a broader sandbox only when its brief explicitly forbids writes, deletes, Docker/service control, credentials, and production access, and its command ledger is read back for zero mutation/effect entries. The verifier must report the exact pin and per-gate statuses; transport exit code is not a verdict.

8. **Record acceptance and effects separately.** Hermes acceptance records the exact pin, complete verifier verdict, parent gates, blockers, evidence paths, and current test state. A separate owner-effect record names the isolated profile, collection, loopback bridge, and mounted backup. Keep stale predecessor evidence marked historical/not used for the successor.

## Failure patterns to avoid

- Do not activate all memory systems together or allow multiple automatic writers.
- Do not treat source presence, a healthy worker, a green collection, a successful HTTP request, or a retrieval score as live Hermes acceptance by itself.
- Do not put test-profile runtime state (`state.db`, locks, log files, caches, bytecode, snapshots) into the immutable candidate manifest unless it is intentionally part of the contract; allow only the standard empty profile directories and forbid volatile files.
- Do not use a verifier's HTTP 401 after it omitted the required blank header as a candidate defect.
- Do not let an independent verifier read worker conclusions before declaring its check plan, and do not let a predecessor pin's report close a successor's gate.

## Minimal evidence set

```text
BACKUP=<mounted archive + manifest + SHA-256>
PIN=<exact candidate pin + digest>
PARENT_GATES=<static/runtime/isolation read-back>
INDEPENDENT_VERIFIER=<exact route + durable verdict + command ledger>
ACCEPTANCE=<Hermes acceptance record, blockers empty>
OWNER_EFFECT=<separate isolated-test authority record>
LIVE_READBACK=<live provider/profile/gateway state unchanged>
```

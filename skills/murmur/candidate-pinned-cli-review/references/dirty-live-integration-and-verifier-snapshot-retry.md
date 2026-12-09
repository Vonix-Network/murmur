# Dirty-live integration and verifier-snapshot retry

Use this reference when an accepted candidate was built from a dirty live tree, or when an independent read-only verifier cannot access part of the candidate filesystem.

## 1. Build an integration successor from live, not from the accepted checkout wholesale

An accepted candidate can be correct relative to its inherited baseline and still be unsafe to copy over a newer dirty live tree. Before deployment:

1. Generate a fresh inherited manifest from the current canonical live root. Exclude runtime data, dependencies, generated outputs, protected configuration, and Git metadata explicitly.
2. Record both the raw manifest SHA-256 and its canonical tree digest. Keep the inherited manifest as durable evidence.
3. For every accepted changed path, compare live bytes with the inherited manifest:
   - `live == inherited`: the candidate path can be overlaid exactly;
   - `live != inherited`: classify it as a genuine integration conflict and create a successor deployment candidate;
   - path absent/present transitions: record them explicitly rather than treating them as generic extras.
4. Preserve all live-only paths outside the accepted scope. Never copy an accepted candidate wholesale over a dirty tree.
5. Rebuild the integrated successor and regenerate parent gates, artifact manifests, pin, brief, and independent review. The integrated successor is a new candidate even when the feature bytes are unchanged.

A useful parent-owned scope record contains: inherited root/HEAD, candidate root/HEAD, live-only drift, accepted overlay paths, conflicts, removed paths, and the final source/artifact hashes.

## 2. Handle verifier filesystem limits without weakening exactness

A read-only verifier that reports `EACCES` for baseline files has not completed the requested full review. Preserve its structured `BLOCKED` verdict and transcript as provenance only; do not reinterpret it as acceptance and do not reuse a transcript that ingested untrusted instruction files or protected-data guidance.

When the blocker is packet/environment scope rather than candidate correctness, one packet-only retry is valid:

1. Leave the candidate source unchanged.
2. Create a clean review snapshot outside the candidate instruction-file tree. Include only the allowlisted changed paths, explicitly preserved live-only paths, and a snapshot manifest containing exact source hashes.
3. Exclude `AGENTS.md`, `CLAUDE.md`, dependencies, runtime data, secrets, caches, and generated outputs unless a named acceptance property requires one of them. Tell the verifier not to traverse outside the snapshot.
4. Bind the snapshot to the parent-owned full candidate manifest, parent gate ledger, artifact manifest, and prior acceptance by raw SHA-256 and canonical tree digest. Parent evidence proves the unreviewed remainder; the verifier independently rehashes the acceptance-relevant subset.
5. Issue a successor pin, brief, preflight file, route probe, verdict path, and transcript path. The retry pin must supersede the blocked packet pin; do not edit the blocked verdict or original brief in place.
6. Mark tests/build/runtime that cannot run in the read-only snapshot as unavailable, while relying on the exact parent-owned deterministic ledger for those gates. This is static acceptance, not runtime proof.
7. After the retry, rehash the snapshot and candidate manifest and scan the retry transcript for secret values, effect commands, filesystem writes, and instruction-file ingestion. Any drift or contamination fails closed.

A clean process exit, a growing transcript, or a prose recommendation is not a verdict. The retry must produce a durable structured `ACCEPT`/`REJECT`/`BLOCKED` object with exact candidate identity and `mutations_made: false`.

## 3. Avoid self-referential digest cycles

A pin often contains the verifier-brief SHA-256, while a brief may be tempted to contain the final pin digest. Do not create a circular dependency that cannot stabilize. Bind the brief to the pin path/ID and all non-self evidence hashes; record the final pin digest in the packet preflight and acceptance record. If the contract requires the pin digest inside the brief, define a separate pre-pin identity field or a two-record finalization scheme before generating either file.

For every packet, compare mechanically: pin canonical digest, pin raw SHA-256, candidate manifest raw SHA-256, inherited manifest raw SHA-256, parent-gate raw SHA-256, artifact-manifest raw SHA-256, brief raw SHA-256, snapshot-manifest raw SHA-256, and verdict raw SHA-256. Never hand-transcribe abbreviated hashes.

## 4. Deployment readiness and rollback discipline

The effect script must set its rollback-needed flag before the first production mutation or service stop. Stage and hash-check all files before stopping the service, and take a real database backup plus exact prestate source/static backups first.

After a new start, wait for the listener/readiness condition before the first health probe. If a driver exits because an immediate probe raced startup, inspect current live state before retrying any command: the effect may already have succeeded. Verify service state, migration ledger/schema, local and public health, authenticated boundary behavior, and public fingerprinted assets independently. Do not blindly rerun a restart or rollback based only on the driver exit code.

A verified effect record must distinguish:

- driver exit code;
- whether the production effect actually occurred;
- rollback performed or not performed;
- stable post-effect read-back;
- residual unexercised authenticated/browser/player paths;
- excluded effects such as credentials, DNS, messaging, publication, or downstream Pterodactyl actions.

Historical interrupted restart/shutdown commands are never replayed merely because the session or gateway returned. A new restart requires its own named owner authority and fresh pre/post evidence.

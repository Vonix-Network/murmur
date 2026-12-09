# Dashboard agent memory and MCP pattern

## Scope

Use this pattern for an authenticated admin dashboard agent that needs durable project knowledge, a large but bounded context ceiling, and server-side tool access.

## Recommended shape

- Hot prompt: compact identity, safety, authority, and tool-use rules.
- Canonical knowledge: current repository/config/runtime and project records.
- Seed corpus: versioned safe metadata with source path, revision/digest, project namespace, truth label, freshness, and privacy class.
- Cold memory: on-demand project/version-scoped retrieval. Mem0-like providers are candidates here, not authorities.
- Session state: recent conversation bounded by the configured context ceiling.
- Runtime evidence: live tool/database/API results outrank memory.

A `272000`-token ceiling is a capacity setting, not a target prompt size. Expose an authorized lower setting only inside a server-enforced range and test that history trimming retains the newest messages without injecting an unbounded corpus.

## Bootstrap instead of fine-tuning

“Pretraining” for a dashboard agent should normally be an idempotent seed/bootstrap job, not provider model fine-tuning. Seed permission catalogs, safe read models, routes, MCP tool schemas/flags, workflows, ADRs, and accepted evidence pointers. Exclude secrets, hashes, cookies, connection strings, support-token plaintext, raw protected payloads, and unbounded transcripts.

The seed manifest must be pinned and benchmarked with held-out accepted, rejected, stale, and wrong-project facts. Retrieval must carry provenance and be reconciled against current live source before action.

## Support token to MCP

The support token is checked only at the Venary control-plane boundary:

1. Hash-lookup token and verify owner, expiry, revocation, role, permission set, project, and data-class ceiling.
2. Derive an ephemeral caller envelope for this run.
3. Resolve the tool through a fixed allowlist and schema registry.
4. Invoke the internal handler or server-side loopback/HMAC bridge.
5. Redact sensitive result fields, attach provenance, write audit metadata, and return the bounded result.

Never forward the support-token plaintext to MCP, the model provider, browser storage, memory, logs, or audit records. Never permit arbitrary URL, SQL, filesystem, shell, or route selection.

## Effect gates

- Read: authorized live inspection.
- Propose: preview/diff and rollback plan; no mutation.
- Act: explicit confirmation, permission, idempotency, rollback, and read-back.
- Owner effect: destructive, public, credential, billing, deployment, DNS, irreversible, or broad production change; separate owner authority and fresh verification.

Before management mode is enabled, verify MCP initialize/list-tools and one safe read call, negative authorization cases, token isolation/replay behavior, memory provenance, and exact-candidate independent review.

# Verifier failure and authority-boundary probes

Use this reference when an R3/R4 review is incomplete or a green suite may be encoding an unsafe allowlist.

## No-verdict handling

1. Record the verifier route, candidate pin, packet hash, and exact stop condition.
2. Classify timeout, compaction, provider failure, or partial output as **no verdict**—never pass.
3. Keep the candidate in rejected/unknown state.
4. Create a successor pin or brief; do not silently reuse stale evidence.
5. Narrow the packet to the requested boundary and omit heavyweight builds unless they are the named gate.
6. Run bounded deterministic probes, then obtain a fresh independent verdict.

## Negative authority matrix

For every role and context state (authenticated, missing, unknown, forged), test at least:

- read-only file access;
- in-home file write/patch;
- panel read;
- panel power;
- panel console;
- direct and MCP-prefixed effector names;
- delegation;
- persistent memory/skill mutation;
- cron/scheduling.

Expected behavior is derived from a server-authenticated role/trust/ownership/meter/audit policy. Missing or unknown role context fails closed. A test that only checks that a tool appears in an allowlist is not a security test.

## Evidence lineage

Record both:

- raw packet SHA-256;
- canonical pin-metadata digest, with the digest algorithm and omitted fields documented.

Also verify every listed candidate artifact’s byte count and SHA-256. A matching manifest does not prove deployment, live hook loading, migration application, RLS isolation, or external-path health.

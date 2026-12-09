# Tecton agent-candidate review notes

This reference captures durable findings from a Tectonic Agents control-plane/dashboard review. It is intentionally session-specific; the umbrella skill remains the operational source of truth.

## Successor-candidate rule

A verifier verdict is bound to the exact candidate it inspected. After any repair, issue a successor candidate identity/hash, invalidate affected gates, rerun deterministic tests, and request fresh independent review. Never carry a previous Sol verdict across edits.

## Public catalog exposure chain

Audit all layers: server DTO and serialization, API types, production selectors, mock fixtures, and legacy-value fallback behavior. Backend omission is insufficient when a fixture or selector still presents the unavailable item. Remove or fail closed at every boundary.

## Migration rollback scope

Rollback evidence must cover every mutated surface. If a migration seeds tenant rows and platform/global defaults, snapshot both before seeding, bind both to the singleton first-state marker, and document restore semantics for both. Tenant-only rollback comments are incomplete.

For disposable migration proof, create a genuinely fresh database from `template0`, confirm no pre-existing application types/tables, apply the complete ordered chain twice, then inspect snapshot row counts, canonical rows, preserved legacy state, and rollback restoration. A reused or partially contaminated database cannot prove migration order or idempotence.

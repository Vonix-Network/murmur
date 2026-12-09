# Read-only MCP knowledge parity

Use this reference for candidate-only repairs where a research plugin and backend registry drift, especially when the backend should retrieve from an existing Postgres corpus.

## Preflight

- Read repository-local instructions before inspecting source or database state.
- Pin the plugin root, backend root, tenant, declared tool set, trust-gate allowlist, backend registry, and per-tool flags.
- Preserve unrelated dirty and untracked work. Do not restart, deploy, migrate, publish, or perform external writes unless separately authorized.
- Never read protected env/config/token files or print credentials. Use peer-authenticated Postgres inspection or secret-safe structural checks.

## Parity matrix

Compare explicit sets, not health counts:

| Surface | Evidence |
|---|---|
| Model-facing declarations | Tool names, arguments, required fields, response expectations |
| Trust gate | Public allowlist and disabled-tool checks |
| Backend registry | Name, handler, flag, schema version, rate class |
| Corpus | Tenant/status filters, tables, columns, indexes, row counts |
| Runtime | Selected read-only probes; service activation remains separate |

Existing write/ticket tools are a preservation boundary: verify their registry entries and rate classes remain unchanged.

## Safe Postgres wiki pattern

Use `tenant_id = ? AND status = 'approved'` for public retrieval. Search with the database's indexed FTS expression, rank deterministically, validate slugs, and bound both list count and article body length. Return a stable envelope such as `{ok:true,_schema_version:1,data:{...}}`; return a structured `not_found` or empty result when no row exists. Do not fall back to an inactive Wiki.js endpoint merely because old code targets it.

## Research handler pattern

- Use existing tables only; do not add migrations for a read-only candidate.
- Resolve server/name references against safe public columns and bind inventory/history/changelog queries to the resolved server ID.
- Bound limits and ranges before querying. Clamp list sizes and release/prose output.
- Use FTS for item/recipe/worldgen search where indexes exist; use server-side ranking and deterministic ordering.
- Serialize only public fields. Strip paths, panel identifiers, credentials, and opaque internal metadata. Do not claim deep content when the row is absent or only a stub exists.
- Empty indexed data must produce a valid structured response, not fabricated facts.

## Candidate gates

Run, in order:

1. `node --check` on every changed JavaScript module.
2. Focused registry/serialization/empty-result tests.
3. Full repository test suite, while separating inherited dirty-tree failures from candidate failures.
4. `git diff --check` and exact changed-path/status inspection.
5. Read-only Postgres schema/row-count probes and representative FTS/count queries.
6. Optional direct handler probes only when the execution host permits them without restarting or mutating the gateway. If blocked, report unavailable runtime evidence; do not upgrade SQL/source probes into live handler proof.

## Report shape

Report tersely:

- disposition: `candidate_complete`, `blocked`, or `failed`;
- pinned scope and candidate identity status;
- changed paths;
- exact test commands and exit codes;
- parity result with missing/extra sets;
- database counts/probe results, without secrets;
- runtime evidence boundary;
- effects explicitly not performed;
- unresolved blockers and next verifier gate.

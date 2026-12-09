# Exact-candidate Sol verdict packet

Use this reference for independent R3/R4 read-only verification of a dirty-tree candidate. It records the reusable closure pattern from exact Tectonic fleet verification; it is not acceptance or effect authority.

## Required pin

Record:

- repository root and branch;
- `HEAD` and `HEAD^{tree}`;
- tracked diff digest (`sha256(git diff --binary HEAD)`);
- source manifest path and SHA-256;
- worker/refresh report path and SHA-256;
- dirty-tree policy and allowed/forbidden effects.

Recompute these after all fresh gates. Compare the live `git status --porcelain=v1 --untracked-files=all` path set with the manifest using symmetric difference. If the manifest contains directory aliases, expand each alias into concrete paths before comparison and report both manifest-entry count and expanded count. Hash every manifest-listed regular file separately; do not treat a matching count as closure.

## Fresh evidence

Run independent deterministic checks and record exact command, cwd, exit code, and compact real evidence. Typical bounded gates include language tests, typecheck/build/lint, AST and shell syntax, self-tests, checksums, and `git diff --check`. Worker output and parent exit codes are context only.

For database-bound candidates, `pg_isready` proves only that a socket accepts connections. It does not prove migration application, schema state, RLS, grants, role attributes, trigger ownership, concurrency, or tenant isolation. Do not use credentials or apply migrations when the verifier is constrained to candidate-only read-only work.

## Fail-closed verdict rules

Return `BLOCKED` when required database/RLS/grant read-back, migration ledger proof, PostgreSQL concurrency proof, runtime activation, deployment, or launch evidence is missing. Do not reinterpret missing live evidence as a source pass. Source-contract tests, pure in-memory state machines, source presence, service-active state, and explicit fail-honest `503` routes establish candidate behavior or unavailability—not live acceptance.

For security invariants such as heartbeat/certificate append-only facts, revocation, fencing, lease uniqueness, and capacity, distinguish:

1. static SQL/source evidence;
2. pure local/state-machine evidence;
3. disposable PostgreSQL schema/role/RLS read-back;
4. concurrent transaction/race evidence;
5. live runtime activation and user-path evidence.

If levels 3–5 are required but absent, retain the relevant security finding (for example `SEC-FLEET-001`) as unresolved and fail closed.

## Durable JSON shape

Write a schema-versioned JSON containing:

- `schema`, exact `candidate_pin`, and `verdict` (`ACCEPT`, `REJECT`, or `BLOCKED`);
- `identity_recheck` with branch/head/tree/diff/path/hash results;
- `fresh_checks` with commands, cwd, status, exit codes, and evidence;
- security findings and evidence locations;
- migration/RLS and concurrency status plus missing proof;
- runtime activation and launch external blockers;
- unresolved residuals with severity;
- acceptance withheld/decision rationale;
- `effect_authority` with performed and not-performed operations;
- durable artifact path and validation status.

After writing, parse the JSON and assert the schema, verdict, exact pin consistency, withheld effect authority, and artifact status. Record the final byte count and SHA-256 as a validation observation if useful, but do not make the verdict digest self-referential.

## Tectonic fleet example

The candidate’s local gates passed (Rust, Python, Panel-MCP, dashboard, syntax, checksum, and static launch checks), while fleet routes explicitly returned `503` because SQL adapters and host effect runners were not wired. Migration `0056`/`0057` contained forced tenant RLS, privilege narrowing, append-only triggers, dedicated revocation, fencing locks, lease uniqueness, and capacity guards, but the checked-in tests only inspected source or exercised in-memory state. With no disposable PostgreSQL read-back or concurrency proof, the correct exact-pin outcome was `BLOCKED`, with effect authority withheld and launch blockers retained.

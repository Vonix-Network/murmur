# VonixGuardian lookup verifier pattern

Use this reference when independently verifying a pinned VonixGuardian lookup audit or a similar SQL-backed, multi-loader command path.

## Scope and baseline

1. Work only in the exact repository path supplied by the parent.
2. Verify `git status --short --branch` and `git rev-parse HEAD` before source inspection.
3. If the parent pins a commit, do not fetch, inspect sibling checkouts, or broaden repository discovery after the pin is confirmed.
4. Read-only means no patches, generated reports, cleanup, deployment, credentials, production access, or network.

## Required evidence path

Trace these boundaries in order:

`command argument -> parse context -> QueryFilter -> QueryCompiler.compileCount/compileSelect -> DAO bind/execute -> pagination -> post-query permission filtering -> output`

Inspect these specific facts:

- Numeric `r:<n>` must reject negatives, require a non-console context, and populate the issuing player’s center coordinates.
- Query compiler count/select must share the same predicate builder and preserve bind order; radius predicates should cover every intended axis and world scope.
- Every loader cell must preserve equivalent `GuardianCommands` wiring. Use a bounded all-cell sweep, then the structural contract test when present.
- A configured safety field such as `lookup.maxRadius` is not enforced merely because it is documented and validated. Search for consumption at parser/command/compiler boundaries.
- Check integer bound arithmetic for overflow when computing `center ± radius`.
- Distinguish SQL filtering from post-query permission filtering; filtering after pagination can make a page sparse but does not explain broad SQL results.

## Performance classification

Report confirmed source facts separately from runtime hypotheses:

**Confirmed source facts may include:**

- command performs `count()` then `query()` for every page;
- SQLite serializes all DAO operations through one connection/lock;
- count and query each acquire separate lookup permits;
- `#count` is parsed but the normal lookup path still selects rows;
- indexes exist or do not exist for the predicate’s leading columns;
- page-size or result-cap settings are bypassed by a helper path.

**Runtime hypotheses require evidence such as:**

- `EXPLAIN QUERY PLAN` / database query plans;
- timed lookups against representative row volumes;
- deployed artifact identity and version parity;
- server logs or profiler traces.

Do not call a broad query a confirmed full-table scan from source alone. If a user reports behavior inconsistent with current source, explicitly leave stale artifact, alternate runtime path, world scope, explicit global selector, and deployment mismatch as unresolved hypotheses until runtime evidence exists.

## Targeted verification commands

```bash
./gradlew --no-build-cache -PbuildProfile=coreonly :core:test \
  --tests 'network.vonix.guardian.core.query.QueryParserTest' \
  --tests 'network.vonix.guardian.core.storage.QueryCompilerTest'

./gradlew --no-build-cache -PbuildProfile=coreonly :core:test \
  --tests 'network.vonix.guardian.core.command.GuardianCommandsContractStructuralTest'
```

Record the exit code and whether the result was cached. Core tests prove parser/compiler behavior only; they do not prove deployed loader behavior or runtime query plans.

## Output contract

Return a compact verifier packet with:

- baseline and clean-boundary evidence;
- R1–R5 accept/reject/escalate mapping;
- exact `path:line` citations;
- commands and exit codes;
- confirmed source defects versus unresolved runtime evidence;
- operator action required, if any.

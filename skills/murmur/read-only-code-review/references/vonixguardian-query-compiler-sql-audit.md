# VonixGuardian QueryCompiler SQL semantic audit pattern

Use this reference when a read-only review route asks for `query-compiler-sql`, bind-only SQL, or lookup filter parity in `/root/DEV/VonixGuardian`.

## Core files

- `core/src/main/java/network/vonix/guardian/core/storage/QueryCompiler.java`
- `core/src/main/java/network/vonix/guardian/core/query/QueryFilter.java`
- `core/src/main/java/network/vonix/guardian/core/query/QueryParser.java`
- `core/src/main/java/network/vonix/guardian/core/storage/jdbc/AbstractJdbcDao.java`
- `core/src/main/java/network/vonix/guardian/core/action/ActionType.java`
- `core/src/main/java/network/vonix/guardian/core/Guardian.java`
- `core/src/main/java/network/vonix/guardian/core/rollback/ExplosionAffectedList.java`
- Tests: `QueryCompilerTest`; add `X5RegressionTest` when WorldEdit tokens are involved.

## Audit checklist

1. Check compiler entrypoints (`compileSelect`, `compileCount`, `compileDelete`) for static SQL skeletons and bound `LIMIT`/`OFFSET`/filter values.
2. Walk every filter arm: `actionIds`, users, time, world, radius, WorldEdit, action types, include/exclude, rolled-back state.
3. Confirm dynamic placeholder lists are generated only from counts (`?,?...`) and every value flows through `binds` to `PreparedStatement`.
4. For `i:`/`e:` parity, verify three surfaces:
   - normal `a.target`
   - `ENTITY_CHANGE_BLOCK` post-change `a.meta`
   - explosion affected-list `a.target LIKE ?` patterns
5. Prove producer/storage semantics before judging compiler semantics:
   - `submitEntityChangeBlock` stores old block in `target`, new/post-change block in `meta`.
   - `submitExplosion` stores affected-list text in `target`.
   - affected-list format is `x:y:z=blockId[|meta[|base64BlockEntityNbt]],...`; LIKE binds should include `=` plus comma/pipe/end delimiters to avoid substring matches.
6. Treat `COLUMN_WHITELIST` carefully: if there is no caller-supplied projection/order/column API, an unconsulted whitelist is hygiene, not an injection defect.

## Targeted verification

```bash
./gradlew -PbuildProfile=coreonly :core:test \
  --tests 'network.vonix.guardian.core.storage.QueryCompilerTest' \
  --tests 'network.vonix.guardian.core.query.X5RegressionTest'
```

Expected for the R07 v1.3.8 audit: `BUILD SUCCESSFUL`; QueryCompiler tests assert bind order and include/exclude SQL shape, X5 asserts WorldEdit UUID threading and fail-closed SQL.

## Report note

For wave route reports, write only the assigned report path. Keep the standard findings table even when clean, then add `Verified clean` sections with concrete path:line evidence and command result summary. A clean result is `PASS (0 P0/P1/P2)`.

# QueryCompiler SQL semantic audit pattern (R07, v1.3.8)

Use when auditing VonixGuardian query compilation, lookup/purge SQL, or CoreProtect filter parity.

## Scope to open

- `core/src/main/java/network/vonix/guardian/core/storage/QueryCompiler.java`
- `core/src/main/java/network/vonix/guardian/core/query/QueryFilter.java`
- `core/src/main/java/network/vonix/guardian/core/query/QueryParser.java`
- `core/src/main/java/network/vonix/guardian/core/storage/jdbc/AbstractJdbcDao.java`
- `core/src/main/java/network/vonix/guardian/core/action/ActionType.java`
- `core/src/main/java/network/vonix/guardian/core/Guardian.java`
- `core/src/main/java/network/vonix/guardian/core/rollback/ExplosionAffectedList.java`
- Targeted tests: `QueryCompilerTest`, plus `X5RegressionTest` when `r:#we/#worldedit` is in scope.
- Intent docs: wave `INTENT-INDEX.md`, `README.md` filter mini-language section, `docs/COREPROTECT-GAP-INVENTORY.md` token inventory, and event/submitter contracts if checking producer field semantics.

## Audit checklist

1. Confirm every public compiler entrypoint (`compileSelect`, `compileCount`, `compileDelete`) builds only static SQL skeletons and delegates user values to binds. Remember `LIMIT`/`OFFSET` are bind values too.
2. Walk every `appendWhere` arm and classify it:
   - `actionIds`: placeholder count from collection size only; ids bound.
   - users: uuid/name predicates use `?`; sentinel names are still bound.
   - time/world/radius/WorldEdit: bounds/world keys are bound; `r:#we` must fail closed when unresolved.
   - actions: ids come from closed `ActionType` enum, not user strings.
   - `i:`/`e:`: normal target, `ENTITY_CHANGE_BLOCK` meta, and explosion affected-list entries all covered.
   - `rolledBack`: tri-state (`null` no clause, true=1, false=0).
3. Verify DAO execution uses `PreparedStatement` and the compiled bind list (`AbstractJdbcDao.bind`) for query/count/purge.
4. For include/exclude semantics, prove the data contracts:
   - `Guardian.submitEntityChangeBlock` stores pre-change block in `target`, post-change block in `meta`.
   - `Guardian.submitExplosion` stores affected-list text in `target`.
   - `ExplosionAffectedList` format is `x:y:z=blockId[|meta[|base64BlockEntityNbt]],...`; LIKE patterns should include the `=` prefix and comma/pipe/end delimiters to avoid substring matches.
5. Treat `COLUMN_WHITELIST` carefully: in v1.3.8 it is structural/documentary because the compiler has no dynamic projection/order API. Do not call that an injection bug unless a user-controlled identifier is actually spliced; note it as future-facing hygiene only.

## Verification command

Targeted test run used for R07:

```bash
./gradlew -PbuildProfile=coreonly :core:test \
  --tests 'network.vonix.guardian.core.storage.QueryCompilerTest' \
  --tests 'network.vonix.guardian.core.query.X5RegressionTest'
```

Expected: `BUILD SUCCESSFUL`; QueryCompiler tests cover bind order and include/exclude SQL shape, X5 covers WorldEdit parser/compiler fail-closed behavior.

## Report shape for wave routes

If assigned a wave report, write only the assigned file under `.hermes/waves/<wave>/reports/R07-query-compiler-sql.md`. Keep the standard table even when clean, then add a `Verified clean` section with concrete path:line evidence and the exact verification command output summary. Verdict for this class is `PASS (0 P0/P1/P2)` when no binding or semantic defects are found.

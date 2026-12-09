# Shop negative cases and gates

## Provenance

Derived from the historical Vonix Shop review session `@session:default/20260817_071735_5801ce84`. The session reported complete builds and artifact inspection, but also identified missing dedicated-server, client/user-path, claim-coexistence, and exact OpenPAC evidence. Keep those gates separate.

## Required negative tests

### Authorization

- unauthenticated command or packet;
- wrong owner/staff role;
- shop removed or disabled;
- player outside range or wrong dimension;
- stale menu/sign/container version;
- claim denies the requested block/action.

Expected result: no value transfer, structured denial, audit entry.

### Item and money validation

- wrong item ID or component/NBT;
- count zero, negative, huge, or overflowed;
- price mismatch between client and server;
- insufficient balance;
- balance/ledger overflow;
- malformed persisted stock or balance;
- full destination inventory;
- disconnect during debit, delivery, or refund.

Expected result: no duplication or loss; confirmed effects are retained and unfinished effects are recoverable.

### Physical containers

- chest moved, replaced, broken, unloaded, or in another dimension;
- container contents changed between preview and commit;
- partial removal from a chest;
- restock into the wrong block or world;
- two buyers race for the final stock.

Expected result: revalidation, serialized/reserved transaction, or explicit reconciliation.

### Persistence and lifecycle

- restart after reserve but before commit;
- duplicate packet or retry;
- reload with old shop schema;
- orphaned shop binding;
- migration run twice;
- malformed saved stock state.

Expected result: idempotent migration, durable recovery state, and no silent reset.

## Acceptance matrix

| Gate | Evidence | Does not prove |
|---|---|---|
| focused domain tests | transaction rules and negative cases pass | loader/runtime behavior |
| per-cell Gradle build | exact cell compiles/packages | dedicated boot or user path |
| artifact inspection | metadata/classes/resources are present | claim coexistence |
| dedicated-server boot | exact candidate initializes | player interaction |
| client/user path | unchanged client performs purchase | broad version matrix |
| claim-mod test | exact adapter works in target stack | another claim-mod version |
| independent review | exact candidate inspected read-only | deployment authority |

## Report format

```text
Disposition: CANDIDATE | PASS | BLOCKED | FAIL
Cells: <exact matrix rows>
Shared tests: <pass/fail and command>
Artifacts: <primary JAR paths, bytes, SHA-256>
Runtime: <server/client/claim gates actually run>
Known gaps: <missing cells or unavailable evidence>
Effect authority: <none or separately named owner action>
```

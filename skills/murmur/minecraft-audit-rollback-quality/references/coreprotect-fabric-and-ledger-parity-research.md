# CoreProtect remake: Fabric and Ledger parity research

## Scope

Use this reference when a Minecraft audit compares a full CoreProtect remake with Fabric-specific logging projects. It preserves the September 5, 2026 research lesson without treating a single session’s result as permanent upstream truth.

## Evidence lanes

Keep these lanes separate:

1. **CoreProtect upstream** — the authoritative source/documentation baseline for the upstream project and its supported platform.
2. **CoreProtect Fabric** — any separately distributed Fabric implementation or edition. Verify its exact version, source, tests, and behavior independently.
3. **Ledger** — an independent Fabric logging/rollback project and useful ecosystem comparator, not proof of CoreProtect Fabric behavior.
4. **VonixGuardian** — the exact pinned candidate, supported loader/version cells, source tree, packaged artifacts, and runtime evidence.

If a separate CoreProtect Fabric implementation is not available for authoritative source-level inspection, mark its rows `UNVERIFIED`. Do not mark them `MISSING` merely because the main upstream repository lacks a Fabric module, and do not mark them `FULL` from landing-page or README language.

## Ledger families to check

Inventory these as separate feature rows:

- search, inspect, preview, rollback, restore, purge, status, player-history, and teleport commands;
- actor/player, action, object, world, radius/range, time, negation, pagination, and explicit `rolledback:true|false` query filters;
- first-seen/last-seen and player-oriented history behavior;
- entity mount and dismount actions;
- generic block-change/natural-change semantics;
- Fabric producer coverage for item pickup/drop, container/inventory changes, hopper transfers, falling blocks, item frames, projectiles, explosions, natural blocks, fluids, fire, portals, crops, cauldrons, sponges, signs, jukeboxes, lecterns, and entity state changes;
- custom client/server networking for inspect, search, purge, rollback, result actions, handshakes, and responses;
- extension registration for commands, action types/producers, database behavior, configuration, and integrations;
- database extension/API contracts;
- automatic configuration update/reload behavior and queue/batch/delay/purge/database settings.

For each row trace producer → delivery → persistence → query → preview/mutator → rollback/restore. A shared action enum, registered mixin, command node, or built JAR is not end-to-end proof.

## Recommended matrix fields

```text
FEATURE=<stable name>
SOURCE_LANE=COREPROTECT_UPSTREAM|COREPROTECT_FABRIC|LEDGER|VONIXGUARDIAN
STATUS=FULL|PARTIAL|MISSING|UNVERIFIED|INCOMPATIBLE
UPSTREAM_REVISION=<branch/tag/commit or documented limitation>
UPSTREAM_EVIDENCE=<file, test, or exact documentation section>
VONIX_EVIDENCE=<file/test/artifact or NONE>
RUNTIME_PROOF=PASS|FAIL|NOT_RUN|NOT_APPLICABLE
SCOPE_DECISION=<required, optional, or explicitly excluded>
NOTES=<behavioral difference or blocker>
```

## September 5, 2026 VonixGuardian comparison notes

The pinned candidate was `vg-2.0.1-itemframe-savepoint-20260904-v11` at commit `b9d77a6a0a654885fc5eafbacad2d4fd2e98b51e`.

The comparison identified these as missing or not yet proven in VonixGuardian:

- no verified Ledger-style player-history command;
- no verified `ENTITY_MOUNT`/`ENTITY_DISMOUNT` action pair;
- no verified Ledger-equivalent custom client networking protocol;
- no verified equivalent extension manager/SPI for command, action, database, or configuration extensions;
- no verified automatic file-watch configuration reload equivalent;
- generic block-change and the complete Fabric producer surface require explicit source/test mapping;
- existing CoreProtect-remake gaps remained in public API breadth, Fabric 1.18.2 chat/command producers, ClickHouse/DuckDB, WorldEdit/FAWE/Folia behavior, current metadata/event/control/rollback details, and complete nine-cell packaged/runtime evidence.

These findings are candidate-planning evidence, not release acceptance. Refresh them against the current upstream revisions and exact VonixGuardian candidate before implementation or publication.

## Reporting rule

Report source coverage, deterministic tests, packaged evidence, and live-runtime proof separately. State whether a feature is required by the owner’s remake contract or is an optional Fabric/client ecosystem enhancement. Never claim complete CoreProtect/Fabric/Ledger parity while required rows remain `PARTIAL`, `MISSING`, or `UNVERIFIED`.

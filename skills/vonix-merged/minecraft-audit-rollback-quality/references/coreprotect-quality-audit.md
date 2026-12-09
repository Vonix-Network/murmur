# CoreProtect-grade audit reference

## Official baseline

Use current official pages as the contract source:

- Commands: https://docs.coreprotect.net/commands/
- Configuration: https://docs.coreprotect.net/config/
- Database migration: https://docs.coreprotect.net/database-migration/
- Permissions: https://docs.coreprotect.net/permissions/
- Source: https://github.com/PlayPro/CoreProtect
- Paper event listeners: https://docs.papermc.io/paper/dev/event-listeners/

## Contract points captured during the audit

The official command documentation defines `/lookup`, `/rollback`, `/restore`, `/purge`, `/reload`, `/status`, `/consumer`, and `/migrate-db`, plus `near` and `undo`. Lookup supports user/time/radius/action/include/exclude filters, pagination, and hashtag flags. `#count` returns the number of rows rather than rendering a normal result page. Purge uses safety floors: the documented examples state that in-game purges cannot remove data newer than 30 days and console purges cannot remove data newer than 24 hours. Database migration requires a target backend and safe destination handling.

The official permissions documentation is the reference for command and scoped permission behavior. Do not infer parity from matching command names alone.

## Findings that became reusable gates

- A dirty candidate must be pinned independently of its base commit. Canonical session-pin hashing omits the top-level digest field; raw file SHA-256 is a different value.
- Source wiring, structural tests, compile success, packaged descriptors, and live server behavior are separate evidence classes.
- VonixGuardian's current candidate exposed a common rollback anti-pattern: enqueue asynchronous world mutations, mark all database rows rolled back, and close the batch before mutation completion. This is release-blocking for an audit/rollback system.
- Post-query permission filtering is insufficient. It leaks totals and breaks pagination; mutation permissions must constrain the plan before count/query/rollback.
- Parsed flags are not implemented flags. `#count` must bypass row querying/rendering; unsupported contexts should reject or explicitly ignore with a documented contract.
- A shared `submitStructureGrow` or `submitUsernameChange` API does not prove loader support. Count producer callsites across every loader cell and inspect packaged mixin metadata.
- Bounded in-memory queues prevent heap growth but can still silently lose forensic events. Require a durable spool/dead-letter or an explicit hard-fail/loss policy with alarms and recoverable IDs.
- JSONL side channels are often reduced and best-effort. Check append/flush/lock failures, action IDs, rollback state, NBT/state fidelity, and privacy redaction.
- Live runtime gates remain necessary for event injection, mixin reachability, cancellation ordering, NBT round trips, world mutations, restart recovery, and external JDBC backends.

## Suggested audit table

| Area | Minimum evidence | Release blocker if missing |
|---|---|---|
| Commands | registration + handler + negative/runtime tests | yes for mutation commands |
| Event coverage | producer callsite per cell + packaged mixin + live event | yes for advertised actions |
| Lookup | parser/compiler/DAO integration + count/paging permissions | yes |
| Rollback | completion-aware mutation outcome + DB state test | yes |
| Permissions | command, child, self/others, console/op/LP negative tests | yes |
| Queue | boundedness + drop accounting + durable loss policy | yes for forensic deployments |
| Storage | SQLite plus live external backend/migration evidence | yes for claimed backend |
| Runtime | booted server smoke and representative event-to-world proof | yes for release claims |

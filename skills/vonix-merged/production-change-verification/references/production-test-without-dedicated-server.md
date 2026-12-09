# Production-test workflow without a dedicated test server

## Use

Use this reference when a customer wants to validate an installed Minecraft/mod server directly on production because no disposable test server exists. It is a bounded production mutation workflow, not generic panel automation.

## Capability matrix

Do not begin mutation unless the live contract proves each required capability:

| Phase | Required evidence/capability | If absent |
|---|---|---|
| Target | Tenant-owned panel identifier and current server state | `BLOCKED:target` |
| Preflight | Disk limit, current disk usage, and conservative backup/test growth estimate | `BLOCKED:headroom` |
| Confirmation | Human/user-session confirmation bound to tenant, target, run id, scope, and expiry | `DENIED:no_confirmation` |
| Backup | Backup-create, status polling, and verifiable completion | `BLOCKED:backup-effector` |
| Retention | Durable run record plus retained backup note | `BLOCKED:backup-retention` |
| Boot | Bounded power control | `BLOCKED:power-effector` |
| Readiness | Fresh status/readiness observation, not only accepted power | `BLOCKED:readiness-effector` |
| Mod test | Bounded console/log and/or file-content evidence | `BLOCKED:mod-evidence` |
| Deployment | Upload/write and remote read-back, if files are to change | `BLOCKED:deployment-effector` |

A directory listing is inventory evidence only. It is not file-content read-back, upload capability, or proof that a mod loaded. Do not guess provider endpoints or substitute console commands for missing file/backup effectors.

## State machine

```text
DRAFT
 -> PREFLIGHTING
 -> PREFLIGHTED
 -> CONFIRMATION_REQUIRED
 -> CONFIRMED
 -> BACKUP_CREATING
 -> BACKUP_VERIFYING
 -> BACKUP_RETAINED
 -> BOOT_REQUESTED
 -> BOOTING
 -> MOD_TESTING
 -> RESTORING_INITIAL_STATE
 -> PASS
```

Any state may terminate as `BLOCKED`, `DENIED`, `FAIL`, `TIMEOUT`, or `AMBIGUOUS_UPSTREAM`. Persist each transition and bind it to one tenant, target, run id, idempotency identity, and candidate scope. Replays must return/resume the same run; they must not create a second backup or retrigger power.

## Confirmation binding

The confirmation is a separate authorization event. It must bind to:

- tenant and owned panel identifier;
- exact run id and requested test scope;
- initial observed state and preflight evidence digest;
- short expiry;
- authenticated confirmer identity.

Prefer a one-time challenge with exact typed text, for example:

```text
CONFIRM PRODUCTION TEST <panel_identifier> <challenge>
```

A tenant trust level of `act`, an agent-supplied string, or a previous unrelated confirmation is not a substitute. Confirmation never bypasses backup/headroom gates.

## Headroom gate

Use authoritative panel values and normalize units before arithmetic. A conservative gate is:

```text
free_after_expected_growth >= max(configured_min_free_bytes,
                                  disk_limit_bytes * 20%)
```

Expected growth must include the backup and any bounded test artifact/log growth. If disk limit, current usage, or growth cannot be established safely, stop. Do not claim a pass based only on a nominal plan disk size.

## Backup gate

Create the backup only after confirmation and passed headroom. Use a server-generated name containing the run id. Poll to a terminal status under a deadline. Verify the backup identifier, completion status, nonzero/valid size, and checksum when provided. Mark it retained and write a durable note containing run id, target, timestamp, scope, and retention intent. A backup request accepted, an item appearing in a list, or a worker report is not verified completion.

## Bounded boot/mod test

Record initial state. After `BACKUP_RETAINED`, issue one bounded start/restart and poll for fresh readiness. Require readable post-boot evidence such as the exact server-ready signature, mod-loader initialization, expected mod identifiers, and absence of fatal startup errors. Keep boot acceptance separate from mod acceptance. A power request accepted or process `running` state is not readiness; a timeout after an upstream effect may be `AMBIGUOUS_UPSTREAM`.

If the workflow changes files, require upload/write plus remote content read-back before boot. If those effectors are not wired, leave deployment and the whole production test blocked; do not use a console command or local filesystem copy as a substitute.

## Truthful outcomes

Use explicit machine outcomes:

- `PASS`: verified retained backup, observed readiness, and required mod evidence all passed.
- `FAIL_BOOT`: fresh startup evidence proves failure.
- `FAIL_MOD_SIGNATURE`: server booted but required mod evidence is absent/contradictory.
- `TIMEOUT`: bounded deadline expired with a known non-ambiguous state.
- `AMBIGUOUS_UPSTREAM`: an effect may have occurred but authoritative post-state cannot be established.
- `BLOCKED_MISSING_CAPABILITY`: required effector/evidence path is unavailable.
- `BLOCKED_HEADROOM`, `BLOCKED_BACKUP`, or `DENIED_NO_CONFIRMATION`: named gate did not pass.

Never return `{ok:true}` for an unwired effect or inferred result. Preserve the last known state and unresolved ambiguity for operator follow-up.

## Negative tests

At minimum test: missing/expired/mismatched confirmation; foreign target; missing disk fields; insufficient 20% headroom; backup-create unavailable; backup poll timeout; backup completed but retention note fails; duplicate run/idempotency replay; accepted power with no readiness; readiness with missing mod signature; fatal log signature; file listing without content read-back; and upstream timeout after a possibly applied power request.

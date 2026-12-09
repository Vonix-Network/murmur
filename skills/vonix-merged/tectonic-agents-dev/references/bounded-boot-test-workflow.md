# Bounded boot-test workflow reference

The Tectonic implementation uses a transport-neutral state machine in
`panel-mcp/src/panel_mcp/boot_test_workflow.py`.

## State/evidence contract

```text
created
  -> target_confirmed
  -> storage_preflight_passed
  -> backup_requested
  -> backup_verified
  -> backup_note_retained
  -> bounded_test_deployed
  -> boot_verified
  -> succeeded
```

Any missing or contradictory gate produces `blocked` or `failed`; it never advances
by inference. The final receipt must include tenant-owned target identity, target
class, requested change, operation/scope IDs, storage measurements, backup ID/hash/
size/readability/world identity/completion time, retention-note identity, bounded
test identity, and fresh boot/requested-change evidence.

## Capability boundary

The current Pterodactyl contract only has inventory, utilization, backup listing,
power, and allowlisted console. Backup creation, world archive verification, remote
file/deployment operations, and boot read-back remain separate effectors. Until
those are wired and independently live-tested, the correct outcome is
`blocked:effector`, not a success-shaped placeholder.

## Minimal parent gates

```bash
cd panel-mcp
PYTHONPATH=src:tests python3 -m pytest -q
PYTHONPATH=src:tests python3 -m py_compile $(find src -name '*.py')
```

These gates prove local policy behavior only. They do not prove a real tenant,
Pterodactyl panel, backup archive, production server, deployment, or Minecraft boot.

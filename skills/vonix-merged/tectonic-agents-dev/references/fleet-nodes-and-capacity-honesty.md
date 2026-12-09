# Fleet nodes, placements, and capacity honesty

Use when registering a fleet node, defining a plan/test node capacity, or
reasoning about placement admission. The `fleet_*` schema is built and the
placement engine is real — placement is scored against declared capacity, not
against hardware the control plane can see.

## Schema contract

`fleet_nodes` holds the **declared ceiling**; `fleet_placements` records what is
**actually allocated**. The engine keeps `capacity` and `allocated` as separate
`ResourceVector`s so `available()` can be computed honestly and admission can
fail closed instead of over-committing a host.

Key columns:

```text
fleet_nodes:  id uuid PK, name text CHECK(len 2..128), region text,
              state text CHECK(ready|cordoned|draining|maintenance|
                               expired_maintenance|offline),
              capacity_cpu_millis bigint >=0,
              capacity_memory_bytes bigint >=0,
              labels jsonb, created_at, updated_at

fleet_placements: state CHECK(reserved|starting|running|releasing|released|
                              cancelled|expired|fenced),
                  requested_cpu_millis, requested_memory_bytes,
                  storage_class CHECK(local_nvme|block|remote_filesystem),
                  fencing_token bigint >0, lease_expires_at, version
```

A node is schedulable **only** in `ready`; `maintenance` is non-schedulable by
design so placement scoring fails closed without depending on the maintenance
command processor.

## Immutability and ownership (do not fight these)

Two hardening properties will block naive cleanup. Both are deliberate:

1. **`fleet_node_heartbeats` has a BEFORE DELETE trigger** that rejects deletes,
   while `fleet_nodes` declares `ON DELETE CASCADE` onto it. The cascade can
   therefore never fire, so **deleting a fleet node through the normal path is
   structurally impossible**. Heartbeat rows are audit evidence.
2. **Security evidence tables are owned by a separate role**
   (`tecton_fleet_security`) from the main admin role (`tecton_admin`). The
   admin role is not the table owner for `fleet_node_heartbeats` /
   `fleet_node_certificates` and cannot tamper with them.

**Retire a node by setting `state='cordoned'`, never by disabling a trigger or
erasing the row.** Cordon removes it from scheduling and preserves the audit
trail. If a node was created in error, cordon it and stamp a superseded label:

```sql
-- scoped example; run via the registration tool rather than ad hoc
UPDATE fleet_nodes
   SET state = 'cordoned',
       labels = labels || '{"superseded":"true"}'::jsonb,
       updated_at = now()
 WHERE id = '<uuid>';
```

`DELETE FROM fleet_nodes` will fail with `permission denied for table
fleet_node_heartbeats` even when zero dependent rows exist — that error is the
trigger firing on the cascade path, not a missing grant. Do not respond by
disabling the trigger on a live database.

## Checking DELETE / ownership questions

```bash
# who owns the fleet tables
sudo -u postgres psql -d <db> -tAc "SELECT tablename, tableowner FROM pg_tables \
  WHERE tablename LIKE 'fleet_%' ORDER BY tablename"

# non-internal triggers on a table
sudo -u postgres psql -d <db> -tAc "SELECT tgname, pg_get_triggerdef(oid) \
  FROM pg_trigger WHERE tgrelid='fleet_node_heartbeats'::regclass AND NOT tgisinternal"

# FK actions from fleet_nodes
sudo -u postgres psql -d <db> -tAc "SELECT conname, pg_get_constraintdef(oid) \
  FROM pg_constraint WHERE confrelid='fleet_nodes'::regclass AND contype='f'"
```

## Capacity honesty

Declared capacity is a **plan record**, not a hardware warranty. A node may
legitimately declare a plan size the host does not physically hold — for example
a test node sized to a plan tier — but that must be *visible* to any later
audit.

Rules when declaring capacity:

- Compare against **both** installed RAM (`MemTotal`) **and** currently
  available memory (`MemAvailable`). On a shared host, used memory is already
  committed to other services; installed RAM alone is the wrong benchmark.
- Read the real numbers from `/proc/meminfo`, not from a `free -h` glance:

```bash
awk '/^MemTotal:|^MemAvailable:|^SwapTotal:/ {printf "%s %.1f GiB\n", $1, $2/1048576}' /proc/meminfo
```

- Capacity above either benchmark must be refused by default, and permitted
  only with an explicit oversubscribe flag that **stamps the node** so the
  distinction survives:

```text
labels.oversubscribed = "true"
```

- Report it plainly: the placement engine *will* schedule against a declared
  capacity, so an oversubscribed node is a scheduling risk, not a cosmetic
  label. Never present declared capacity as deliverable memory.
- Zero swap on the host is a material fact — note it when a refusal cites
  available memory, because there is no slack to absorb a transient spike.

## Registration tooling

The fleet schema, placement engine (`fleet_placement.rs`: `NodeCapacity`,
`Admission`, `PlacementPolicy`, `ReserveRequest`), and `/admin/fleet/*` routes
exist, but node *registration* was not wired — the fleet TUI is read-only
("Read registered nodes"). Register nodes through an admin-side script rather
than ad hoc SQL so the capacity guard and read-back are always applied.

Required properties for any registration path: idempotent upsert keyed on node
id, read-back after write, validation of `state` against the allowed set, the
dual-benchmark capacity guard, and **no delete command** (see immutability
above).

## Pitfalls

- Treating `free -h` "available" as total RAM, or "total" as usable — check both
  and use `/proc/meminfo` for the numbers you act on.
- Creating a node before the capacity guard is correct, then discovering you
  cannot delete it. Cordon instead; verify the guard on a throwaway name first.
- Disabling an evidence-integrity trigger to make cleanup convenient. That
  destroys exactly the property the trigger exists to protect.
- Assuming `sudo -u postgres` is a superuser for every table. Table ownership
  and RLS grants still apply.

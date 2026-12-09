# Loot-table runtime diagnostics

Use this reference when repeated crate/chest/entity-loot interactions produce no expected reward.

## Minimum pin

Record:

- Minecraft version, loader/version, Java major, modpack/world/server identity;
- exact number of successful openings, not the number of stacks merely held;
- exact loaded JAR path and SHA-256 from boot/mod-discovery evidence;
- loot source ID/type and the time window;
- expected reward item ID, NBT/provenance marker, and per-trigger chance;
- whether the observation is server-side inventory/loot evidence or only a client visual report.

## Probability check

For independent per-trigger chance `p` and `n` verified openings:

```text
expected rewards = n * p
P(zero rewards) = (1 - p) ** n
```

Run the arithmetic through a tool, not mental math:

```bash
python3 - <<'PY'
import math
n = 320       # replace with verified successful openings
p = 0.05      # replace with the verified loaded-table chance
print({"openings": n, "expected": n * p, "zero_probability": (1 - p) ** n})
PY
```

Do not use the calculation as proof that the implementation is broken. Use it to choose the next branch: a plausible zero result keeps probability in scope; an extremely unlikely zero result makes artifact, event, table-ID, or bypassed-path checks the priority.

## Resource ownership and collision scan

When a pool is missing, empty, or appears globally buffed, audit resource ownership before changing the loot consumer. Minecraft resource loading selects one file for a duplicate namespace/path; it does not merge JSON from multiple mods.

1. Enumerate every exact loaded JAR and external datapack contributing `data/*/loot_tables/**/*.json`.
2. Build a path-to-archive map and flag duplicate paths, especially across base mods and variant/add-on mods.
3. Parse each duplicate copy and compare pool count, entry count, weights, nested `minecraft:loot_table` references, item IDs, and functions.
4. Reconcile the effective winner against the fresh reload/validation log. A validation error naming a nested table is evidence about the selected copy, not proof that every copy is broken.
5. Repair ownership with a server datapack overlay, a source-controlled companion, or a version-aligned dependency set. Do not edit a third-party JAR in place and do not use a broad Mixin to hide a resource collision.

A compact archive scan can be rerun from the pinned pack root:

```bash
python3 - <<'PY'
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile
root = Path('/absolute/pack/root')
paths = defaultdict(list)
for jar in sorted((root / 'mods').glob('*.jar')):
    with ZipFile(jar) as z:
        for name in z.namelist():
            if name.startswith('data/') and '/loot_tables/' in name and name.endswith('.json'):
                paths[name].append(jar)
for name, owners in sorted(paths.items()):
    if len(owners) > 1:
        print(name)
        for owner in owners:
            print('  ', owner)
PY
```

Do not call a selected variant “buffed” until its effective JSON is compared with the intended canonical table; a replacement with more pools can create the symptom without Lootr changing any weights.

## Exact artifact inspection

Inspect the exact artifact that the runtime boot loaded, not only the source checkout:

```bash
JAR=/absolute/path/to/loaded.jar
sha256sum "$JAR"
python3 - <<'PY'
from zipfile import ZipFile
from pathlib import Path
jar = Path('/absolute/path/to/loaded.jar')
required = {
    'path/to/production/Class.class',
    'data/<namespace>/loot_tables/<path>.json',
    'META-INF/mods.toml',
}
with ZipFile(jar) as z:
    names = set(z.namelist())
    missing = sorted(required - names)
    print({"missing": missing, "artifact_entries": len(names)})
    if missing:
        raise SystemExit(1)
PY
```

A source resource, accepted pin, or historical build hash is provenance only until it matches the boot-loaded artifact.

## Table-ID reconciliation

Compare the injected IDs against the actual runtime table IDs using the same namespace and path spelling. Check all of these separately:

- the loader/event registration path and event bus;
- the table IDs that the mod actually loads for the crate/chest/block;
- the referenced reward table resource;
- the item IDs and NBT/provenance functions in that resource;
- the dependency/mod versions that own those IDs.

A log containing a similarly named table, a parse warning in an unrelated table, or a source constant that is never reached is not positive evidence for the user path. Historical logs must be labeled with their boot timestamp, Java/loader cell, and loaded artifact identity before use.

## Path split

Keep these claims separate:

- **Loot generation:** the crate/chest/entity interaction selects a reward.
- **Item transfer:** the selected reward reaches an inventory or item entity.
- **Post-transfer effect:** a marker is consumed, a firework plays, or another handler reacts.

Test and report each boundary independently. A positive post-transfer effect is not proof that every crate table is wired, and a valid table resource is not proof that its load event or injected pool is active.

## Minimum A/B evidence

Prefer a fresh disposable runtime or a server-side diagnostic that does not mutate production:

1. boot the exact artifact and record the loaded JAR hash;
2. open a known covered loot source and capture the server-side result/item NBT;
3. inspect the effective table or a bounded load trace showing the injected pool;
4. repeat with the exact artifact absent or the hook disabled;
5. compare the result and preserve both logs.

If the exact server-side opening count, loaded JAR identity, or table-load evidence is unavailable, report `UNVERIFIED_RUNTIME_PATH` rather than claiming either normal luck or a code defect.

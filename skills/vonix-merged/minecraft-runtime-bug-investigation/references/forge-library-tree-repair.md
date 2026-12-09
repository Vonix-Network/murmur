# Forge launch-library tree repair

Use this recipe when a Forge server fails during ModLauncher/bootstrap or before the first `Forge mod loading` line.

## 1. Pin the comparison

Use a known-good runtime with the exact same:

- Minecraft version;
- Forge version and mappings;
- Java major/runtime lane;
- launcher layout and `unix_args.txt` contract.

Do not compare against a merely similar pack or a newer installer. Preserve the target world and configuration; this procedure is for the `libraries/` tree only.

## 2. Compare manifests, not just filenames

Set `TARGET` and `REFERENCE` to absolute paths, then run:

```bash
python3 - <<'PY'
from pathlib import Path
import hashlib, os

roots = {"target": Path(os.environ["TARGET"]), "reference": Path(os.environ["REFERENCE"])}
files = {}
for label, root in roots.items():
    files[label] = {
        p.relative_to(root).as_posix(): p
        for p in root.rglob("*")
        if p.is_file()
    }

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

for rel in sorted(set(files["reference"]) - set(files["target"])):
    p = files["reference"][rel]
    print("MISSING", rel, p.stat().st_size, sha(p))
for rel in sorted(set(files["target"]) - set(files["reference"])):
    p = files["target"][rel]
    print("EXTRA", rel, p.stat().st_size, sha(p))
for rel in sorted(set(files["target"]) & set(files["reference"])):
    a, b = files["target"][rel], files["reference"][rel]
    if a.stat().st_size != b.stat().st_size or sha(a) != sha(b):
        print("DIFFERENT", rel, "target", a.stat().st_size, sha(a), "reference", b.stat().st_size, sha(b))
PY
```

Export the variables explicitly, for example:

```bash
export TARGET=/absolute/path/to/server/libraries
export REFERENCE=/absolute/path/to/known-good/libraries
```

Inspect the `unix_args.txt` classpath and confirm that every referenced SRG, `extra`, Forge server, and dependency JAR exists under the target tree. Do not infer completeness from a successful `java -version` or from a Java-17 launch.

## 3. Restore only exact missing files

For each `MISSING` entry, verify that the reference path belongs to the pinned runtime, then copy it into the target without replacing unrelated files:

```bash
install -D -m 0644 "$REFERENCE/<relative-path>" "$TARGET/<relative-path>"
```

Preserve the server's expected owner/group after the copy. Do not edit third-party JARs, rebuild a replacement under the same filename, or remove `EXTRA`/`DIFFERENT` entries until a separate compatibility decision authorizes that change.

Re-run the manifest comparison. Acceptance of the repair requires zero missing entries and zero content differences for the compared tree; extra files require an explicit explanation.

## 4. Verify the packaged runtime

Use a fresh, disjoint probe root. Stage the exact production `mods/`, repaired `libraries/`, and relevant configs; use a fresh log directory, fresh world unless retained-world behavior is the test, and a bounded unused port. Do not reuse stale logs, PID/FIFO files, `Done` sentinels, or hard-coded paths from an earlier probe.

Capture these gates separately:

1. ModLauncher starts with the pinned Java/runtime.
2. Forge reaches `Forge mod loading` for the pinned version.
3. The full exact mod set is discovered.
4. The server reaches a real `Done (...)` line.
5. The process accepts a clean stop and emits all-dimension save completion.
6. No `Class.forName`, `CommonServerLaunchHandler`, missing-class, or launch-classpath error remains.

A `Done` line from a no-mod or partial-mod probe proves only the reduced probe. A successful Java pin or source-present library is not runtime acceptance.

## 5. Report the boundary

Report the missing/different library paths, their verified hashes, the exact runtime comparison, and the disposable boot markers. Keep post-boot entity, datapack, resource, or config warnings as separate findings; do not claim the library repair fixed unrelated gameplay errors without a matching user-path test.

# Mod internals probes

Reusable, read-only probes for deciding what a *third-party mod JAR* actually does when no source repository is available. Pure stdlib — no `unzip` binary, no decompiler, no network.

Use this before proposing a patch to a third-party mod. It answers mechanism and side questions (which side must install it, whether it can be patched server-only, whether a listed config key really exists) without a single edit.

## Read the JAR as a ZIP

`unzip` is frequently absent on these hosts; do not shell out for it.

```python
import zipfile, re
z = zipfile.ZipFile(jar)
names = z.namelist()
# class inventory, filtered to a domain
print([n for n in names if re.search(r'arena|instance|summon', n, re.I)])
# non-class payload: data/, assets/, mixin configs, mcmeta
print([n for n in names if not n.endswith('.class')])
```

The non-class payload is the fastest read of a mod's shape: `data/<ns>/dimension/*.json` means custom dimensions; `data/<ns>/structures/*.nbt` means authored arena/structures; a total absence of `*.mixins.json` means the mod hooks public Forge events only and has **no bytecode-patch collision surface**.

## Durations and thresholds from class constants

A constant-pool scan recovers named numeric tuning values without decompiling. Filter to the fields you recognize from the `javap` output.

```python
import struct
def const_ints(data):
    idx = 8
    cpcount = struct.unpack('>H', data[idx:idx+2])[0]; idx += 2
    ints, i = [], 1
    while i < cpcount:
        tag = data[idx]; idx += 1
        if tag == 3:   ints.append(struct.unpack('>i', data[idx:idx+4])[0]); idx += 4
        elif tag == 4: idx += 4
        elif tag in (5, 6): idx += 8; i += 1        # long/double take two slots
        elif tag in (7, 8, 16): idx += 2
        elif tag in (9, 10, 11, 12, 17, 18): idx += 4
        elif tag == 15: idx += 3
        elif tag == 1:
            l = struct.unpack('>H', data[idx:idx+2])[0]; idx += 2 + l
        else: break
        i += 1
    return ints
```

Ticks-to-time: `N/20` seconds, `N/1200` minutes. Forge/MCreator separates tuning constants from code constants, so a small int set (e.g. `[2000, 100, 4000, 6000, 60, 20]`) is usually spacing / radius / capacity / hold-ticks / grace / coverage — not magic numbers to reason about loosely. Cross-name them against the `javap -p -v` field table before quoting any of them.

## Which side must install the mod

This decides whether a defect can be patched server-side at all. Never infer it from the mod's name, its reputation, or which side reported the symptom.

| Signal | Meaning |
|---|---|
| `displayTest = "IGNORE_SERVER_VERSION"` in `mods.toml` | Server-only mod; clients need not install it |
| No `displayTest` key | Forge defaults to `MATCH_VERSION` — **client version must match exactly** or the client is refused |
| `@EventBusSubscriber(value = Dist.CLIENT)` | Real client render path exists |
| `Clientbound*Packet` / `NetworkDirection.PLAY_TO_CLIENT` | Server drives a client UI or visual |
| `assets/` textures + a `*Screen`/`*GUI` class | Client UI exists and must be shipped |
| Only `FMLCommonSetupEvent`, no `FMLClientSetupEvent` | Common wiring only; does **not** by itself mean server-only |

Confirm side markers from the constant pool rather than from the class name — a class named `ClientX` proves nothing on its own, while the literal `Dist` / `CLIENT` pair inside `RuntimeVisibleAnnotations` does.

**Consequence for repairs:** a dual-side mod with default `displayTest` cannot be fixed by patching only the server artifact. Every player would need the modified jar, which is a redistributable-client-artifact decision, not an ops decision. When that is the case, reporting "update to the newer upstream build if the defect is fixed there" is the *stronger* recommendation, and a mixin/companion patch is the weaker one.

## Known API classes here (`javap -p -c -classpath <extracted-dir> <fqcn>`)

- `javap` works on a plain extracted directory — no JAR on the classpath needed.
- Prefer `javap -p` (method list + signatures) first to find the relevant private static handler, then a targeted `-c` disassembly of that one method.
- Read **call order**, not just call presence: a guard that loads the caller's identity and then scopes a search to that identity is instance-aware; a guard that consults a single global map is not. The distinction is the whole diagnosis.
- `strings` on a single class file is the cheapest first probe for referenced config keys and target classes.

## Editing third-party jars

**Do not hand-patch class files with hex edits or a partial constant-pool rewrite.** The UTF-8 constant must be inserted into the pool *and* the pool count, method length, and any `LineNumberTable`/`StackMapTable` offsets updated consistently. A naive byte splice yields a corrupt jar that fails at load — which then gets misread as a second, unrelated defect. If a fork is genuinely justified, build it from source or with a proper bytecode library, and verify the artifact loads before drawing any conclusion from it.

## Config-key existence

Before reporting that a mod "has no config for X", grep the shipped `config/` and `defaultconfigs/` trees for the key name and any near-miss spelling. A config option that exists in the author's template can be dropped from the build, and a key recalled from a wiki or an older version may not be present in the installed one — verify against the artifact on disk, not against memory.

## Compare the exact runtime path across versions

When a newer JAR is available, compare the exact entrypoints that handle the symptom instead of relying on the release number or a whole-JAR diff.

```python
import zipfile, hashlib, os
old = zipfile.ZipFile(old_jar)
new = zipfile.ZipFile(new_jar)
for name in [
    'com/example/ServerboundActionPacket.class',
    'com/example/ActionGate.class',
]:
    a, b = old.read(name), new.read(name)
    print(name, len(a), len(b), hashlib.sha256(a).hexdigest(), hashlib.sha256(b).hexdigest())
```

Then extract both versions and disassemble the same methods:

```bash
javap -p -c -classpath /path/to/extracted-old fqcn > old.txt
javap -p -c -classpath /path/to/extracted-new fqcn > new.txt
diff -u old.txt new.txt
```

Normalize constant-pool reference numbers before interpreting a diff. A changed class hash or line-number table is not proof of changed behavior. Record the actual semantic delta: changed guard, changed target coordinates, changed instance ID source, changed packet field, or only teleport/cleanup handling. If the exact admission packet and summon target path are unchanged, report the newer release as **not demonstrated to fix the incident**, even when unrelated runtime changes exist.

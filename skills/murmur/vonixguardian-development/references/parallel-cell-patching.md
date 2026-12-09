# Parallel Multi-Cell Patching in VonixGuardian

VG's monorepo has 4 MC-version × loader cells that are byte-similar in
their event handlers and command surface. A single perf/audit finding
usually applies to 3–8 cells at once. Doing 8 individual `patch` calls
is slow and error-prone; a single Python-heredoc pass with a strict
"before must appear exactly once" invariant per file is safer.

## When to use

Any change that must land identically in ≥ 3 cells:
- `ForgeEvents.java` / `NeoForgeEvents.java` (event handler cells: 3
  forge + 1 neoforge).
- `GuardianCommands.java` (command cells: 4 forge/neoforge + 4 fabric = 8).
- `ForgeBootstrap.java` / `FabricBootstrap.java` boot wiring.
- `ForgeAttributionResolver.java` / `FabricAttributionResolver.java`.

Do NOT use this pattern for cell-specific fixes (e.g. a 1.19.2-only
Registry vs BuiltInRegistries divergence) — go per-file with `patch` there.

## Recipe

Use a heredoc-driven Python script with `str.count(before) == 1` per file:

```python
python3 <<'PYEOF'
import sys
files = [
    "/tmp/vg-<wave>-wt/mc-1.21.1/neoforge/.../ForgeEvents.java",
    "/tmp/vg-<wave>-wt/mc-1.20.1/forge/.../ForgeEvents.java",
    "/tmp/vg-<wave>-wt/mc-1.19.2/forge/.../ForgeEvents.java",
    "/tmp/vg-<wave>-wt/mc-1.18.2/forge/.../ForgeEvents.java",
]
before = '''<verbatim old snippet — must be identical byte-for-byte across all cells>'''
after  = '''<verbatim new snippet with your fix>'''
for path in files:
    with open(path) as f: s = f.read()
    c = s.count(before)
    if c != 1:
        print("COUNT ERR", path, c); sys.exit(1)
    s = s.replace(before, after, 1)
    with open(path, "w") as f: f.write(s)
    print("OK", path)
PYEOF
```

Rules:
1. `count == 1` is the safety net — if a cell has drifted (e.g. one
   cell already carries the fix, or a whitespace difference broke the
   match), the script aborts BEFORE writing anything. Rerun with a
   trimmed snippet if the cell has drifted.
2. Snippet must be verbatim including leading spaces (Python `'''`
   heredoc preserves them). Do NOT normalize indentation.
3. If the snippet contains version-specific tokens (e.g. `p.level()` in
   1.20.1+ vs `p.level` in 1.18.2/1.19.2), split into two invocations
   with two different before/after pairs — or do that call site
   per-file.
4. Always print `OK <path>` per file at end so you have a receipt.

## Pitfalls

- **Bash heredoc "syntax error" noise**: parens in your Python string
  literals (comments like "see (X)") can make bash prescanning
  complain BEFORE the heredoc is passed to python3. The heredoc still
  runs correctly — verify by looking for the `OK <path>` lines in
  output, not by trusting bash's stderr.
- **Version-token drift**: 1.18.2/1.19.2 use `p.level` (field);
  1.20.1+ use `p.level()` (method). BuiltInRegistries vs Registry.
  Split the pass when you touch a line containing either.
- **Test files under CC1 territory**: check the assigned prompt for a
  `Do NOT touch` list before writing multi-file changes. Test files
  and `GuardianConfig.java` shim ctors are frequently CC1-owned during
  parallel perf waves.

## Cross-cell ports are NOT always byte-identical (structural divergence)

The `count==1` verbatim-replace pattern assumes cells share the same
handler shape. That holds for most event/command surface, but some
features are wired through **different mechanisms per cell**. Before
porting a feature (e.g. C2 fire-causer) by copying a reference cell's
diff, confirm the target cell has the same capture path — a search for
the submit calls (`submitBurn`/`submitIgnite`/`submitEntityChangeBlock`)
tells you fast.

Known divergence — fire capture:
- **1.21.1/neoforge**: fire flows through a mixin bridge
  (`NeoForgeMixinBridge.fireBurn`/`fireIgnite` → `submitBurn`/`submitIgnite`).
  C2 wiring lives in `resolveFire()` inside that bridge.
- **1.18.2/forge (Z2)**: NO fire mixin bridge. Fire is captured in
  `ForgeEvents` via `BlockEvent.NeighborNotifyEvent` → `classifyAndSubmit`
  (fire→air = BURN, any→fire = IGNITE) plus a fresh-fire IGNITE branch in
  `onNaturalBlockNeighborNotify`. Porting C2 here means adding
  `resolveFire()` + a `FireCauserResolution` carrier to `ForgeEvents`,
  threading `Level level` into `classifyAndSubmit` (it only had
  `worldId`+`pos`), and wiring all 3 submit sites — NOT copying the
  bridge diff. See `references/vg-1.3.3-z2-forge-natural-blocks.md`.

When porting, adapt loader accessors too: `VonixGuardianNeoForge.guardian()`
→ the target cell's `g()`/`VonixGuardianForge.guardian()`; keep the core
API calls (`fireCauserMemory().record(...)`,
`UniversalAttribution.resolveFireCauser(...)`, `FireCauser.verdict` =
`FireVerdict.{SUPPRESS,PAIR,PASSTHROUGH}`) identical — those live in
`:core` and are loader-agnostic.

## Verification

After patching, always:
```
grep -c "<distinctive new symbol>" <all touched files>
```
All cells should return the same count. Then compile per profile:
```
./gradlew -PbuildProfile=coreonly :core:compileJava
./gradlew -PbuildProfile=forgeonly :mc-1.18.2:forge:compileJava :mc-1.19.2:forge:compileJava :mc-1.20.1:forge:compileJava :mc-1.21.1:neoforge:compileJava
```

### `-PbuildProfile=all` fails at configure time (fabric-loom conflict)

Do NOT reach for `all` to "verify everything at once". Per settings.gradle,
`all` includes every Fabric cell and reliably aborts at **configuration
time** (before any compile) with:
```
class ...loom...BuildSharedServiceManager$Inject cannot be cast to
class ...loom...BuildSharedServiceManager
```
This is the known fabric-loom cross-version classloader conflict, a design
property of the multi-cell build — NOT an environment break, and it will
not go away on retry. `forgeonly` exists precisely to sidestep it while
still covering every forge+neoforge cell. If a task explicitly demands the
`all` profile: report the loom conflict as a **BLOCKER**, cite the
`forgeonly` mapping (from settings.gradle's own comments), STILL apply the
edits, and prove them with a `forgeonly` compile tail. `coreonly` is the
metadata/`printVersion` fast path.

## Also see

- `scripts/apply-forge-patches.py` — a template Python script showing
  the whole invocation pattern (multi-snippet, multi-file, guarded).

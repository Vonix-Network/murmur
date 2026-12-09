# Multi-file union-merge for shared JSON + Java bridge files

When a wave of N parallel subagents each adds entries to the same **shared, structured** file — mixin registry JSONs, cross-cell bridge Java files, sentinel/enum registries — every merge after the first hits `add/add` or `content` conflicts on the same file. `.gitattributes merge=union` only works for **line-append** files (PERF-NOTES, CHANGELOG unreleased sections). For structured files you need a semantic union.

This pattern was proven on the VonixGuardian v1.3.0 → v1.3.1 wave (2026-07-03): 8 parallel subagents each added their own mixins to `vg.mixins.json` × 4 fabric cells + `vg-neoforge.mixins.json`, plus their own dispatcher methods to `NeoForgeMixinBridge.java`. Standard git merge conflicted on every file after the second wave; the union-merge script resolved all of them deterministically in one pass.

## When to use

- Parallel subagents add distinct entries to the SAME shared registry file
- The file has structure (JSON with an array, Java with distinct method blocks)
- The additions from each subagent are semantically independent (no cross-cutting logic between them)
- Standard `merge=union` git attribute would produce broken output (duplicate braces, invalid JSON, uncompilable Java)

Do NOT use for source files where the additions could semantically conflict (e.g. two subagents both add a method with the same name but different bodies). The script assumes disjoint additions.

## The recipe

Save `scripts/merge-union.py` in the repo under `.` or wherever your parent orchestrator runs from. It handles two file types:

### 1. JSON mixin registries (`vg.mixins.json`, plugin config lists, etc.)

Parses both sides as JSON, unions the specified array field (e.g. `mixins`), sorts + dedups, keeps OURS for everything else. Deterministic ordering means no diff churn on subsequent merges.

### 2. Java bridge files (`FabricMixinBridge.java`, `NeoForgeMixinBridge.java`, `EntitySentinel.java`)

Extracts new **imports**, new **public static constants**, and new **public static methods** that theirs added but ours doesn't have, then splices them into ours:

- Missing imports appended after the last existing `import` line.
- Missing constants appended after the last existing import block (before class body starts). **See critical pitfall below.**
- Missing methods appended before the class's final closing brace.

## Critical pitfall — frozen registry sets

Many Java registries use this pattern:

```java
public static final Set<String> ALL;

static {
    LinkedHashSet<String> s = new LinkedHashSet<>();
    s.add(CREEPER);
    s.add(TNT);
    // ...
    ALL = Collections.unmodifiableSet(s);
}
```

The union-merge script correctly injects the new constant (`public static final String PORTAL = "#portal";`), **but does NOT add `s.add(PORTAL);` to the static block**. The class compiles but `Sentinel.ALL` is silently incomplete. This is caught only by tests that iterate `ALL` or by the SHARED-CONTRACTS pattern.

**Mitigation:** after running union-merge on a file that has an `ALL` / `values()` / registration static block, grep for the new constant names in that block and manually add missing entries:

```bash
python3 /root/vg-overnight/merge-union.py
# manual verification for frozen registries
for CONST in PORTAL HOPPER COMMAND FLUID; do
  if grep -q "public static final String $CONST" core/**/Sentinel.java && ! grep -q "s.add($CONST)" core/**/Sentinel.java; then
    echo "MISSING FROM ALL: $CONST"
  fi
done
```

Add each missing entry to the static block via `patch` before rebuilding.

## Critical pitfall — constant injection placement

The first version of my script inserted new constants **before the class opening brace** (as top-level syntax errors: `class, interface, enum, or record expected`). The script now correctly searches for the FIRST existing sibling declaration inside the class body and injects there, but if the target file has an unusual structure (e.g. no other constants before the target insertion point), verify with a syntax check before assuming the merge succeeded.

Always run the syntax check as the union-merge script's caller:

```bash
python3 scripts/merge-union.py && ./gradlew :core:compileJava 2>&1 | grep -E 'error:' | head -5
```

Any output from the grep means a manual fixup is needed before proceeding.

## Critical pitfall — Guardian.java (shared hot file) loses semantic additions

When Wave N+1 has multiple subagents ALL adding methods/fields to the same hot file (e.g. `Guardian.java`), even the union-merge script can lose additions because git's 3-way merge for `.java` picks one side wholesale for a hunk. Session example: X6's shutdown reorder + X7's `tntPrimeMemory` field both edit the same `Guardian.java` shutdown block. During merge, X6 won the hunk, silently dropping X7's `this.tntPrimeMemory = new TntPrimeMemory()` in the constructor and the `tntPrimeMemory()` accessor.

**Detection:** immediately post-merge, compile the loader cell that depends on the lost additions. In the session, `mc-1.21.1:neoforge:compileJava` failed with `cannot find symbol: method tntPrimeMemory()` — that's the signal.

**Fix:** extract the lost side's diff against base and re-apply:

```bash
# Extract X7's Guardian.java changes vs the pre-X7 base
git diff <base-sha> feature/v1.3.1-x7-tnt-prime -- core/src/main/java/.../Guardian.java > /tmp/x7-guardian.patch

# Apply with 3-way merge to handle X6's context shift
git apply --3way /tmp/x7-guardian.patch
# Resolve any resulting conflicts manually via patch tool, then commit as fix:
git commit -m "fix: Guardian.java — re-inject X7 tntPrimeMemory field + accessor (lost in X6 merge)"
```

**Prevention going forward:** when planning the wave, declare in NIGHTSHIFT.md which subagents share hot files, and merge them adjacent (not separated by others). If two subagents MUST touch Guardian.java, merge them consecutively so a single conflict resolution covers both — instead of X6 landing clean and X7 silently dropping.

## Full script

See `scripts/merge-union.py` in this skill. It:

1. Reads `git diff --name-only --diff-filter=U` to find conflicted files.
2. For each `.json` file: reads both sides via `git show :2:` / `:3:`, parses as JSON, unions the `mixins` field (configurable), writes back.
3. For each `.java` file: extracts missing imports/consts/methods from theirs, splices into ours.
4. Prints a validation summary; any remaining conflict markers or missing frozen-registry entries are surfaced.

Invocation is idempotent — safe to run multiple times against the same conflict state.

## Session data point

VonixGuardian v1.3.1 X-β wave, 8 parallel subagents, 2026-07-03:

- 6 conflicted files after first merge attempt: 4 fabric `vg.mixins.json`, 1 `vg-neoforge.mixins.json`, `NeoForgeMixinBridge.java`.
- Union-merge script resolved all 6 in one run.
- One follow-up manual fix required for the Sentinel registry ALL static block (see pitfall above).
- One follow-up manual fix required for Guardian.java lost method (see Guardian.java pitfall above).
- Total merge-resolution time: ~5 minutes vs an estimated 30+ minutes of hand-editing conflict markers.

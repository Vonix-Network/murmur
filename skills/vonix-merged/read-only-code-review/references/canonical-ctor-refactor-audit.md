# Auditing a Canonical-Constructor Refactor for Sub-Record Leaks

Use when reviewing a release that claims to have "fixed a widened-config plumbing hole" — i.e. moved all call sites onto a canonical N-arg constructor after adding fields — and you need to verify the fix is actually complete.

The prototypical mistake: the outer record's canonical constructor is threaded correctly at every call site, but an *inner* sub-record is still rebuilt via its own backward-compat overload that defaults a field. The outer thread is intact, the sub-record reverts silently, and the next `save()` persists the reverted value.

## Quick recipe

Given a top-level record `Config` and any sub-record `Config.Sub` that gained a field in the same or an earlier release:

1. **Enumerate the sub-record's constructors.**

   ```bash
   grep -n "public [A-Z][a-zA-Z]*(" path/to/Config.java
   # Look for anything like:
   #   public LogFile(boolean enabled, String directory, boolean gzipRotated, int retentionDays)
   # sitting next to the canonical
   #   public record LogFile(..., boolean forceSyncOnFlush)
   ```

   Every backward-compat overload is a landmine.

2. **Grep for every constructor call.**

   ```bash
   grep -rn "new Config.Sub(" --include="*.java"
   ```

   Include tests only if they persist state or feed the loader; pure test-doubles using compat overloads are fine.

3. **Compare arity at each call site.** Any `new Config.Sub(4-arg)` where the canonical is 5-arg is a candidate leak. Exception: legitimate backfill helpers in the loader that explicitly re-thread the missing field from the fresh object.

4. **Trace the leak to disk.** Ask: does the call site's result feed a `save()` / `write()` / `persist()` path? If yes, this is a **P1 regression** — the operator's value on disk gets rewritten. If it only lives in an in-memory transformation that's about to be discarded, it's a P2 or noise.

5. **Check test coverage for the leak class.** The refactor's own regression pin (usually named `*PreservesSectionsTest` or similar) is almost always at the outer-record level. A sub-record leak will not be caught by outer-record round-trip tests. If no test asserts the sub-record field survives an unrelated `set` on a sibling key, that gap is worth mentioning in the finding.

## What to look for beyond Java records

Same pattern shows up in:

- **Python dataclasses / `attrs`** with `@classmethod def from_legacy(...)` shims.
- **Protobuf messages** where a nested message got a new field and callers rebuild the nested via a positional convenience constructor.
- **Kotlin `data class copy()`** — safe when used correctly, but any manual `NestedType(a, b, c)` alongside a widened primary constructor has the same defect surface.
- **TypeScript** interfaces backed by class constructors with optional trailing params — the optional param silently defaults on rebuild.

## Report shape for a confirmed sub-record leak

```
### P1 — <outer command / API> silently resets <inner.field> to <default>

**Files/lines:** every call site (usually one per cell/module).

Show the offending line verbatim so the reviewer sees the arity mismatch:
    new Config.Sub(parseBool(value, key), s.a(), s.b(), s.c())   // 4-arg → back-compat ctor
Adjacent canonical for contrast:
    public record Sub(boolean enabled, String a, String b, String c, boolean d) { ... }

**Reproduction:** operator sets d=false on disk, runs an unrelated `set <sibling>`, next save persists d=true.

**No test coverage:** <PreservesSectionsTest name> exercises the outer record but not this sub-record's <field>.

**Fix:** thread `<caller>.<field>()` explicitly at every site; add a round-trip test.
```

Keep the finding tight. The value is the class of bug, not the individual site count.

## Anti-pattern: don't stop at the outer record

If the release narrative says "closed the last widened-config hole", that is the moment to grep every sub-record's compat constructor, not the moment to accept the narrative. A 87-of-88-sites pass is a leak, not a win, when the missed site is the durability toggle.

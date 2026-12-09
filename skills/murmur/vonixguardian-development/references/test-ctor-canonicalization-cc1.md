# Test-code ctor canonicalization sweep (v1.3.6 CC1)

Companion to `widening-ctor-drift-audit.md` and `vg-1.3.4-aa1-subrecord-canonical.md`.
Where AA1 canonicalized **cell producer code** (`common/GuardianCommands.java`),
CC1 canonicalized **test code** — a different problem shape with its own pitfalls.

## Scope closed by CC1

- 24 test files under `core/src/test/java/network/vonix/guardian/core/`.
- 100 back-compat ctor call sites rewritten in one commit (`ddfcd59`).
- All 7 back-compat overloads in `GuardianConfig.java` annotated
  `@Deprecated(since="1.3.6", forRemoval=true)`:
  outer 11/10/9-arg + `Database(5/6-arg)` + `LogFile(4-arg)` + `Permissions(2-arg)`.
- Build stayed green (`./gradlew -PbuildProfile=coreonly :core:build`).

## Why test code needs a different tool than cell code

The AA1 `scripts/fix_cell_ctors.py` was designed for **producer code** where the
surrounding scope has a live `GuardianConfig c` or sub-record `a`/`lf` in scope,
so the injected tail uses **getters** (`a.mixinHotEvents()`, `lf.forceSyncOnFlush()`).
That is correct there — you want the widened field to survive the ctor call.

Test code has no such object. The rewrite must inject **literal values matching
the record javadoc defaults** (or `GuardianConfig.Storage.defaults()`,
`GuardianConfig.Rollback.defaults()`, `GuardianConfig.Hikari.defaults()`,
`java.util.Map.of()`). Threading a getter reference would produce a compile
error — there is no `a` to call `.mixinHotEvents()` on.

## Canonical tail values used in CC1 (matches `GuardianConfig.defaults()`)

Anchor these to the record javadoc, not the pre-existing shim. The javadoc
values are the source of truth; the shim overload happens to match today but
may drift.

| Ctor          | Insert-at / append | Value(s) |
|---------------|--------------------|----------|
| `GuardianConfig(9→12)` | insert after `purge`, append at end | `Storage.defaults(), Rollback.defaults(), <keep theme>, "en_us"` |
| `GuardianConfig(10→12)` | insert after `purge` | `Storage.defaults(), Rollback.defaults()` |
| `GuardianConfig(11→12)` | insert after `storage` | `Rollback.defaults()` |
| `Database(5→7)` | append | `null, GuardianConfig.Hikari.defaults()` |
| `Database(6→7)` | append | `GuardianConfig.Hikari.defaults()` |
| `LogFile(4→5)` | append | `true` (`forceSyncOnFlush`) |
| `Actions(18→32)` | append | 13 W5-07 defaults (`true,true,true,true,true,true,false,false,true,true,false,true,false`) + `true` (mixinHotEvents) |
| `Actions(31→32)` | append | `true` (mixinHotEvents) |
| `Permissions(2→3)` | append | `java.util.Map.of()` |

Storage/Rollback/Hikari must be **fully qualified as `GuardianConfig.Storage.defaults()`**
etc. from inside test code — they are nested types on `GuardianConfig` and
tests usually don't `import` them.

## Pitfalls that cost time

1. **Do NOT append inline `// comment` provenance to injected args.**
   A trailing `// (v1.3.6 CC1)` on an injected arg swallows the next comma when
   the transformer joins arg strings, breaking the ctor. Provenance belongs in
   the commit message, not in the arg list. This bit CC1 hard — first sweep
   produced an infinite loop because the trailing `//` made the rewritten call
   still parse as N-args (comma eaten), so the next scan pass rewrote it again.

2. **Restart the whole scan after every successful rewrite.** Byte offsets
   shift. Don't try to keep a stale match list. Restart the outer loop.

3. **Multiline vs single-line arg strings** — detect by presence of `\n` in
   the argstr and preserve indentation style per part. Single-line inserts
   use `', '` join; multiline uses `,\n<indent>` join. Perfect alignment isn't
   required (build passes, tests pass), just don't break the code.

4. **String literals and Java comments inside the arg list must be skipped**
   when counting commas or matching parens. A naive regex/comma-split will
   miscount on args like `"foo, bar"` or `List.of("a", "b")`.

5. **Verify NO shim call sites remain before build.** A dedicated verifier
   pass (parse-and-count with the same paren logic) is faster feedback than
   `./gradlew :core:build`. See `scripts/fix_test_ctors.py` — it has both.

6. **A pre-existing flaky test can look like a regression.** In CC1,
   `GuardianAPIExtendedTest.queueLookup_filters_pending_queue_snapshot`
   failed in the full-run build. Standalone rerun passed. Re-ran the SAME
   full test suite on the untouched base commit and got the SAME failure —
   confirmed pre-existing order-dependent flake, not CC1's fault. When a
   full run fails on your branch, always rerun the same tests on the base
   commit before assuming causation. Add finding to `references/known-flaky-tests.md`.

## `@Deprecated(since=..., forRemoval=true)` gate

The 7 back-compat overloads carried `/** back-compat */` docstrings and nothing
else. CC1 added the annotation with a javadoc `@deprecated` tag pointing at
the canonical arity. The annotation is what makes `-Xlint:deprecation` and IDE
warnings light up — **without it, drift silently returns at the next widening
round because callers get no static-analysis nudge**.

Rule for future rounds: whenever you canonicalize call sites for a widened
record, in the same PR add `@Deprecated(since="<version>", forRemoval=true)`
to every shim ctor for that record. If you canonicalize without deprecating,
the new call sites will drift back.

## Reusable pieces

- **`scripts/fix_test_ctors.py`** — paren-aware, string-aware,
  multi-arity Java ctor rewriter. Runs on a list of files; recounts args
  and restarts scan after each rewrite. Also exposes a `--verify` mode
  that reports any remaining shim-arity call sites without editing.
- **This reference** — the canonical tail values, the pitfalls list, and
  the pre-existing-flake protocol.

## When to re-run

- Any release that widens `GuardianConfig`, `Database`, `LogFile`, `Actions`,
  `Permissions`, `Storage`, `Rollback`, or `Hikari` should re-run the drift
  audit AND the test-ctor sweep in the same wave.
- Update the `CANONICAL_ARITIES` and default-tail tables in
  `scripts/fix_test_ctors.py` first (document the new arity), then dispatch
  the sweep, then re-annotate `@Deprecated` overloads for the newly widened
  record.

# Lookup pagination topology + the "dead config setting" bug class

Use when reviewing/fixing `/vg lookup` (or any VG command) for "is this actually
fully functional" requests — especially owner asks like "multiple page lookup with
page number setting."

## Where lookup pagination lives (loader-side, NOT core)

- **Page-token parsing**: `mc-<ver>/<loader>/.../common/GuardianCommands.java`,
  inner class `Lookup.run(...)`. Regex `PAGE_TOKEN = ^(\d+)(?::(\d+))?$` matches the
  FIRST whitespace token as `<page>` or `<page>:<perPage>` and strips it from the filter.
- **Offset/clamp math**: `Lookup.runWithFilter(...)` — `count(filter)` →
  `pages = ceil(total/perPage)` → `pageActual = clamp(page, 1, pages)` →
  `offset = (pageActual-1)*perPage` → `dao.query(filter, offset, perPage)`.
- **Presentation**: `LookupFormatter.java` (same package) — `header(...)` renders
  `(page X/Y)`, `page(...)` assembles header + rows (+ footer), `footer(...)` renders
  the next-page hint.
- **Core** only carries the command *spec* (`CommandSpecTest.lookupUsesFilterAndPageArguments`
  asserts `ArgumentSpec.FILTER_TOKENS, ArgumentSpec.PAGE_NUMBER`). The actual paging
  logic is loader-side.

## Pitfall: loader cells have NO test source set

`compileTestJava NO-SOURCE` for every `mc-*/*` cell. `LookupFormatter`/`GuardianCommands`
depend on Minecraft `Component`, so their logic canNOT be unit-tested in `core`. Verify
paging/footer changes by **compile + code-path review**, not a new test. Do not fabricate
a loader test that can't run. Core tests (`CommandSpecTest`, `GuardianReloadTest`) guard
the config *plumbing* only.

## Bug class: value read/written but never CONSUMED ("dead setting")

Real finding (v1.3.9 review): `lookup.defaultPageSize` was surfaced by
`/vg config get|set`, validated to `[1,50]`, and hot-reloaded — but `Lookup.run`
hardcoded `int perPage = DEFAULT_PAGE_SIZE;` (=10) and never read
`g.config().lookup().defaultPageSize()`. The knob did nothing.

When auditing "is X fully functional", for every config key trace THREE points, not one:
1. **declared/validated** (GuardianConfig record + validator),
2. **get/set/reload wired** (`/vg config` switch cases, ConfigLoader),
3. **actually consumed** by the runtime path it names.

A setting present at (1)+(2) but absent at (3) is a live bug. Grep the consuming call
site for the config accessor: `grep -rn "config().lookup().defaultPageSize()"` — zero
hits in the command layer = dead setting. Fix = read it at the call site, clamp defensively
to the same bounds the validator enforces (`Math.max(1, Math.min(50, ...))`).

## The same class applies to flags and record fields, with one extra point

Dead values are not confined to config. The identical shape recurs on query flags
and on the `Action` record, and there the trace needs a FOURTH point:

1. parsed (QueryParser / action builder)
2. carried through the pipeline (QueryFilter field, DAO column, record field)
3. **read by the renderer or engine**
4. **visible in what the user is actually shown**

Confirmed instances of stopping at (2):

- `#verbose` is parsed into `QueryFilter.verbose`, copied through
  `LookupPermissionFilter`, `RollbackEngine` and `PurgeEngine`, read only by
  `MutationOutcomeFormatter` (mutations) — and read by **no lookup renderer at
  all**. On the lookup path it is a no-op flag that the help text still advertises.
- `Action.amount` is captured by producers, stored in `vg_actions.amount`, and
  read by the DAO, the sink and the log writer — but never by `LookupFormatter`,
  so a container row cannot say how many items moved.

Cheap detector: count the record's fields against the renderer's field accesses.

```bash
python3 - <<'PY'
import re
src = open('core/src/main/java/network/vonix/guardian/core/action/Action.java').read()
rec = re.search(r'public record Action\((.*?)\)\s*\{', src, re.S)
fields = [f.strip().split()[-1] for f in rec.group(1).split(',') if f.strip()]
fmt = open('mc-1.21.1/common/src/main/java/network/vonix/guardian/mc/v1_21_1/common/LookupFormatter.java').read()
rendered = [f for f in fields if f + '()' in fmt]
print(f'{len(fields)} fields, {len(rendered)} rendered')
print('hidden:', ', '.join(f for f in fields if f not in rendered))
PY
```

A wide gap is not automatically a bug — NBT blobs are deliberately not printed —
but every hidden field is a claim to check: is it hidden because it is boring, or
because nobody wired it? Flag it and decide; do not assume intent.

## A dead flag on a DESTRUCTIVE command is data loss, not a no-op

The dead-value trace above assumes an unconsumed value produces no effect. That is
the benign case. When the unconsumed flag *is* the safety mechanism, its silence
converts a guarded no-op into an unguarded destructive action — the worst severity
in this class, and it hides behind a flag that reads as implemented.

Confirmed shape: `/vg purge` accepted `#preview` and `#count` and acted on
neither. `PurgeEngine.purge()` copies both into the filter via its `olderThan()`
helper and never branches on them; the command handler calls `purge()`
unconditionally. The documented dry run *was* the deletion.

So the fourth point of the trace ("visible in what the user is actually shown")
needs a preceding question whenever the consuming path mutates or destroys:

- **Does any flag mean "do not act"?** `#preview`, `#count`, `--dry-run`,
  `--check`, `?mode=plan`. For each, prove the destructive call is *unreachable*
  when it is set — read the engine method's body and look for the branch. A flag
  named for safety that reaches the mutation is P0 regardless of what the docs say.
- **A test that asserts the flag parses is not a test that it guards.** Parse-side
  coverage on a dead safety flag passes forever. The gate has to assert the
  destructive side effect did not occur — row count unchanged, batch not opened,
  mutator not called.
- **Count-only paths must be absent from the mutate path, not merely labelled.**
  If `#count` and a real purge share one engine call, the count result is produced
  by performing the thing being counted.

## Destructive-scope narrowing is a correctness bug wearing a formatting costume

Adjacent to the above and found in the same pass: `/vg purge` applied
`.withDefaultWorld(caller's world)` before running, so an operator in the Overworld
purging a time range silently purged one dimension and was told `removed N rows`.
For a **destructive** command, inheriting an implicit scope from the caller's
position is never acceptable — either span everything unless an explicit selector
is given, or name the scope acted on in the confirmation. Silent narrowing plus a
success message is indistinguishable from success at a smaller scale, which is why
it survives review.

Same pass, same class: a two-sided `t:` range (`t:1h-2h`, meaning "between one and
two hours ago") was interpreted by the purge path as "older than the newer bound"
— deleting outside the requested window. Any command that reinterprets the shared
filter grammar must have its own tests for range, invert, and boundary tokens
rather than inheriting lookup's semantics by assumption.

## Second gap found: missing next-page discoverability

Header showed `(page X/Y)` but nothing told the player how to advance. CoreProtect-style
UX needs a footer hint. Fix pattern (parity-safe across all 8 cells, no MC-version click
API risk — plain text, not ClickEvent):

```java
// LookupFormatter: keep old page(...) delegating to a filter-aware overload
public static List<Component> page(theme, rows, total, page, pageSize, now) {
    return page(theme, rows, total, page, pageSize, now, null);
}
public static List<Component> page(theme, rows, total, page, pageSize, now, String filter) {
    int pages = ceil(total/pageSize); int curr = max(1, page);
    ... header + rows ...
    if (curr < pages) out.add(footer(theme, curr+1, pageSize, filter));
    return out;
}
public static Component footer(theme, int nextPage, int pageSize, String filter) {
    String pageTok = pageSize == 10 ? ""+nextPage : nextPage+":"+pageSize; // echo perPage only when non-default
    String cmd = filter.isBlank() ? "/vg lookup "+pageTok : "/vg lookup "+pageTok+" "+filter;
    return muted("  \u00bb Next page: ").append(secondary(cmd));
}
```

Caller (`runWithFilter`) must capture the raw, page-token-stripped filter string as a
`final` local (`final String rawF = raw == null ? "" : raw;`) and pass it to the new
`page(...)` overload. The `filter` var there is the parsed `QueryFilter`, NOT the string —
you need the raw string to reconstruct the command hint.

## Fan-out mechanics for this repo

The `page(...)` body and the `perPage`/caller lines were byte-identical across all 8 cells
(hash-checked per `parallel-sister-tree-edits`), so ONE old/new patch string per edit
applied to all 8. The `GuardianCommands.java` file also had unrelated Mojang-API drift
(1.18.2/1.19.2 `Registry.*` vs 1.20.1+ `Registries.*`/`BuiltInRegistries.*`) — that lives
elsewhere in the file and did NOT block identical patches to the lookup region. Build BOTH
extremes to cover both drift variants: NeoForge 1.21.1 + Forge 1.18.2.

Note: `execute_code` is blocked in some (cron/background) sessions — apply the 8× fan-out
with direct `patch` calls batched in one turn instead of a Python loop.

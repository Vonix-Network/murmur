# VG overnight REVIEW-agent contract (`/root/vg-overnight/REVIEW-AGENT-TEMPLATE.md`)

Companion to `vg-overnight-wave-tracker.md` — that one covers BUILDER
subagents that ship a wave. This one covers REVIEWER subagents dispatched
between (or after) waves, when the supervisor wants a compact, mass-fix-
ready defect list against a specific merged commit.

When the dispatched prompt cites `REVIEW-AGENT-TEMPLATE.md` and asks for
"compact issue list per template" or the input mentions a `fe`-prefixed
commit + a version tag (e.g. `v1.3.5+ (fe4df47) perf/async`), you are a
reviewer, not a builder. Do NOT use the wave-tracker CLI. Do NOT propose
fixes. The parent orchestrator will read every reviewer's output together
and do a single mass-fix sweep.

## Output contract (fixed — do not deviate)

Reading the template file first is mandatory; format drifts break the
parent's parser. The template mandates four sections, in this exact
order and shape:

```
FILES-OPENED
- path1 (full)
- path2 (lines A-B)
- path3 (grep only: pattern)

ISSUES
sev|file:line|category|one-liner
P0|core/foo/Bar.java:42|reload|9-arg ctor drops storage/rollback
P1|mc-1.21.1/.../Baz.java:88|memory|O(n) sweep on server thread
P2|core/quux/Qux.java:15|docs|javadoc claim contradicts code
P3-DOCUMENTED|core/.../Wibble.java:200|acknowledged|Forge DISPENSE has no event

DEFECT-CLASSES (each class you found, exhaustively swept)
class|pattern|instances-found
subrecord-shim-ctor|new GuardianConfig\.(LogFile|Actions)\(N-arg\) N!=canonical|0
outer-config-shim-ctor|new GuardianConfig\(\) N != 12|0
race-in-finally|synchronized(this) missing around scheduleAt|0

VERDICT
release-ready|blocked
total-P0: N
total-P1: N
total-P2: N
total-P3: N (informational — not release-blocking)
```

Anti-patterns the template forbids explicitly (verified — every one of
these has bitten before):

- No "Recommendation: v1.3.X-required" — parent decides scope.
- No remediation plans, wave layouts, or fix suggestions.
- No "closed in prior round" items — verify closure once, drop from output.
- No hedging ("appears to", "might", "possibly"). If uncertain, still
  report at best guess.
- Files you sampled and found nothing in still appear in FILES-OPENED.
- Every issue you see per file goes in ISSUES — not just the first. Every
  defect CLASS gets grepped codebase-wide before the report is written.

The reviewer is READ-ONLY. No git, no gradle, no edits, no dispatch. The
template's scope constraint is ≤10 min wall clock — batch reads, do not
depth-first read every touched file.

## When to consult `vg-post-wave-perf-async-audit-pattern.md` instead

That reference is for the FREE-FORM post-wave audit — full P0/P1/P2/P3 +
"today/fix/effort" + suggested next-wave lane layout. Use it when the
supervisor asks for an audit report meant for a human reader. Use THIS
reference when the supervisor cites `REVIEW-AGENT-TEMPLATE.md` and wants
machine-parseable compact output for a mass-fix sweep. The two coexist —
different consumers, different formats.

## Standing defect-class grep set (v1.3.x)

Every reviewer pass should sweep these classes and report the count under
DEFECT-CLASSES, even when zero (a zero row proves you looked). Findings
from prior sessions have hardened this list:

### Config-shape drift (from AA1/BB1 waves)

- `subrecord-shim-ctor` — `new GuardianConfig\.(LogFile|Actions|Lookup|Purge|Storage|Rollback|Privacy)\(N-arg\)` where N != canonical arity. Any hit is P0 (widened knob silently reverts).
- `outer-config-shim-ctor` — `new GuardianConfig\(\)` with N != 12 outside `GuardianConfig.java` (shim ctor definitions) and `ConfigLoader.migrateForwardCompat` (12-arg backfill). Any hit is P0.
- `reload-shim-ctor` — `Guardian.reloadConfig`'s `merged` builder must be canonical 12-arg. Same P0 class.
- `config-set-widened-boundary` — `GuardianCommands.withValue` across all 8 loader trees. Any hit is P0.
- `missing-@Deprecated` — back-compat overloads in `GuardianConfig.java` lacking `@Deprecated`. P2 (invites silent undersized calls after v1.4.0 field additions).

Companion detail: `references/widening-ctor-drift-audit.md` and `references/vg-1.3.4-aa1-subrecord-canonical.md`.

### Server-thread stalls (from W2/W3/Z2/Z3/perf-async passes)

- `blocking-io-on-server-thread` — `Files\.(readString|write|move)` or `ConfigLoader\.(save|load)` invoked from anywhere reachable by the server tick or `RegisterCommandsEvent`/`CommandEvent`. `Config.set` in every `GuardianCommands.java` is the standard offender. P1.
- `blocking-jdbc-on-server-thread` — any direct `dao.query|count|purge|insertBatch|optimize|resolveUser|resolveWorld|hasActionsInWindow` on a caller that is not inside `WORKER.submit(...)` or the queue-worker. P1.
- `server-thread-alloc-in-hot-path` — `new BlockPos|new ArrayList|new HashMap|new String\[]` inside a per-cell / per-event / per-tick loop. `/fill` and `/setblock` snapshot loops in `ForgeEvents.java` are the recurring offender. P1.
- `race-in-finally` — missing `synchronized(this)` around scheduler/reload cross-thread field updates. Historic Y3/Z4 class.

### Memory + concurrency (from X6/Y5 amortization passes)

- `prepared-statement-leak` — `prepareStatement` without try-with-resources. Should be 0 in `AbstractJdbcDao`; grep is the check.
- `connection-pool-exhaustion` — `borrow()` without paired `release`, or `borrow` inside `borrow`. Should be 0.
- `unbounded-scan` — `entries.entrySet().iterator()` or `hits.entrySet()` without a stride cap on the server tick. `DamageHistory.evictOldest`, `TntPrimeMemory.hardEvict`, `FluidSourceMemory.lookup` are the tracked sites — all stride-gated post-Y5 but grep confirms.
- `thread-safety-attribution` — `sweepCursor`, `byPos`, `entries` shared across mixin off-thread callers.

### Lock-introduction regressions (Round-8 DD1 class — high yield after any lock-adding wave)

When the prior round's finding was "add a monitor / lock / synchronized around X to close a race", the current round MUST audit two directions before signing off:

- `new-lock-on-server-thread-caller` — every existing caller of the newly-locked API that runs on the server thread. If a WORKER-pool caller can hold the same monitor across blocking IO (`ConfigLoader.save`, `dao.*`, `Files.write`), the server-thread caller now inherits that stall. Round-8 DD1 example: `Guardian.reloadConfig` grew `synchronized(CONFIG_MUTATION_LOCK)`; `/vg reload` still called it on the server thread across all 8 cells (`Reload.run` at ~line 715-720); WORKER `/vg config set` holds the monitor across `ConfigLoader.save` with no IO timeout — that's a fresh tick-freeze surface. P1 per cell (8x). Grep pattern: for any lock the wave added, run `search_files: <LockName>` to enumerate every entry point, then check each one's dispatch thread (`server.execute` / `WORKER.submit` / raw call from command executor).
- `new-lock-nested-under-existing-locks` — walk every code path that already holds another monitor and might now transitively enter the newly-locked API. Classic cycle: reload path -> AutoPurgeScheduler.applyConfig (which is `synchronized(this)`) inside `CONFIG_MUTATION_LOCK` is fine only because scheduler code never re-enters `reloadConfig`. Verify by grepping the scheduler / rollback / perworld packages for the reload API. Any nested acquisition path that isn't strictly one-directional is a P0 deadlock candidate.
- `assert-only-lock-invariant` — `assert Thread.holdsLock(LOCK)` in a public API that must run under a monitor. Production JVMs run without `-ea`, so the invariant is documentation only. Escalate to `IllegalMonitorStateException` throw or tag `P3-DOCUMENTED`. Round-8 example: `reloadConfigUnlocked` at `Guardian.java:494`.
- `helper-added-but-bypassed` — a lock-wave often adds a convenience like `withConfigMutationLock(Runnable)` in core, but every loader cell instead uses the raw `synchronized(Guardian.CONFIG_MUTATION_LOCK) { … }` block. Zero call sites of the helper means the helper is dead API. P3, and worth calling out because the helper's Javadoc becomes a lie the next reviewer trips on.
- `stale-javadoc-link-after-helper-removal` — when a follow-up round DELETES that dead helper, any `{@link #helperName}` in a sibling javadoc block becomes a missing-reference warning at build time. Grep for `{@link #<removedHelperName>}` and `<removedHelperName>` across `core/` after any helper-deletion wave. Round-9 EE1 example: removing `withConfigMutationLock` left a `{@link #withConfigMutationLock}` reference in `Guardian.java` above the `CONFIG_MUTATION_LOCK` declaration. P3-docs.
- `stale-placeholder-javadoc` — command handler classes that shipped as stubs (`/** {@code /vg reload} — placeholder. */`) and then got real implementations without updating the javadoc. Recurring in `GuardianCommands.java` `Reload` class across all 8 cells since v1.2.0. Grep pattern: `\{@code /vg [a-z]+\} — placeholder`. P3 per hit, but list every cell — a fleet-wide row that repeats round after round eventually gets fixed once the P3 count spikes visibly.
- `stale-capture-after-reread-under-lock` — when the fix pattern is "re-read live state INSIDE the new lock" (Round-8 DD1-P1-3: `freshNext = withValue(g.config(), …)` inside `synchronized`), the pre-lock captured local (`final GuardianConfig finalNext = next;`) becomes unused. Should be dropped or the reader will assume it's still driving the write. P3 dead-local, sweep across all N loader cells.

Suggested Round-8-style workflow when the review target is a lock-introducing wave:

1. `grep -rn "<NewLock>"` to enumerate every touch site.
2. For each touch site, classify the dispatch thread: server-thread caller, WORKER, scheduled executor, mixin-tick, other. Any server-thread caller sharing the lock with a WORKER caller that does blocking IO is a P1 candidate.
3. `grep -rn "synchronized\|ReentrantLock\|StampedLock"` under `core/`, then for each other monitor, ask "can a thread hold this while entering the new lock's protected code?" If yes, verify one-directional; if the reverse can also happen, it's a deadlock cycle.
4. `grep -rn "assert Thread.holdsLock"` — every `-ea`-only invariant added by this wave becomes a documented gap.
5. Sweep for stale pre-lock captures (`final ... = <thing recomputed inside the lock>`) across every cell the wave touched — leftover locals are a class, not a one-off.

### Version-string drift (from every release wave)

- `version-string-drift` — hardcoded `1\.3\.[0-9]` in Java outside `GuardianAPI.PLUGIN_VERSION`, plus every `mods.toml` + `fabric.mod.json` must use `${mod_version}`. Boot log line in `Guardian.java` historically MISSES the version — P2, recurring.
- `stale-build-output` — `build/resources/main/META-INF/mods.toml` under `mc-1.*/forge/build/` carries an old hardcoded version between builds. Not a source issue, but callers grepping recursively will see it and flag; note it as "build artefact, not source" in the ISSUES row.

### Doc-vs-code drift (Round-7 class — high yield)

CHANGELOG and `docs/PERF-NOTES-*.md` entries frequently overstate the scope of a fix. The commit message says "applied to all four loader cells" or "applied to both handlers", but the actual diff only touched one call site. This is a real, repeatable defect class — Round 7 landed 3 P1s from exactly this pattern (CC2 P1-5 claimed the `isSameThread` gate went on both `onCommand` AND `onCommandFillSetblock` across 4 cells; grep showed only `onCommand` got it — `onCommandFillSetblock` in the 3 Forge cells got only the null-level half).

Standing sweeps for the reviewer:

- `changelog-scope-overclaim` — for every CC/BB/Z/Y/X entry in the current wave's CHANGELOG section, extract the claimed patch site count ("all four loader cells", "all three Forge cells", "8 cells", "both handlers") and grep for the introduced guard token. Any mismatch is P1 if the missing sites are on the server thread hot path, P2 if the missing sites are docs/comments.
- `perf-notes-scope-overclaim` — same discipline against `docs/PERF-NOTES-<version>.md`. The dossier is usually more precise than the CHANGELOG, so a claim there that doesn't survive grep is a stronger P1 signal.
- `commit-message-vs-diff` — for the merged feature commit, count the file entries in the `git show --stat` output against the "sites/cells/instances" claimed in the commit body. A short-of-count body is P2; over-count body is P1 (the missing sites are the bug).

Suggested workflow: after the session-start grep batch, spend one turn cross-referencing the CHANGELOG/PERF-NOTES claims against the diff before reading any source file. Real defects surface fast this way — Round 7 found 3 P1s in under 5 minutes of doc-vs-code diffing.

Companion detail: `references/vg-1.3.4-aa1-subrecord-canonical.md` and `references/vg-post-wave-perf-async-audit-pattern.md` (which covers the flip side — proposing scope for the next wave).

## Session-start grep batch (parallel, single turn)

Before opening any Java file, run these in parallel — the compact review
budget doesn't survive sequential reads:

```
- terminal: git log --oneline -5 && cat gradle.properties | grep version
- search_files: find . -name "mods.toml" -not -path "*/build/*"
- search_files (grep): new GuardianConfig\.(LogFile|Actions|Lookup|Purge|Storage|Rollback|Privacy)\(
- search_files (grep): new GuardianConfig\(
- search_files (grep): PLUGIN_VERSION|@Deprecated|MOD_VERSION
- search_files (grep): reloadConfig|config set|withValue
- search_files (grep): 1\.3\.[0-9]
```

If the review target is a **lock-introducing wave** (commit body mentions a new monitor, `synchronized(...)` block, `ReentrantLock`, or wording like "serialize the …" / "guard … under the same monitor"), add:

```
- search_files (grep): <NEW_LOCK_NAME>            # enumerate every touch site
- search_files (grep): synchronized\|ReentrantLock\|StampedLock  # existing locks that might nest
- search_files (grep): assert Thread\.holdsLock   # -ea-only invariants added by the wave
- terminal: git show --stat <REVIEW_TARGET_COMMIT>  # confirm claimed cell count against actual file list
```

Then for every hit of `<NEW_LOCK_NAME>` classify the dispatch thread (server / WORKER / scheduled / mixin) before opening the file. That is how Round 8 surfaced the `/vg reload` tick-freeze in one turn.

The parallel batch bounds the wall clock. Everything after that is
targeted `read_file` with `offset`/`limit` — reading a 100 KB
`ForgeEvents.java` from line 1 is the fastest way to blow the budget.

## Findings that already look like defect classes but aren't

Do not open a DEFECT-CLASSES row for these — they are architecturally
absorbed or acknowledged upstream:

- **Off-thread fluid tick lookup** in `FluidSourceMemory` — javadoc
  explicitly documents the lock as a safety net for off-thread mixin
  callers observed in Ledger. Tag any P3 as `P3-DOCUMENTED`.
- **Forge DISPENSE has no event** — the acknowledged gap comment sits
  in every 1.18.2/1.19.2/1.20.1 `ForgeEvents.java`. `P3-DOCUMENTED`.
- **HikariCP prep-stmt cache** — already closed in v1.3.1 X6 for MySQL;
  do not re-flag. Postgres uses `prepareThreshold=3` via `jdbcUrl`.

## Pitfalls

1. **Don't re-flag closed classes.** X6/Y5/Z1/AA1/BB1 have collectively
   closed subrecord shim ctors, hardEvict amortization, hopper trackers,
   config-set boundaries. Verify closure with a grep before opening a
   finding. Missing this wastes a whole reviewer slot on noise.

2. **Do sweep every class per file, not just the first hit.** The template
   is explicit: "For every file you open, report EVERY issue you see —
   every P0/P1/P2/P3. Not just the first."

3. **Do keep FILES-OPENED honest.** List every file you opened even when
   you found nothing in it. Parent uses this to spot audit-coverage gaps.

4. **Never propose fixes.** Every "Fix:" line you write is a line the
   parent has to strip. The output contract is issues-only.

5. **The `fe4df47`-style commit hash in the dispatched prompt is the
   REVIEW TARGET, not a claim about what's on `main`.** Read `git log
   --oneline -5` first; the reviewer is running against whatever branch
   the worktree is on (usually `feature/v1.3.<Z>-integration`).

6. **Don't consult `dispatched-prompts/<WAVE>.txt`.** Reviewer dispatches
   don't create a wave file. The template + the inline prompt are the
   full contract.

7. **Strip comments before ctor-arg counting.** A regex `new
   GuardianConfig\.(LogFile|Actions|Database|Permissions)\(` naively run
   over source will match `{@code new GuardianConfig.Actions(18-arg)}` in
   javadoc AND `// new GuardianConfig.Actions(...)` mentions in
   line comments. Round 7 hit 3 such false positives in a single
   reviewer pass. `scripts/count_ctor_args.py` was patched to strip
   `//` and `/* */` spans (preserving newlines so line numbers stay
   accurate) before regex-matching — always use the script, do not
   improvise a fresh regex in-session. If you must improvise, either
   (a) run the strip-comments pass first, or (b) manually open every
   flagged line before adding it to the ISSUES table.

8. **Cross-reference commit body against `git show --stat` on session
   start.** The commit body claims "24 test files rewritten" or "3
   Forge cells patched" — the `--stat` output tells you which files
   actually got touched. Any file mentioned in the body but missing
   from the stat, or vice versa, is a doc-vs-code drift row worth
   raising as P2. See "Doc-vs-code drift" defect class above.

9. **A lock-introducing fix is not release-ready until you audit both
   sides of the lock.** When Round-N's dispatched prompt is "verify
   Round-(N-1)'s lock/race close-out + no lock-ordering regressions",
   the fix itself is the risk surface. Concretely: enumerate every
   caller of the newly-locked API and classify its dispatch thread,
   AND enumerate every existing monitor and check for nested acquisition
   paths. Recommending RELEASE-READY without that audit is how you ship
   the regression the fix introduced. Round 8 caught exactly this:
   DD1's `CONFIG_MUTATION_LOCK` around `reloadConfig` was correct in
   isolation, but `/vg reload` still called `reloadConfig` on the server
   thread across 8 cells while WORKER config-set held the same monitor
   across `ConfigLoader.save` with no IO timeout — an 8x P1 tick-freeze
   regression that the review flagged before release. See
   "Lock-introduction regressions" defect class above.

10. **Stay inside the four fixed sections. Do NOT invent a
    `VERIFIED-CLOSED` block between FILES-OPENED and ISSUES.** The
    template says "Output format is fixed. Do not add prose commentary
    outside the fixed sections." Round 9 tempted an extra block titled
    `VERIFIED-CLOSED` between FILES-OPENED and ISSUES to prove the prior
    round's fixes really landed — it reads well to a human supervisor
    but breaks the parent's parser expectation of exactly {FILES-OPENED,
    ISSUES, DEFECT-CLASSES, VERDICT}. Closure evidence belongs in
    DEFECT-CLASSES as zero-count rows (e.g. `reload-not-off-thread|
    Reload\.run.*reloadConfig\(.*\).*(?!WORKER\.submit)|0`) — the zero
    row itself is proof you swept the class. If a prior-round fix
    can't be expressed as a defect-class-with-zero-hits row, tag it
    `P3-DOCUMENTED` in ISSUES rather than inventing a section.

## Closure-verification workflow (Round-N reviewing Round-(N-1)'s fix)

When the dispatched prompt is explicitly a **release gate** verifying a
previous round's fix landed cleanly across all N sister cells (Round 9
against Round-8 EE1 is the reference case), the goal shifts from
"find new defects" to "prove the fix closed, no regressions". Cheapest
credible path:

1. **Read the commit body first** (`git show <target> | head -60`).
   Extract every claim: "8 cells", "all four loader cells", "removed
   3 P3s", "CHANGELOG updated". Each claim is a grep-verifiable
   assertion.

2. **Grep the guard token across the sister-cell fleet.** For a
   fix that hoists code onto WORKER, the token is usually a distinctive
   new string literal, method name, or lock reference introduced by
   the fix. Round 9's tokens: `"Reloading configuration..."` (pre-render
   sent BEFORE the WORKER.submit hop) and `"/vg reload failed
   off-thread"` (the LOG.warn on the catch path). Both grepped to
   exactly 8 hits — one per cell — proving fleet-wide parity. If the
   count is short, name the missing cells in ISSUES as P0/P1 (missing
   fix, not a new defect).

3. **Spot-diff one full cell against another.** Once counts match,
   `diff` the affected method body between two cells (e.g. mc-1.18.2/
   forge vs mc-1.21.1/neoforge). Non-trivial differences beyond the
   loader package name are a parity break. Round 9: diff showed only
   the surrounding class-header comment / trailing brace differed —
   parity confirmed in one call.

4. **Sweep the promised P3 cleanups as zero-hit defect classes.** The
   commit body's "Also removed 3 round-8 P3s" is a testable assertion:
   grep for each dead symbol name (`final GuardianConfig finalNext`,
   the pre-lock `next.validate()` shape, `withConfigMutationLock`).
   Zero code hits = closed; CHANGELOG mentions don't count. Each
   sweep goes in DEFECT-CLASSES with `instances-found: 0`.

5. **Catch the stale-`{@link}` tail.** When a fix REMOVES a public
   helper method (Round-8 helper `withConfigMutationLock(Runnable)`
   deleted in Round-9 EE1 cleanup), grep for `{@link
   #<helperName>}` and `withConfigMutationLock` across `core/`
   javadoc bodies. Leftover `{@link}` references become
   missing-reference warnings at build time. Round 9 caught one such
   dangling link in `Guardian.java` at the doc block above the lock
   declaration — P3-docs, worth a row.

6. **VERDICT: release-ready** is the correct outcome when all
   grepped counts match the commit claims, spot-diff shows parity,
   and the only findings are P3 stale-javadoc / stale "placeholder"
   docstrings. Do NOT downgrade to `blocked` on P3-only findings —
   the template's total-P3 line explicitly labels it
   "informational — not release-blocking".

Reference exemplar: Round 9 REVIEW-ONLY report against
`8c9ac30 fix(v1.3.7 EE1)` — 0 P0/P1/P2, 5 P3, verdict
`release-ready`. The 5 P3s were:
1. Dangling `{@link #withConfigMutationLock}` in `Guardian.java:458`
   (helper removed in EE1 cleanup — see `stale-javadoc-link-after-
   helper-removal` class).
2. `assert Thread.holdsLock(CONFIG_MUTATION_LOCK)` at
   `Guardian.java:484` — `-ea`-only invariant, no-op in prod JVM
   (`assert-only-lock-invariant` class).
3. `P3-DOCUMENTED` — WORKER pool size 2 causes benign FIFO
   serialization of reload behind a long-running config-set holding
   `CONFIG_MUTATION_LOCK` across `ConfigLoader.save`. Bounded latency,
   not deadlock.
4. `P3-DOCUMENTED` — `doReloadConfig` holds `CONFIG_MUTATION_LOCK`
   across a 10s `CompletableFuture.get()` waiting on the common
   ForkJoinPool for `ConfigLoader.load`. Bounded by the timeout, and
   the whole reload path is now off-tick.
5. `P3-DOCUMENTED` — `CommandSourceStack src` captured across
   WORKER→server.execute hop can lose entity binding if the calling
   player disconnects between dispatch and completion. Same acknowledged
   pattern used by Lookup/Rollback/Restore async paths.

Cost: 5 parallel greps + 2 targeted `read_file` calls + 1 cross-cell
diff = complete report in under 10 tool turns.

The Round-9 outcome came in below the "expected all-8-cells stale
`{@code /vg reload} — placeholder` docstring row" prediction because
EE1's implementation is no longer a placeholder — the Reload class now
does real off-thread routing, so the surviving `— placeholder.`
javadoc line is cosmetic on a class whose implementation is non-
trivial. Judgment call for the next reviewer: if the docstring
literally still says "placeholder" but the method is 40+ lines of
WORKER routing, treat as a single DEFECT-CLASSES row named
`stale-placeholder-javadoc` with the cell-count as `instances-found`
rather than opening 8 individual ISSUES entries. Fleet-wide docstring
noise doesn't earn 8 P3 rows.

## Non-defect patterns to recognize (not P-anything)

**Sync ack + async work + async result** — the correct off-thread
routing shape used by both `/vg reload` (EE1) and `/vg config set`
(CC2). The dispatch runs on the server thread and looks like:

```java
send(src, muted("Reloading configuration..."));   // sync ack on server thread
WORKER.submit(() -> {                              // async work off-tick
    var r = g.reloadConfig(g.configPath());
    if (server != null) {
        server.execute(() -> send(src, ...));       // async result hops back
    }
});
return 1;
```

The initial `send(...)` BEFORE the `WORKER.submit` is intentional —
it gives the operator immediate feedback that the command was accepted
even if the WORKER is queued behind a long-running config-set holding
`CONFIG_MUTATION_LOCK`. A naive reviewer scanning greps for "sends
outside `server.execute`" or "duplicate send on both threads" will
mis-flag this shape. It's the *right* pattern. Do NOT open a
`duplicate-send-in-worker-path` or `send-not-hopped` defect class;
the sync ack IS the point, and the async result is a separate
message on a separate line.

Related non-defect: the WORKER task's `catch (Throwable t)` block
routes the error message through `server.execute(() -> send(...))`,
NOT through `sendToPlayerOrSrc(server, src, actor, ...)`. Reload has
no `actor UUID` bookkeeping (it's typically console/op) and the
Lookup/Rollback/Restore rebind pattern doesn't apply. Reviewers
familiar with the sendToPlayerOrSrc idiom sometimes flag the plain
`send(src, ...)` as a rebind gap — it isn't, for `/vg reload`
specifically.

# Parent-Orchestrated Review Sub-Agent Contract

Use when the parent process hands you a REVIEW-AGENT-TEMPLATE.md (or equivalent) that pins the output format for a review pass. This is a common shape for multi-wave audit runs (e.g. VonixGuardian's overnight parity audits) where the parent fans out several review sub-agents in parallel and does a single mass-fix sweep afterwards.

The parent has already loaded context, chosen scope, and decided what to do with your findings. Your job is a **compact, token-optimized issue list**, not a plan.

## Rules of engagement

1. **Read the template first, verbatim.** The output shape is fixed. Do not add prose commentary outside the declared sections. The parent's post-processor parses your output — deviations get lost.
2. **Read-only. No git, no gradle, no edits, no dispatch.** Even if the template does not say this explicitly, the parent-orchestrated variant assumes it.
3. **≤10 min wall clock is the usual bound.** Prefer grep + arity classifier scripts + targeted reads over exhaustive file walks. The parent will run you again next round if it needs more.
4. **Report every issue in every file you open.** Not just the first one. If you open `Foo.java` and find three P1s and a P3, the output must list four rows for that file.
5. **When you spot a defect CLASS, grep the whole codebase for it before returning.** Missing instances = extra release cycles. The parent explicitly weights class-wide sweeps over depth on any single file.
6. **`P3-DOCUMENTED` is a real tag — do not omit acknowledged gaps.** The parent decides scope; you surface. Something the code already documents as an intentional limitation still belongs in the output as `P3-DOCUMENTED`, not silently dropped.
7. **Cite `file:line` for every finding.** No handwaving. If the finding is a class swept via grep, cite the pattern in DEFECT-CLASSES and only the exemplar file:line in ISSUES.

## Fixed output skeleton

Follow the template exactly. Typical shape:

```
FILES-OPENED
- path1 (full)
- path2 (lines A-B)
- path3 (grep only: <pattern>)

ISSUES
sev|file:line|category|one-liner
P0|core/foo/Bar.java:42|reload|9-arg ctor drops storage/rollback
P1|mc-1.21.1/.../Baz.java:88|memory|O(n) sweep on server thread
P2|core/quux/Qux.java:15|docs|javadoc claim contradicts code
P3-DOCUMENTED|core/.../Wibble.java:200|acknowledged|Forge DISPENSE has no event

DEFECT-CLASSES (each class you found, exhaustively swept)
class|pattern|instances-found
subrecord-shim-ctor|new Config\.(LogFile|Actions)\(N-arg\) N!=canonical|33 (list them)
race-in-finally|synchronized(this) missing around scheduleAt|0

VERDICT
release-ready|blocked
total-P0: N
total-P1: N
total-P2: N
total-P3: N (informational — not release-blocking)
```

The pipe-delimited row format is the reason: the parent parses it into a table.

## Anti-patterns that get your output discarded

- Writing "Recommendation: v1.3.X-required". Scope is not yours to decide.
- Writing remediation plans, wave layouts, fix suggestions. The parent already has the plan.
- Hedging: "appears to", "might", "possibly". If uncertain, still report at your best guess.
- Skipping files you sampled but found nothing in — list them in FILES-OPENED anyway. The parent uses FILES-OPENED for coverage attribution.
- Re-listing closed-in-prior-round items. Verify closure once, drop from output.

## Fast opening move

For a Java `record`-heavy codebase (the most common trigger for this contract):

1. `git log --oneline -5` and `git status` — orient on the tip commit named in the parent's ask.
2. Grep the canonical record definitions to know the target arity for every top-level and nested record.
3. Run `scripts/java_ctor_arity_sweep.py` for each record whose canonical widened during the release history. Feed the output straight into the DEFECT-CLASSES section.
4. Open the highest-density leak file and enumerate its P0/P1/P2/P3 rows.
5. Grep for known acknowledged-gap markers (`ACKNOWLEDGED GAP`, `acknowledged`, `P3-DOCUMENTED`) so you can carry them into the output as `P3-DOCUMENTED` rather than silently omit.

## Note on totals

`total-P3` counts un-documented P3s. `P3-DOCUMENTED` is reported separately as informational. The parent uses the P0/P1/P2 sum plus documented-gap count to decide release-ready vs blocked.

## Release-gate rounds: closure-verification defect classes

When the parent tells you this is a **RELEASE GATE** round (typical wording: "verify DD1 closure", "verify round-N-fix landed", "recommend RELEASE-READY or list remaining defects"), the DEFECT-CLASSES section shifts purpose. Instead of only surfacing new leaks, you also emit **one row per prior-round P1/P0 fix**, named `<tag>-<slot>-<short-name>` (e.g. `dd1-p1-1-fillsetblock-isSameThread-gate`), with a pattern that identifies the fix and an `instances-found` count showing `X/Y present` where Y is the expected cell/site count. This gives the parent a machine-parseable closure ledger in one glance.

Example rows from a release-gate round:

```
dd1-p1-1-fillsetblock-isSameThread-gate|`isSameThread` guard in onCommandFillSetblock in Forge cells|3/3 present (mc-1.18.2:2170, mc-1.19.2:2174, mc-1.20.1:2157); 1.21.1 NeoForge N/A — DD1 closed
dd1-p1-2-reloadConfig-lock|`synchronized (CONFIG_MUTATION_LOCK)` wrapping Guardian.reloadConfig entry|1/1 (Guardian.java:459) — DD1 closed
dd1-p1-3-config-set-re-read-under-lock|`synchronized (CONFIG_MUTATION_LOCK)` in WORKER lambda + withValue + save + reloadConfigUnlocked|8/8 loader cells present — DD1 closed
```

The trailing `— DD1 closed` / `— DD1 open` marker lets the parent grep verdicts without parsing the count. When any prior-round fix shows `N/M present` with N<M, that closure row itself is the P0/P1 — do not also emit a duplicate ISSUES row.

## Lock-ordering / new-monitor safety sweep

Any new shared monitor introduced by a round (e.g. `CONFIG_MUTATION_LOCK`, `SWEEP_LOCK`) creates a **lock-ordering defect class** that MUST be swept before signing off release-ready. The sweep:

1. Grep every acquisition site of the new monitor. List the other locks/monitors held on the same path (nested `synchronized` blocks, `ReentrantLock.lock()`, `Thread.holdsLock` assertions).
2. Grep every acquisition site of each of those *other* locks. Confirm none of them acquires the new monitor while holding — that would be reverse-order and deadlock-prone.
3. Emit as `lock-ordering-regression` with `instances-found` = `N site(s); no reverse acquisition path found` (or list the offending path if one exists).

Also emit a companion `<lockname>-misuse` class that greps for callers of any "unlocked" variant (e.g. `reloadConfigUnlocked`) and verifies each is inside a `synchronized (<LOCK>)` block or has an `assert Thread.holdsLock` guard. Zero misuse instances = safe; any misuse = P0/P1 depending on blast radius.

These two classes together let the parent conclude the new lock is deadlock-free and correctly gated without re-reading every call site by hand.

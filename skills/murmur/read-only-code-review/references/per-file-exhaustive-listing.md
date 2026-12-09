# Per-file exhaustive listing — the anti-convergence-loop pattern

## The trap

Default audit shape returns "top-N findings" or "here's the P0 to fix first" as prose. That's convergent for exploration but murders release-cycle wall-clock, because the parent then does one wave to fix the top-N, re-audits, finds the *next* set, does another wave, and so on.

Real session data (VonixGuardian overnight quality-first push, 2026-07-03):

- Rounds 2 through 5 found one class of defect per round even when several existed simultaneously in the codebase.
- Round 6 with per-file exhaustive listing surfaced **96 P1s in one dispatch** — the entire remaining defect surface. One mass-fix wave closed all 96.

The difference wasn't the auditor's skill. It was the deliverable format.

## The core discipline

**When you review a file, report EVERY finding in it — not just the first, not just the most severe, not "the illustrative example."**

**When you spot a defect CLASS, grep the entire codebase for that pattern before returning.** One instance flagged, N-1 instances still lurking = extra release cycles.

Both are enforced by the fixed output format at `references/parent-orchestrated-review-agent-contract.md`. When you're the reviewer:

1. Read the file.
2. Every issue you can name gets an `ISSUES` row: `sev|file:line|category|one-liner`.
3. Before you finalize the report, scan your `ISSUES` list. Any two rows share a pattern (same defect kind, different sites)? That's a defect class.
4. Grep the whole codebase for the class. Every hit becomes an `ISSUES` row PLUS a `DEFECT-CLASSES` row with the total count.
5. Verdict = counts, not prose. `total-P0: N` / `total-P1: N` / etc.

## The class-sweep grep discipline

The DEFECT-CLASSES section is the single biggest wall-clock win. When you find a P1 at `Foo.java:42`, the grep pattern to sweep is almost always immediately obvious from the finding itself:

| Finding | Class-sweep grep |
|---|---|
| 9-arg ctor drops storage/rollback | `\bnew ClassName\s*\([^)]*\)` and count args per match |
| `O(n) remove` on server thread | `\.remove\(Object\)|\.remove\([a-z]` in files reachable from `@SubscribeEvent` methods |
| shim ctor not `@Deprecated` | `public ClassName\([^)]*\)\s*\{` in the record's declaring file |
| blocking IO in event handler | `Files\.(read|write|move)|new FileWriter\|new FileReader` in event-handler files |
| ThreadLocal leak | `ThreadLocal.*static` without a matching `.remove\(\)|.close\(\)` |
| back-compat overload with wrong default | search for `defaults\(\)|Default\.` fillers in back-compat overloads |

If your grep pattern would take more than one line to explain, it's probably too specific. Simplify until the pattern is a single regex.

## What "P3-DOCUMENTED" is for

Every audit surfaces "acknowledged gaps" — things that are known-broken-by-design or explicitly deferred (a documented Forge DISPENSE limitation, a Ledger action type VG intentionally doesn't support, etc.). If you omit these, you look like you missed them. If you flag them as P0/P1, you flood the noise.

**Report them as `P3-DOCUMENTED`** with the line where the doc comment lives:

```
P3-DOCUMENTED|mc-1.18.2/forge/.../ForgeEvents.java:1348|forge-gap|DISPENSE not emitted on Forge 1.18.2 (documented Z2 gap)
```

The parent's mass-fix sweep filters these out; the reviewer's completeness stays intact.

## What "grep-only" means in FILES-OPENED

You don't need to open every file you touched. If you ran a grep across the codebase to sweep a defect class, list it as:

```
FILES-OPENED
- core/src/main/java/network/vonix/guardian/core/Guardian.java (full read)
- 8x mc-*/*/common/GuardianCommands.java (lines 800-880 only — pattern search)
- grep only: `new\s+GuardianConfig(\.\w+)?\s*\(` codebase-wide, arity-classified
```

Grep-only entries prove coverage without inflating your read budget.

## Anti-pattern: two reviewers with overlapping grep patterns

When dispatching parity + perf review in the same round, they'll independently sweep the same class-defect patterns if you don't scope them. Have their contexts give each reviewer a different focus:

- Parity reviewer: cross-mod feature coverage, command-tree completeness, action-type enums, filter-token coverage, shim ctors in **test code**.
- Perf reviewer: hot-path allocations, thread safety of new caches, JDBC blocking on server thread, shim ctors in **main code**.

Grep-pattern overlap is fine as long as the FILES-OPENED lists are disjoint enough that the duplicate work is bounded.

## When to switch templates

- **Free-form audit** for the first round of a fresh codebase or fresh feature — you don't yet know what the defect classes are.
- **Per-file exhaustive listing** once you know the codebase and the goal is convergence.
- **One-off diff review** (a single PR, a single feature branch) — use the parent skill's default finding format; per-file exhaustive is overkill for scope this small.

## Related references

- `references/parent-orchestrated-review-agent-contract.md` — the fixed FILES-OPENED / ISSUES / DEFECT-CLASSES / VERDICT skeleton this pattern lives inside.
- `references/canonical-ctor-refactor-audit.md` — the specific defect class that keeps showing up when records widen; canonical example of "grep the whole codebase for the class before returning."
- `scripts/java_ctor_arity_sweep.py` — reference implementation of a codebase-wide arity classifier that feeds straight into a DEFECT-CLASSES row.

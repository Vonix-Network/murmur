# Numbered review→fix→re-review loop + money-path two-write ordering

Two durable patterns from the Tectonic Agents SaaS build (2026-07-13), under a
standing "finish everything, then loop review→fix→review till you're sure it's
good / make it industry-grade" mandate.

## 1. The numbered review loop

The loop is NOT "audit once, fix, done." It is a numbered convergence loop:

```
Wave N   (audit)     → CRITICAL / HIGH / MEDIUM / LOW findings (file:line + fix)
parent   (fix)       → fix ALL CRIT+HIGH. Small/interconnected on the MAIN THREAD
                       (shared types stay coherent); disjoint bigger ones fanned out.
Wave N+1 (re-audit)  → per-finding RESOLVED vs OPEN  +  fresh regression hunt
...repeat until a wave returns ZERO new CRIT/HIGH → loop terminates.
```

### Why numbering + per-finding verdicts matter

- **Give the re-audit the prior finding IDs.** The re-audit prompt must say
  "confirm C3, H1, H2, H3, H4, M5 are RESOLVED or still OPEN, AND find any NEW
  bug the fixes introduced." A blind re-scan can miss whether the *specific*
  fix actually landed, and can't distinguish "still broken" from "never
  looked."
- **The re-audit's real job is catching FIX-INTRODUCED regressions.** This is
  the entire reason the loop is numbered instead of one-and-done. In the real
  session wave-2 confirmed all 6 wave-1 findings RESOLVED but found 1 NEW
  MEDIUM that the H1 fix itself introduced (see §2). A single audit→fix pass
  would have shipped that regression.
- **Terminating condition is explicit:** a wave that returns zero new
  CRITICAL/HIGH. LOW/MEDIUM that are downstream-defended (no money loss / no
  cross-tenant leak) can be documented and deferred — they do not block loop
  termination.

### Session shape (real numbers)

- Wave 1: 4 parallel adversarial auditors (billing integrity, multi-tenant
  isolation+RBAC, auth/session+SSRF, control-script+completeness). Found 3
  CRITICAL + 4 HIGH + mediums.
- Fix pass: 2 disjoint CRITICALs fanned out (a DB→rate loader; a missing
  backend module + SSRF guard); the rest fixed on the main thread because they
  touched shared billing/identity types that must stay coherent.
- Wave 2: 2 re-auditors — one re-verified the billing fixes with prior IDs, one
  adversarially re-audited the NEW backend module. All 6 RESOLVED; 1 new MEDIUM.
- Fix pass: the 1 MEDIUM.
- Wave 3: 1 final confirmation gate → CLEAN → loop done.

### Separate code-fixable findings from honest infra blockers

A completeness auditor will (correctly) list gaps like "core loop is a stub",
"payment provider never hit for real", "no deployment / observability /
backups". These are BLOCKERS that need external systems, not code edits — do
NOT fake them (a synthesized provider response, a stubbed "deployed" flag
violates the finish-the-job honesty rule). Fix every code-level CRIT/HIGH now;
record the infra blockers in a STATUS doc as distinct-from-polish launch
blockers so the user steers the real fork. Update that STATUS doc as the loop
closes items so it stays honest about what's now done vs still blocked.

## 2. Money-path two-write ordering (the fix-introduced regression)

When a money/accounting path performs TWO writes for one logical event — a
usage/audit row AND a wallet debit — the ORDER matters under concurrency.

**The trap (what the H1 fix first did):** to stop "COGS booked with zero
revenue," pre-authorize by reading the wallet balance, then record usage, then
debit. Under concurrent drain, the balance read passes, the usage row is
committed, and a *concurrent* action empties the wallet before this action's
debit runs → the debit fails closed (correct, no negative balance) but the
usage row is already committed → an ORPHAN row: COGS recorded, no debit. The
pre-auth check narrowed the window but did not close it, because record-then-
debit is not atomic and the balance read is a separate, non-locking txn.

**The correct fix — DEBIT FIRST, then record:**

```
1. debit(wallet, credits)   // apply_delta does SELECT ... FOR UPDATE, fails
                            //   closed (rollback, no spend) if balance can't cover.
                            //   THIS is the single serialization gate.
2. record_usage(...)        // only runs if the debit succeeded.
3. if record_usage fails    // refund the debit so ledger + usage never diverge
   → refund(credits)          (best-effort; debit and refund are each atomic).
```

Because the debit's row-lock (`FOR UPDATE`) is the one serialized, fail-closed
operation, a hard-stop now records NOTHING — the orphan row is impossible, not
just rare. The compensating refund handles the (rare) case where the debit
succeeds but the subsequent record write fails.

**General rule:** in any two-write money path, order the writes so the
SERIALIZED, fail-closed one (the balance mutation guarded by `FOR UPDATE`) runs
FIRST, and give the second write a refund/rollback compensator. Never let the
non-locking / audit write commit before the money gate has committed.

**Verify the fix LIVE, not just by unit test.** Re-run the real integration
proof (ephemeral loopback PG, seed a funded wallet via the admin pool, call the
real function via the RLS app pool) and assert BOTH the returned money math AND
the DB side-effect (wallet balance, one usage row) after the reorder. A green
unit suite is not proof the concurrency ordering is right — the live
seed→call→assert-balance test is. (See
`parent-live-verification-money-path-first.md` §(f) for the targeted
`#[ignore]`-gated `tests/<fn>_live.rs` recipe this reuses.)

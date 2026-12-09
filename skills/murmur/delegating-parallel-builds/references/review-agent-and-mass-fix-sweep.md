# Review-agent template + parent mass-fix sweep pattern

## The problem this replaces

The default "audit → propose fix → new wave → merge → re-audit → find next → wave → merge → …" loop finds **one defect per round** because auditors return remediation plans and pick a canonical example to fix. This is fine for exploratory work but murders wall-clock and subagent budget when you need convergence to release-ready.

Real session data (VonixGuardian overnight quality-first push, 2026-07-03):

| Round | Verdict | New P0 | New P1 | Wall-clock |
|---|---|---|---|---|
| 2 | v1.3.1-required | 3 | many | ~90 min |
| 3 | v1.3.2-required | 4 | ~15 | ~90 min |
| 4 | v1.3.3-required | 1 | 3 | ~60 min |
| 5 | v1.3.4-required | 0 | 1 | ~30 min |
| 6 (**new template**) | v1.3.6-required | 0 | **96** | ~15 min review + one mass-fix wave |

Rounds 2-5 found **one** class of defect at a time even when several existed. Round 6 surfaced the entire remaining defect surface in one review.

## The template

Store the standing template at `<STATE_DIR>/REVIEW-AGENT-TEMPLATE.md`. Every review-mode dispatch context field just points at this file: "Read <STATE_DIR>/REVIEW-AGENT-TEMPLATE.md and follow that format STRICTLY."

```markdown
You are a REVIEW agent. Your ONLY deliverable is a compact, token-optimized issue list. You do NOT propose fixes, you do NOT write remediation plans, you do NOT restate context — the parent already has all that. You surface issues; the parent does a single mass-fix sweep across all reviewer output.

## Rules

1. Read files at your discretion, but declare which ones you opened (compact list).
2. For every file you open, report EVERY issue you see — every P0/P1/P2/P3. Not just the first. Do not defer any finding.
3. When you spot a defect CLASS (wrong-arg-count ctor, missing null-check, unbounded allocation), grep the ENTIRE codebase for that class before returning. List every instance. Missing instances = extra release cycles.
4. Output format is fixed. Do not add prose commentary outside the fixed sections.
5. Cite `file:line`. Never handwave.
6. If a finding is defensible or intentional (documented gap), tag as `P3-DOCUMENTED` — do NOT omit it. The parent decides scope.

## OUTPUT FORMAT — REQUIRED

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

## Anti-patterns to avoid

- Do NOT write "Recommendation: vX-required" — the parent decides scope.
- Do NOT write remediation plans, wave layouts, or fix suggestions.
- Do NOT list closed-in-prior-round items — verify closure once, drop from output.
- Do NOT hedge ("appears to", "might", "possibly"). If uncertain, still report at your best guess.
- Do NOT skip files you sampled but found nothing in — list them in FILES-OPENED anyway.

## Scope constraint

- ≤10 min wall clock.
- Read-only. No git, no gradle, no edits, no dispatch.

Deliver the report as your final message.
```

## Why the format works

1. **Fixed sections force per-file exhaustive listing.** The reviewer can't hide a second defect in prose — every issue must appear in the pipe-delimited table.
2. **DEFECT-CLASSES section forces codebase-wide sweep.** "You spotted X at file:line — grep the whole codebase for X before returning." This is the single biggest wall-clock win. It turns "1 defect surfaced" into "N similar defects surfaced" with the same budget.
3. **Cite-or-omit is enforced by format.** No prose = no waffle. The reviewer either has `file:line` or the finding doesn't fit the table.
4. **P3-DOCUMENTED as a separate severity** stops the "should I mention this acknowledged gap or not?" debate. Reviewers list them; parent decides scope.
5. **VERDICT has fixed counts.** Reviewer can't hide a "blocked" verdict behind soft language; the count fields force honesty.

## The parent mass-fix sweep

Once one review dispatch returns N issues:

1. **Cluster by file ownership.** If all N are in test files, they're one wave. If N split cleanly into "test files" vs "core+cells" vs "docs", they're 2-3 disjoint waves that can run in parallel.
2. **Fold P2s that are naturally adjacent.** If wave-A already touches `Guardian.java` for a P1, fold in the P2 on the same line range. Don't dispatch a separate P2 wave.
3. **Partition + dispatch in one shot.** Each wave subagent gets ONE compact prompt listing its exact file scope + issue list. No re-audit; no re-discovery.
4. **Wall-clock ~30 min for a full mass-sweep** vs. ~2 hours for the one-defect-per-round loop.

Real session mass-fix partition (2026-07-03):

- **96 P1s total in round-6.**
- 89 test-shim P1s → CC1 subagent (24 test files + @Deprecated on 7 back-compat ctors in GuardianConfig.java).
- 7 perf P1s → CC2 subagent (3 ForgeEvents.java + 8 GuardianCommands.java + 3 attribution memories + Guardian.java + version bump).
- File-disjoint. Both dispatched in parallel. Both landed clean in ~45 min.
- Round-7 review verified closure.

## When the mass-fix should be INLINE, not dispatched

The subagent path above assumes N is large (>20 defects, or a subset needs mechanical multi-file rewrites like the 89 test-shim sweep). **Once the review count converges to ≤15 tightly-clustered defects, do the fix inline on the main thread as a single commit.**

Signal to switch modes:
- Total P1 count ≤15.
- Defect classes ≤3.
- No wave needs a per-cell 8×N mechanical rewrite (or the rewrite is a 5-line sed-style pattern the parent can do with one Python block).
- No wave needs its own tests-directory sweep.

**Cost math:** dispatching a subagent costs 5-15 min of subagent budget + wait time even for a trivial fix. Inline main-thread `patch` calls cost 30 seconds each. At 10 defects, main-thread is 5 minutes total; dispatch is 15+ minutes minimum.

Real session (2026-07-03, round-7 → v1.3.7 DD1):
- Round-7 review returned 10 P1s across 3 tight defect classes (3 sister forge cells missing `isSameThread()` gate, 1 reload race, 4 cells' /vg config set lost-update).
- Fixed all 10 in one main-thread commit `78eeb0f` — one `patch` for the shared Guardian.java monitor, one Python `str.replace` block across 3 forge cells for the gate, one Python block across 8 cells for the config-set rewire.
- Total wall-clock: ~10 min from review return to `git commit`. Dispatching a subagent for the same scope would have cost 20-30 min minimum.

**Pattern:** review round returns → count P1s → if ≤15 and clustered, main-thread `patch` + `terminal(build)` + commit. If >15 or spans multiple mechanical dimensions, dispatch subagent partitions.

## Convergence trajectory as a stop signal

Track the P1 count across review rounds. The trajectory tells you when to stop the loop and ship.

Real session trajectory (VonixGuardian 2026-07-03, verified end-to-end):

| Round | P0 | P1 | Action | Wall-clock |
|---|---|---|---|---|
| 6 (new template) | 0 | 96 | Dispatch mass-fix wave (CC1 89 test-shims + CC2 7 perf P1s parallel) | ~45 min |
| 7 | 0 | 10 | Inline main-thread mass-fix (DD1: 3 sister-cell `isSameThread` gates + shared `CONFIG_MUTATION_LOCK` + 8-cell config-set rewire) | ~10 min |
| 8 (release gate) | 0 | 9 (all one class — the lock DD1 added ran server-side) | Inline main-thread mass-fix (EE1: hoist `/vg reload` off-thread in all 8 cells + P3 cleanup) | ~10 min |
| 9 (release gate 2) | 0 | 0 | **RELEASE-READY** → tag v1.3.7 → canary → fanout → embeds | — |

The full 96 → 10 → 9 → 0 trajectory validated the template. Both `9 → 0` rounds were inline main-thread fixes because the P1 count stayed clustered enough. Total wall-clock from switching template to shipped release: ~1.5 hours across 4 review rounds.

**Round 7 → 8 lesson:** DD1's fix introduced a new defect class (server-thread lock reintroduction) that round-8 audit caught immediately. This is normal for lock/thread-safety fixes — the "mirror image" of the fix must be audited too. See `references/lock-on-server-thread-anti-pattern.md`. Do NOT treat round-N+1 finding the mirror as a regression / carelessness — it's the standard trajectory, and the response is the mirror-image fix.

The pattern is roughly `Pn+1 ≈ Pn / 10` under this template. If a round returns MORE defects than the prior, something is wrong — probably a wave introduced regressions or the template scope widened. Investigate; do not just dispatch another wave.

Terminating conditions (any one):
- Round returns **0 P0 + 0 P1 (only P2/P3-DOCUMENTED)** → ship.
- Round returns 0 P0 + ≤3 P1s AND the P1s are all "documentation drift" or "@Deprecated on unused shim" cosmetics → ship, defer to next release.
- Two consecutive rounds return the same defect count → the reviewers are re-flagging edge-of-scope items; write the accepted-delta list into the template constraint and ship.

## The correction that produced this template (recognize the signal)

Verbatim user correction (VonixGuardian 2026-07-03, mid-audit-loop, after round 5):

> "the agents should create list of EVERY issue they find per file so we done have too many more turns"

Then, one turn later:

> "You could have them as review agents and have them come back here with detailed yet small token optimized prompts for whats wrong and you do a mass final sweep while fixing everything."

That is the signal to switch modes. If the user says any of:
- "too many turns" / "too many rounds" / "how many more waves"
- "list every / all the issues"
- "come back with what's wrong, not what to do"
- "you fix everything at once"
- "just tell me the whole surface"

...stop the one-defect-per-round loop immediately, write (or point at) the review-agent template, and switch to `review → compact list → parent mass-fix`. Do NOT ask permission — the correction is authorization to change the shape.

## Adversarial escape valve

The template intentionally **forbids remediation plans**. That's the whole point. But when reviewers see something that looks like a P0 but they're unsure about the impact, they might feel pressured to be silent. Add a `sev = ?` row: "I found this, I can't classify severity, parent should investigate." That's better than dropping the finding.

## Anti-pattern: two reviewers duplicating grep work

When dispatching parity + perf review in the same round, they'll BOTH grep for `new GuardianConfig(` if you don't scope them. Give each a focused list of areas to sweep:

- Parity: cross-mod feature coverage, action-type enums, command-tree completeness, filter-token coverage, shim ctors in TEST code.
- Perf: attribution memories, hot-path allocations, thread safety of new caches, JDBC blocking on server thread, shim ctors in MAIN code.

Overlap on grep patterns is fine as long as the target file lists are disjoint enough that duplication is bounded.

## When NOT to use this template

- **First round of a fresh audit** where you don't yet know what the defect classes are. Free-form audit finds classes; template picks them off exhaustively. Use free-form for discovery, template for convergence.
- **Any wave that's actually building/porting/refactoring code.** The template is READ-ONLY audit shape. Fixing agents get the standard delegate_task shape with FILES YOU OWN + DO NOT TOUCH blocks.
- **User asked for "one thing at a time" or is watching the fix stream live.** Compact issue lists are for parent-batched fixes; live-stream users want prose.

## Related skills

- `read-only-code-review` — the general "review this local repo, don't modify files" skill. When user dispatches YOU (main thread) as a reviewer, follow that skill. When YOU dispatch a subagent as reviewer, use THIS template.
- `parent-orchestrated-review-agent-contract.md` (in read-only-code-review) — the sub-agent contract shape that pairs with this template.

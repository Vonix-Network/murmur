# Tradurai audit playbook — "make sure X is proper, then turn on Y"

When WeedMeister says **"turn services back on after making sure [the agent is proper / fees / paper boundary / risk caps / etc.]"**, the right shape is:

1. **Don't flip switches first.** Audit first, surface verdict with citations, *then* act (or refuse).
2. **Delegate the deep read to a subagent.** The worker is ~3,400+ lines across `apps/worker/tradurai_worker/exchange/` + `agents/` + `paper_*`. Reading it all in the parent burns context and leaves the parent unable to act on the verdict. Use `delegate_task` with `toolsets=["terminal", "file"]` and tell the subagent it's **read-only**.
3. **Use the operator's own audit docs as the priors**, but treat them as priors, not as gospel. WeedMeister's lived memory of incidents trumps the post-mortem doc when they disagree (see §1.1 vs paper-leak correction).
4. **Demand citations.** The subagent's verdict is worth nothing without `file:line` references for every claim. Reject summary-only output.
5. **Surface the verdict, get operator buy-in if it's anything other than unambiguous PASS, then act.** Use `clarify` when the verdict is mixed.

## Subagent prompt skeleton

```
Repo: /var/www/tradurai. Worker code in apps/worker/tradurai_worker/.

CONTEXT FROM OPERATOR: <quote the user's framing — fees, paper boundary, risk caps, etc.>
                       <quote their stated incident cause if relevant>

You are read-only. Do NOT modify files.

Audit scope: <which subset of the 6 fee criteria / 5 boundary points / etc.>

Files most likely involved (you MUST read these — don't skip):
  <list 8-15 files with one-line role descriptions and line counts>

Tests that hint at known issues:
  <list relevant tests/test_*.py — the names often reveal the bug class>

Also check:
  /var/www/tradurai/AGENT_AUDIT_2026-06-18.md
  /var/www/tradurai/SHELVED.md
  /var/www/tradurai/FinalReview.md
  /var/www/tradurai/AgentThinking.md
  git log --oneline -50

What "proper" means for this audit:
  <enumerate the criteria, 5-7 items, concrete>

What you're hunting:
  <enumerate the bug classes, 5-7 items, specific mechanisms>

Reporting:
  A. Verdict: PASS / PASS-WITH-CAVEATS / FAIL / SAFE / NOT-SAFE / NEED-MORE-INFO
  B. Evidence list — file:line for each criterion (proves or disproves)
  C. Red flags — places a bad thing could happen
  D. Concrete recommendation: "safe to restart" or "blockers: [list]"

The operator wants verified, not flattering. Cite line numbers.
```

## Two examples from 2026-06-21

### Fee audit
- Operator said: "make sure our agent is a proper trading agent with fees in mind on kraken"
- Subagent verdict: PASS-WITH-CAVEATS (one documented relaxation in `pre_trade_gate.py:135-160`)
- Subagent ALSO flagged § 1.1 (unstop'd buys) as a blocker beyond fees — useful, but it was wrong about it being the blowup cause.

### Paper↔live boundary audit (after operator corrected the framing)
- Operator corrected: "It went from 10k to 68$ because it caught paper mode before live somehow"
- Reframed audit: read paper_mounts, paper_runtime, cycle_driver, persistence/{live,paper}_repo, exchange/{paper_broker, live_placer}, tests/test_paper_mounts_mode_flip.py
- Verdict: SAFE — boundary closed at 5 points (now memorialized in the umbrella SKILL.md).

## When to STOP and ask vs proceed autonomously

- **PASS / SAFE / unambiguously green** → proceed with the action (restart, enable, etc.).
- **PASS-WITH-CAVEATS, FAIL, mixed signals** → use `clarify` with 3-4 concrete options. Do NOT silently restart anyway.
- **The audit surfaced a NEW bug class the operator didn't mention** → surface it. Don't bury it under "verdict: SAFE."

## Operator preference: be honest about uncertainty

Per WeedMeister's profile: explicit "I'm not sure" beats confident guesses. If the subagent verdict is shaky or the audit doc and code disagree, say so. Don't paper over it.

# Model capability evidence — reviewed 2026-07-25

Public benchmark and pricing data behind the Opus-5-era routing decisions. **Re-verify
before any routing change**; boards disagree and dates drift.

## Coding capability

| Model | SWE-bench Verified | Notes | Source |
|---|---|---|---|
| **Claude Opus 5** | **97.0% ±0.76** | historical benchmark face row; $1.29/test, 577s | vals.ai 2026-07-22 |
| GPT-5.6 Sol | 96.2% ±0.86 | our independent verifier | vals.ai 2026-07-22 |
| Claude Fable 5 | 95.0% ±0.98 | 2x price, *behind* the face | vals.ai 2026-07-22 |
| Claude Mythos 5 | 95.5% | Fable's non-fallback sibling | BenchLM 2026-07-23 |
| Claude Opus 4.8 | 88.6% | fallback rung 2; 69.2% SWE-bench Pro | Anthropic-reported |
| Grok 4.5 | 94% on 15m–1h band | cheap lane, genuinely capable | vals.ai 2026-07-22 |

**Boards disagree.** BenchLM 2026-07-23 does not list Opus 5 at all and crowns Mythos 5
at 95.5%. Different harnesses and coverage. Never re-route on one leaderboard row.

SWE-bench Verified is near-saturated at the top; **SWE-bench Pro** discriminates better.

## Pricing (Anthropic official, /MTok)

| Model | Input | Output | Cache hit |
|---|---:|---:|---:|
| Opus 5 | $5 | $25 | $0.50 |
| Opus 4.8 | $5 | $25 | $0.50 |
| Fable 5 | $10 | $50 | $1 |
| Sonnet 5 | $2 | $10 (intro; $3/$15 from Sep 1) | $0.20 |
| Sonnet 4.6 | $3 | $15 | $0.30 |
| Haiku 4.5 | $1 | $5 | $0.10 |

**Tokenizer tax:** Claude 4.7+ emit ~30% more tokens for identical text than earlier
models. Cross-generation sticker comparisons are wrong by ~a third uncorrected. Opus 5
vs Sonnet 4.6 is effectively ~$6.50 vs $3, not $5 vs $3.

**Cache is the dominant lever:** $0.50 vs $5 base input = ~10x on a well-cached session.
That beats every rung shuffle combined.

## Why Fable 5 is not the face / default elevated — three reasons (Sol-tempered)

1. **Behind on coding.** 95.0% vs the face's 97.0%.
2. **2x the price** at the same 1M context, billed on *every* turn including trivial ones.
3. **Disqualifying for our workload:** a safety classifier routes any task that mentions
   **cybersecurity or biology** to Opus 4.8 mid-trajectory (69.2% SWE-bench Pro, 11.1
   points lower). Our R3/R4 work is disproportionately security and auth, so Fable would
   silently downgrade itself on exactly the work it was escalated for. Visible in the
   data as Terminal-Bench 84.3 (Fable) vs 88.0 (Mythos, same weights, no fallback).

**Counter-signal, recorded honestly:** Fable 5 leads on long-horizon depth — top
FrontierCode scorer, Agent Arena leader on confirmed task success, first past 90% on
Anthropic's long-running analytics benchmark. It has a real niche in non-security,
long-horizon design work. It is not a control-plane face or default elevated seat. Sol (2026-07-25) broadened it to deliberate non-R3 long-horizon work only.

## The face's own weakness — why Sol stays

CodeRabbit's 105-EP code-review benchmark found Opus 5 produced a *cleaner* actionable
comment stream but **caught fewer known issues than baseline** while emitting ~4x the
nitpicks. Opus 4.8 outscored Fable 5 on actionable precision (35.5% vs 32.8%) and full
precision (26.5% vs 19.4%).

Operational conclusion: the face is an excellent judge of **structure and risk** and a
mediocre **exhaustive defect finder**. Face review is therefore not a substitute for an
independent verifier on high-risk candidates — it is the routing decision, not the gate.
This is empirical support for keeping Sol risk-triggered rather than optional.

## Sourcing rules

- Vendor-reported numbers are marked as such; they are marketing-adjacent.
- Third-party aggregators (vals.ai, BenchLM, Artificial Analysis) use different harnesses
  and disagree — cite the harness and date, never a bare percentage.
- Benchmarks justify *evaluating* a model. Only a pinned eval on our own golden tasks
  justifies changing a route.

## Sol review — Fable role (2026-07-25)

Ticket `ORCH-OPTIMAL-MAP-2026-07-25`. Routera Sol (`openai/gpt-5.6-sol`). G0I Sol unavailable (`G0I_CODEX_KEY` missing).

| Opus 5 reason | Sol | Note |
|---|---|---|
| SWE-Verified 95 vs 97 | **weakened** as sole advisor lock | Coding near-tie; Fable SWE-Pro edge |
| 2× price | **valid** | Cache write amplifies |
| Cyber/bio → Opus 4.8 | **valid** | Decisive for R3-heavy Vonix |

**Role:** Fable 5 is prohibited by owner order. Default elevated plan/check = **Opus 5** when triggered. Current live planner/delegator is Grok 4.5; Luna is the default implementation/correctness lane.

Sources re-checked: vals.ai SWE-bench 2026-07-22; BenchLM compare 2026-07-25.


## OWNER BAN — Fable 5 (2026-07-25)

Owner order: **never use Fable 5** at any stage. Prior Sol “broader deliberate” is superseded. Benchmark rows above are archival only.

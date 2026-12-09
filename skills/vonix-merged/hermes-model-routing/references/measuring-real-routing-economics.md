# Measuring real routing economics from `state.db`

Never argue face/model cost from sticker price alone. This host records actual token
consumption per model; use it. Verified 2026-07-25.

## Why this exists

A full routing doctrine was ratified on price sheets and capability benchmarks, and the
owner pushed back: *"This isn't cost optimized with how much work our Oro agent does."*
The challenge was correct — no measurement of our own workload had been done. When the
data was finally pulled it **reframed the whole decision**: the dominant cost was context
replay, not model choice, and the cheap-face option was blocked by data class rather than
by quality. Both findings were invisible from pricing pages.

**Rule: before ratifying or defending a routing decision, measure the actual workload.**
Sticker price × imagined usage is not evidence.

## Where the data lives

`/root/.hermes/state.db` (SQLite; the `sqlite3` CLI is often absent — use Python).

- `session_model_usage` — per session+model: `api_call_count`, `input_tokens`,
  `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `estimated_cost_usd`,
  `actual_cost_usd`, `cost_status`, `billing_provider`.
- `sessions` — same token columns plus `model`, `message_count`, `tool_call_count`.
- `messages` — full transcript text, useful for classifying what work actually contains.

**Cost columns are effectively empty.** Observed: `cost_status` is `unknown` for 3,373 of
3,485 rows and total recorded spend is `$0.00`. Token counts are reliable; **dollars are
not**. Price the tokens yourself against a dated sheet and label the sheet.

Model names are **not normalized** — `anthropic/claude-opus-4.8`, `anthropic/claude-opus-4-8`,
and `claude-opus-4-8` are all present as separate rows. Aggregate with `LIKE` patterns or
you will badly undercount the dominant lane.

## The measurement

```python
import sqlite3
c = sqlite3.connect('/root/.hermes/state.db'); cur = c.cursor()
P = {'opus-5':(5,25,.50), 'sonnet-4-6':(3,15,.30),
     'sonnet-5':(2,10,.20), 'grok-4.5':(0.5,2.5,.05)}   # $/MTok in, out, cache-read
def cost(i, cr, o, p):
    a, b, ch = P[p]; return (i/1e6)*a + (cr/1e6)*ch + (o/1e6)*b

i, cr, o, ca = cur.execute("""SELECT SUM(input_tokens), SUM(cache_read_tokens),
  SUM(output_tokens), SUM(api_call_count) FROM session_model_usage
  WHERE model LIKE 'claude-opus-4-7%'""").fetchone()
```

Also worth running: session-size bands (`api_call_count <= 2 / <= 10 / <= 50 / 50+`) to see
where tokens actually concentrate, and cache-hit rate per model
(`cache_read / (input + cache_read)`).

## What the numbers said (real face workload, 34,785 API calls)

| Fact | Value |
|---|---|
| Cache-read share of all input | **96.3%** |
| Context replayed **per call** | **99,627 tokens** |
| Cache reads as share of face spend | **60%** |
| Fresh input / output share | 23% / 17% |

Cost of the *same* workload by face choice, and the alternative lever:

| Option | Cost | Δ |
|---|---|---|
| all-Opus-5 | $2,891 | — |
| Sonnet-4.6 face, escalate 25% to Opus 5 | $2,023 | −30% |
| all-Sonnet-4.6 | $1,734 | −40% |
| Grok-4.5 face | $289 | −90% |
| **Opus-5 face, −40% context** | **$1,932** | **−33%** |
| **Opus-5 face, −60% context** | **$1,453** | **−50%** |

Two conclusions that only measurement produces:

1. **Context hygiene is the same order of saving as swapping the face**, with zero risk,
   data-class, or judgement cost. It is the first lever, not a consolation prize.
2. **A degraded cache is worse than any face choice.** Dropping the hit rate from 96.3% to
   50% costs **3.6×** — more than the entire gap between Opus 5 and Grok.

## The trap: a 90% saving you cannot spend

Grok-4.5-as-face looks like a 10× win. Sampling 400 substantive sessions (41,354 API calls)
for credential / auth / RLS / billing / production markers:

> **96% of substantive sessions touch sensitive-class material, carrying 98% of all API calls.**

A logged-route face is barred from that 98%. So the saving applies to ~2% of traffic — it is
a price for a service that cannot legally be used. **Quantify the eligible share before
quoting a saving on a cheaper route.** Report it as "90% off the 2% that is eligible," never
as "90% off."

This is the concrete form of the standing rule *never conflate data class with competence*:
Grok's exclusion is a data-class ruling (it scores 94% on the SWE-bench 15m–1h band), and
describing it as a quality decision invites the wrong remedy.

## Honesty requirements when reporting

- Lead with the number that undercuts your own prior recommendation. Here: the cheap option
  really is 10× cheaper, and tiering really was viable at −30%.
- Say plainly which earlier claim was wrong. A blanket "Sonnet-flip retired" was too broad —
  the *old* flip was flawed because the cheap model self-assessed risk; a flip with
  **mandatory, non-waivable** escalation does not share that flaw and deserves a real eval.
- Do not accept your own architecture redesign after being corrected twice in one session.
  Offer costed options and route the decision to the owner with the pin.
- Label the price sheet with its date; multipliers on a reseller route are frequently
  unknown — write `n/a`, never an invented number.

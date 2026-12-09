# Turn loop budgets: deadline, round cap, and the answer that never happens

Use when a turn reports `reason=empty`, `reason=provider:budget`, or `reason=refused_deadline`, when tuning `turn_deadline_s` / `max_tool_rounds` / `request_timeout_s`, or before adding any per-round feature (progress updates, streaming, retry passes).

Every defect below was measured live and none of them is a crash — the bot answers, badly, which is why they survive a healthy-looking deploy.

## Measure the split before tuning either number

The two knobs are not independent: a round cap is only meaningful as `rounds × cost_per_round` against the deadline.

```bash
python3 -c "
import json
rows=[]
for l in open('/var/log/nyx/turns.jsonl'):
    try: d=json.loads(l)
    except: continue
    if d.get('reason')!='ok' or not (d.get('elapsed_s') or 0): continue
    rows.append((d.get('rounds') or 1, d['elapsed_s'], len(d.get('tools') or [])))
for name,f in (('1 round',lambda r,e,t: r<=1),('2+ rounds',lambda r,e,t: r>1),('3+ tools',lambda r,e,t: t>=3)):
    v=sorted(e for r,e,t in rows if f(r,e,t))
    if v: print(f'{name}: n={len(v)} p50={v[len(v)//2]:.2f}s p90={v[int(len(v)*0.9)]:.2f}s')
"
```

Measured shape on this deployment: 1-round turns p50 **0.05 s**, tool-heavy turns (3+ tools) p50 **11.9 s** / p90 **56.8 s**. The wait is tool rounds by an order of magnitude.

**Consequence for any per-round feature.** Answer generation is 1-4 s of a 12-57 s turn, so token streaming spends the whole effort on the fastest part. Per-ROUND progress is what makes a slow turn look alive; per-token is decoration. Both are bounded by the same budget, so decide this from the p90, not from a subjective feel.

## `rounds >= max_tool_rounds` must not take `completion.text`

A loop that ends on a round whose completion carried **tool calls** has no text by construction:

```rust
if rounds >= max_tool_rounds { answer = completion.text; break }   // empty, every time
```

The model was mid-investigation, the cap fired, and every tool result gathered so far is discarded — reported as `reason=empty` and replaced with a generic "couldn't pull a confident answer" line. The player sees a failure after the work already succeeded.

Correct shape: on the cap, issue **one final request with tools DISABLED** so the model must answer from what it has, and only fall back to the empty path if that also fails. Pin it with a test that counts offered tools on the last request (`offered.last() == 0`), because the bug is invisible from the reply.

Symptom to recognise: `reason=empty` with a HIGH `rounds` count (at or near the cap) and a non-zero tool list. That is the cap eating the answer, not a provider fault.

## `request_timeout_s` equal to `turn_deadline_s` means no failover exists

The per-call timeout is clamped to the remaining budget, so when the two numbers are equal a **single stalled connection consumes the entire turn** and the next chain link receives `BudgetExhausted` without ever being tried:

```
provider call failed  link=<primary>  error=transport error: error sending request  retry=true
provider call failed  link=<fallback>  error=turn budget exhausted before the provider answered
reason=provider:budget   rounds=0   ms=90003
```

`rounds=0` is the tell — no round was recorded because the request never completed. Keep the per-request timeout at **half or less** of the deadline so a stalled first link still leaves the fallback a full attempt. Assert the ratio in a test so a later config edit cannot silently reintroduce it.

## Size the round cap from measured cost, not from generosity

24 rounds at ~3 s/round is ~72 s of a 90 s turn: the cap could never be reached before the deadline, so it bounded nothing and the model simply ran out of time instead. Cap it to roughly `0.8 × deadline / cost_per_round` and state the arithmetic in the config comment. Verify any reduced cap against real tool-heavy questions, because a cap that is too low starts truncating legitimate multi-step research.

## Distinguish the three end states before changing anything

| `reason` | `rounds` | Meaning | Fix |
|---|---|---|---|
| `empty` | at the cap | cap fired on a tool-call round | tools-disabled final request |
| `provider:budget` | 0 | transport stall ate the deadline | lower `request_timeout_s` |
| `refused_deadline` | >0 | rounds genuinely exceeded the clock | raise deadline or lower cap |

Reading only the `reason` leads to the wrong fix in two of the three. Always read `rounds` alongside it.

## An announcement shipped as the final answer is a loop-exit defect

`is_intent_only`-style detectors catch "Let me pull…" / "I'll compile…" so a retry can produce the real answer. Two shapes defeat a naive detector and both were live:

- **The reply is one line but the promise is mid-sentence:** `"I have the full text from all four wikis. Let me compile the complete list."` A prefix-anchored match misses it. Check whether the promise is the **last clause**, not the first.
- **Splitting on sentence boundaries must drop empty segments.** `"…list." .rsplit_once('.')` returns an EMPTY tail because of the trailing period, so a `starts_with` test on the tail silently never fires on the exact string it was written for. `split(['.','!','?']).map(trim).rfind(|c| !c.is_empty())` is the shape that works.
- **Guard against catching real answers.** A legitimate answer can begin with narration and continue with facts. Require the promise to be the final clause AND keep a test that a fact-bearing reply costs no extra provider call.

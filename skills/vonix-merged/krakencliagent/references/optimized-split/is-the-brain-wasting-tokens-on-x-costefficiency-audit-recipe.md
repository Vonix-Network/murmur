# "Is the brain wasting tokens on X?" — cost/efficiency audit recipe

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

Recurring operator question shape: *"is my trading agent wasting time on futures / options / news / [thing X]"*. The answer is always a three-step audit on real evidence, not a guess. Don't theorize from the architecture diagram — the decision DB has ground truth.

```bash
cd /root/DEV/KrakenCLIAgent

# 1. Is the execution path for X even live? (config + env gate)
python3 -c "
from agent.config import load_config
cfg = load_config()
print('futures.enabled:', cfg.futures.enabled, 'mode:', cfg.futures.mode)
"
grep -clE '^KRAKEN_FUTURES_LIVE=' .env   # presence-only, never cat

# 2. How often does the brain MENTION X in its decision rationales?
#    Use the live or paper sqlite ledger — last 200 decisions is usually plenty.
python3 <<'PY'
import sqlite3, collections
c = sqlite3.connect('state/agent.live.db').cursor()
rows = c.execute("SELECT reason FROM decisions WHERE reason IS NOT NULL "
                 "ORDER BY rowid DESC LIMIT 200").fetchall()
counts = collections.Counter()
samples = {}
for (r,) in rows:
    rl = (r or '').lower()
    for kw in ['futures', 'perp', 'short', 'funding', 'leverage', 'options']:
        if kw in rl:
            counts[kw] += 1
            samples.setdefault(kw, r[:250])
for k, v in counts.most_common(): print(f' {k}: {v}')
for k, s in samples.items(): print(f'\n[{k}] {s}')
PY

# 3. Is the watcher / cron path actually fetching X-side data?
grep -rnE "kraken_futures_client|FuturesExecution|X_keyword" agent/ watcher/ | grep -v __pycache__
```

**Interpreting the result** — three failure modes a brain mention can indicate:

| Pattern | What it means | Cost impact |
|---|---|---|
| Brain mentions X **only to explain a hold** ("no futures wallet, can't short") | Strategy book has X-dependent setups, gate is off, brain re-derives this every tick | LOW — one sentence per hold. Pennies. **But:** option (2) below saves them all. |
| Brain mentions X **in a buy/sell rationale** | X is shaping live decisions; gate may need to actually fire | N/A — that's working as intended |
| Brain ingests X-side data but never references it | Wasted fetch budget + prompt tokens | MEDIUM — drop X from `fresh_ctx` or the on-demand enricher |

**Operator answer template (use this shape):**

> "Short answer: no, but it's repeatedly noticing the absence."
> Then: config-gate state + N/200 rationale hits + a concrete sample rationale + the cost magnitude + 2-3 options ordered (status quo → cheap fix → strategic move).

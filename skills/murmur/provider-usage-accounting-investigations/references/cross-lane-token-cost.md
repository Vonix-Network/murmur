# Cross-lane token cost: local ledgers, rate cards, and per-lane comparison

"Which model is cheaper for this build" is answerable only from per-turn usage records and the provider's own field
multipliers. Both halves are local; neither is in the CLI's stdout.

## Where the ledgers are

| Lane | Local record | Fields |
|---|---|---|
| Claude Code (`claude -p`) | `~/.claude/projects/<cwd-slug>/<run-uuid>.jsonl`, one file per invocation | `message.usage.{input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens}` |
| Codex CLI (`codex exec`) | `~/.codex/sessions/YYYY/MM/DD/rollout-<ts>-<uuid>.jsonl` | `payload.info.total_token_usage.{input_tokens, cached_input_tokens, output_tokens, reasoning_output_tokens}` (from `token_count` events) |
| Antigravity / Gemini (AGY, subscription) | no per-call token record | report the lane as subscription-priced, do not invent a number |

The Codex record's `payload.cwd` identifies which project a rollout belongs to when several agents ran that day:

```bash
python - <<'PY'
import json, glob, os
for f in sorted(glob.glob(os.path.expanduser('~/.codex/sessions/*/*/*/*.jsonl')), key=os.path.getmtime)[-6:]:
    cwd, tot = None, {}
    for line in open(f, encoding='utf8', errors='ignore'):
        try: d = json.loads(line)
        except Exception: continue
        p = d.get('payload') or {}
        cwd = p.get('cwd') or cwd
        u = (p.get('info') or {}).get('total_token_usage')
        if u: tot = u
    print(os.path.basename(f)[:34], 'cwd=', cwd, tot)
PY
```

- **Codex's printed `tokens used` is the last turn, not the run total.** A run that prints `tokens used / 94,074` can
  have 3.5M cumulative input with 3.4M of it cached. Quote the ledger, not the printout.
- Codex reports **cached input inside `input_tokens`** as a subset; subtract rather than adding them.

## Rate cards: ask, do not guess

Routera's `/v1/models` is live and returns 28 models, but it carries **no pricing fields** and `/v1/pricing` does not
exist (`route_not_found`). Per-field multipliers are not discoverable from the API — ask the owner for the rate card
and label anything you derive without it as an estimate.

Known shape on this account (base **$0.30 per 1M tokens**, per-field multipliers of that base):

| field | multiplier | effective |
|---|---|---|
| input + output | 2.3x | $0.69 / M |
| cache read | 0.23x | $0.069 / M |
| cache write | 4.6x | $1.38 / M |

```python
R = {'io': 0.69, 'cr': 0.069, 'cw': 1.38}   # per 1M tokens
cost = (i + o) * R['io'] / 1e6 + cr * R['cr'] / 1e6 + cw * R['cw'] / 1e6
```

**Cache write is usually the dominant line, not cache read.** At 4.6x a write costs ~20x a read, so a long exploration
run can spend nearly half its money re-establishing a prefix. Operational rule: **fewer, larger turns beat many small
ones** at this rate card — one run at 87 turns spent $1.79 of its $3.03 on cache write, and its continuation at 70
turns cost $0.73 in total.

## Reporting a multi-lane comparison

Quote per lane, in one table, before any quality claim:

- tokens as `i / o / cr / cw` plus turn count, from the ledger;
- dollars at the stated rate card, marked **exact** (owner-supplied multipliers for that model) or **estimate**;
- the artifact the lane actually produced (path + gate result), because a lane that spent millions and timed out
  produced nothing to compare;
- cache reads usually dominate token *volume* while cache writes dominate *cost* — say which column the money is in.

A premium lane that costs 14x a single-shot lane and 6000x a cheap lane is not automatically wrong — it can be buying
the one property no gate measures (focal hierarchy, readability, silhouette). State what the extra money bought and
let the owner price it.

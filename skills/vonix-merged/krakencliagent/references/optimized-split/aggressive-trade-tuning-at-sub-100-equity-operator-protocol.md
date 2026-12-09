# Aggressive-trade tuning at sub-$100 equity (operator protocol)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

When the operator says "make money" / "3x my $X" at small equity, response shape = **knob table with trade-offs → ONE confirm question → ship**. Never silently patch, never yolo.

Five interacting blockers at ~$68 spot tier-0:

| Knob | Default | Why it blocks | Realistic patch |
|---|---|---|---|
| `risk.min_balance_usd` | 100 | Sizing gate denies every open silently | **40** ($28 buffer) |
| `risk.per_trade_risk_pct` | 0.75 | $0.51 stop on $68 is tighter than ATR | **5.0** ($3.40/trade) |
| `risk.max_position_notional_pct` | 25 | $17 max position, tight vs min_size | **40** ($27 cap) |
| `fees.taker_bps` (164bps RT) | 80 bps | Most chop edges <100 bps | maker-first → 84 bps RT (`prefer_maker_when_possible: true`) |
| Spot-only | n/a | No trend_down/euphoria_trim shorts | Kraken Futures at 1× cap, separate $25-30 |

Three paths to present:
1. **Smart aggressive** — maker + futures 1× + tighter chop. 2× opportunity set, ~30% chance of $40-50 dd first.
2. **Spot-only aggressive** — maker + tighter chop. ~20% dd chance.
3. **Scientific test (default)** — maker-first ONLY, leave floors. 24-48h observation, then escalate one knob.

**Default to path 3** unless N≥10 trades observed. Hard NOs: disable fee gate, `size_frac > 30%`, futures >1×, trading illiquid universe entrants on first wake.

#!/usr/bin/env python3
"""Audit KrakenCLIAgent reflections.strategy values.

Flags rows where the `strategy` column holds a watcher TRIGGER name
(heartbeat, atr_move, prescan_fresh_setup, universe_entrant, macro_anomaly,
kill_switch, sl_approach, volume_surge) instead of an actual strategy from
agent/strategies.py::STRATEGIES. Trigger names in this column mean the
close-trade pipeline is writing the wake-up reason instead of the brain's
picked strategy — the daily PnL summary will look wrong as a result.

Usage:
    cd /root/DEV/KrakenCLIAgent && python3 scripts/audit_reflections_strategy.py

Exit code 0 always; this is diagnostic only.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

REPO = Path("/root/DEV/KrakenCLIAgent")

# Canonical strategy names — keep in sync with agent/strategies.py::STRATEGIES
REAL_STRATEGIES = {
    "ema_trend_pullback",
    "donchian_breakout",
    "mean_revert_chop",
    "vol_compression_breakout",
    "news_catalyst_momentum",
    "options_skew_reversal",
    "gex_pin_fade",
    "funding_basis_carry",
    "panic_exit",
    "euphoria_trim",
    "momentum_breakout_retest",
    "range_fade_with_book",
}

# Watcher trigger names that are NOT strategies but commonly leak into the column
WATCHER_TRIGGERS = {
    "heartbeat",
    "atr_move",
    "prescan_fresh_setup",
    "universe_entrant",
    "macro_anomaly",
    "kill_switch",
    "sl_approach",
    "volume_surge",
}


def audit_one(db_path: Path) -> None:
    if not db_path.exists():
        print(f"[skip] {db_path.name} (does not exist)")
        return
    try:
        conn = sqlite3.connect(db_path)
        rows = conn.execute(
            "SELECT strategy, COUNT(*), "
            "SUM(CASE WHEN pnl_usd IS NULL THEN 1 ELSE 0 END) AS null_pnl "
            "FROM reflections GROUP BY strategy ORDER BY 2 DESC"
        ).fetchall()
    except sqlite3.OperationalError as e:
        print(f"[skip] {db_path.name}: {e}")
        return

    if not rows:
        print(f"[ok]   {db_path.name}: reflections empty")
        return

    print(f"\n=== {db_path.name} ===")
    print(f"{'strategy':<30} {'count':>7} {'null_pnl':>9}  flag")
    print("-" * 60)
    contaminated = 0
    unknown = 0
    real = 0
    for strat, n, null_pnl in rows:
        s = strat or "(NULL)"
        if strat in WATCHER_TRIGGERS:
            flag = "TRIGGER-CONTAMINATION"
            contaminated += n
        elif strat in REAL_STRATEGIES:
            flag = "ok"
            real += n
        else:
            flag = "unknown"
            unknown += n
        print(f"{s:<30} {n:>7} {null_pnl or 0:>9}  {flag}")
    print(f"\nTotals: real={real}  trigger-contamination={contaminated}  unknown={unknown}")
    if contaminated > 0:
        print(
            "\n*** Trigger-contamination > 0. Something is writing watcher trigger "
            "names into reflections.strategy. Trace callers of "
            "TradeJournal.record_closed_trade / Persistence reflection inserts "
            "and find the bad strategy= argument."
        )


def main() -> int:
    state_dir = REPO / "state"
    if not state_dir.exists():
        print(f"state dir not found: {state_dir}", file=sys.stderr)
        return 0
    for db in sorted(state_dir.glob("agent*.db")):
        audit_one(db)
    return 0


if __name__ == "__main__":
    sys.exit(main())

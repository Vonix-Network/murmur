#!/usr/bin/env python3
"""handle_tick.py — process ONE tick-request from the kraken-watcher daemon.

Invocation:
    cd /root/DEV/KrakenCLIAgent && \\
      HERMES_PROFILE=trader .venv/bin/python \\
        ~/.hermes/profiles/trader/skills/kraken-trader-tick/scripts/handle_tick.py \\
        [--research-file /path/to/research.json]

This script is the ONLY consumer of the Anthropic API in the trader stack.
It deliberately reuses agent/* code paths (OpusEngine, risk.evaluate,
ExecutionEngine, Persistence, hermes_notify) — DO NOT reimplement those.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import glob
import json
import os
import pathlib
import shutil
import sys
import time
import traceback
from dataclasses import replace

# Ensure the KrakenCLIAgent repo is importable regardless of cwd.
REPO_ROOT = pathlib.Path("/root/DEV/KrakenCLIAgent")
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

STATE_DIR = REPO_ROOT / "state"
TICK_REQ_DIR = STATE_DIR / "tick_requests"
PROCESSED_DIR = TICK_REQ_DIR / "processed"


def _pick_oldest_request() -> pathlib.Path | None:
    """Return oldest *.json directly under tick_requests/ (skip processed/)."""
    if not TICK_REQ_DIR.exists():
        return None
    candidates = [p for p in TICK_REQ_DIR.glob("*.json") if p.is_file()]
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.stat().st_mtime)
    return candidates[0]


def _archive(req_path: pathlib.Path, suffix: str = "") -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    dest = PROCESSED_DIR / (req_path.stem + suffix + req_path.suffix)
    try:
        shutil.move(str(req_path), dest)
    except Exception:
        # Best-effort; never let archive failure crash the tick.
        pass


def _load_json(p: pathlib.Path) -> dict:
    with p.open("r") as f:
        return json.load(f)


async def _amain(args) -> int:
    from agent.config import load_config, load_secrets
    from agent.observability import (
        configure_logging,
        decision_audit,
        get_logger,
        hermes_notify,
        format_decision_message,
    )
    try:
        from agent.notifier import TraderNotifier  # rich Discord embeds
    except ImportError:
        TraderNotifier = None  # type: ignore[assignment]
    from agent.opus_engine import OpusEngine
    from agent.persistence import Persistence
    from agent.risk import Decision, Position, RiskState, evaluate
    from agent.execution import ExecutionEngine
    from agent.kraken_client import KrakenClient
    from agent.tools import TOOL_SCHEMAS

    log = get_logger("kraken-trader-tick")

    # 1) pick oldest request
    req_path = _pick_oldest_request()
    if req_path is None:
        log.info("no_pending_ticks")
        return 0

    try:
        req = _load_json(req_path)
    except Exception as e:
        log.error("request_parse_failed", path=str(req_path), error=str(e))
        _archive(req_path, suffix=".bad")
        return 2

    # ------------------------------------------------------------------
    # kind=plan branch — brain's network-survey path. Bypasses the entire
    # decision/risk/execution flow; just (re)writes watcher_config + next_wake.
    # ------------------------------------------------------------------
    if (req.get("kind") or "").strip() == "plan":
        try:
            from agent.planner import run_plan
        except Exception as e:
            log.error("planner_import_failed", error=str(e), tb=traceback.format_exc())
            _archive(req_path, suffix=".bad")
            return 2

        plan_notifier = None
        if TraderNotifier is not None:
            try:
                _secrets = load_secrets()
                _cfg = load_config(str(REPO_ROOT / "config.yaml"))
                _live = bool(_secrets.get("kraken_live")) or os.environ.get("KRAKEN_LIVE") == "1"
                _mode = "live" if _live and _cfg.mode == "live" else _cfg.mode
                plan_notifier = TraderNotifier(mode=_mode)
            except Exception as e:
                log.debug("plan_notifier_construct_failed", error=str(e))
                plan_notifier = None

        try:
            result = await run_plan(req, logger=log, notifier=plan_notifier)
            log.info("plan_done", **(result or {}))
        except Exception as e:
            log.error("plan_failed", error=str(e), tb=traceback.format_exc())
            _archive(req_path, suffix=".bad")
            return 1
        finally:
            if plan_notifier is not None:
                with contextlib.suppress(Exception):
                    await plan_notifier.aclose()

        _archive(req_path)
        return 0

    trigger = (req.get("trigger") or "unknown").strip()
    # Schema compatibility shim: the kraken-watcher daemon writes
    # focus_symbols/snapshot_ref/priority; this script expects
    # symbols/snapshot_path/magnitude. Map them so both layouts work.
    if "focus_symbols" in req and "symbols" not in req:
        req["symbols"] = req["focus_symbols"]
    if "snapshot_ref" in req and "snapshot_path" not in req:
        req["snapshot_path"] = req["snapshot_ref"]
    if "priority" in req and "magnitude" not in req:
        req["magnitude"] = {"urgent": "high", "normal": "med", "review": "low"}.get(
            req["priority"], "low"
        )
    magnitude = (req.get("magnitude") or "low").strip()
    symbols = list(req.get("symbols") or [])[:3]
    snapshot_path = req.get("snapshot_path")
    req_id = req.get("id") or req_path.stem
    notes = req.get("notes") or ""

    # Schema fallback: some triggers (macro_anomaly, heartbeat) intentionally
    # ship empty focus_symbols because they're market-wide signals, not
    # per-symbol. Fall back to watcher_config.hot_symbols (brain-chosen) so
    # the brain still sees the event instead of silently archiving as .bad.
    if not symbols:
        try:
            _cfg_path = REPO_ROOT / "state" / "watcher_config.json"
            if _cfg_path.exists():
                _wc = json.loads(_cfg_path.read_text())
                symbols = list(_wc.get("hot_symbols") or [])[:3]
        except Exception:
            symbols = []
        if not symbols:
            symbols = ["BTC/USD", "ETH/USD", "SOL/USD"]
        log.info("request_focus_fallback_to_hot_symbols",
                 trigger=trigger, hot_symbols=symbols)

    if not symbols or not snapshot_path:
        log.error("request_invalid", id=req_id, symbols=symbols, snapshot_path=snapshot_path)
        _archive(req_path, suffix=".bad")
        return 2

    try:
        snap = _load_json(pathlib.Path(snapshot_path))
    except Exception as e:
        log.error("snapshot_load_failed", path=snapshot_path, error=str(e))
        _archive(req_path, suffix=".bad")
        return 2

    # 2) optional research findings (passed in by the orchestrating Hermes turn)
    research = None
    if args.research_file:
        try:
            research = _load_json(pathlib.Path(args.research_file))
        except Exception as e:
            log.warning("research_load_failed", error=str(e))
            research = None

    # 3) bring up config + persistence + clients (reusing trader code paths)
    config = load_config(str(REPO_ROOT / "config.yaml"))
    secrets = load_secrets()
    configure_logging(config.log_path)

    live = bool(secrets.get("kraken_live")) or os.environ.get("KRAKEN_LIVE") == "1"
    if config.mode == "live" and not live:
        log.error("live_requires_env")
        return 1
    mode = "live" if live and config.mode == "live" else config.mode

    persistence = Persistence(config.db_path, mode=mode)
    await persistence.init()

    kraken = KrakenClient(
        api_key=secrets.get("kraken_api_key"),
        api_secret_file=secrets.get("kraken_api_secret_file"),
    )

    opus = OpusEngine(
        model=config.api.anthropic_model,
        max_tokens=config.api.anthropic_max_tokens,
        thinking_budget=config.api.thinking_budget_tokens,
        # Up to 4 tool turns before `decide`: the brain can issue 0-3 query_*
        # calls (orderbook, ohlc, recent_trades, options, news, compute_indicator)
        # to fill data gaps before committing to a decision. Cap was 1 historically
        # which made all query_* tools unreachable — brain could only see what
        # was pre-loaded into context. Now it can ask for what it needs.
        max_tool_turns=int(getattr(config.api, "max_tool_turns", 4) or 4),
        api_key=secrets.get("anthropic_api_key"),
        base_url=secrets.get("anthropic_base_url"),
        tool_schemas=TOOL_SCHEMAS,
    )

    symbols_map = {s.symbol: s.kraken_pair for s in config.symbols}
    symbol_cfgs = {s.symbol: s for s in config.symbols}

    execution = ExecutionEngine(
        kraken,
        persistence,
        mode=mode,
        deadman_seconds=config.risk.cancel_after_seconds,
        symbols_map=symbols_map,
    )

    # Optional futures execution engine (constructed only when enabled + triple-gate passes).
    # Brain selects via decide(market='futures'); spot remains the default.
    futures_execution = None
    futures_cfg = getattr(config, "futures", None)
    if futures_cfg is not None and getattr(futures_cfg, "enabled", False):
        try:
            from agent.execution.futures_engine import FuturesExecutionEngine
            from agent.kraken_futures_client import KrakenFuturesClient
            futures_mode = getattr(futures_cfg, "mode", "paper")
            # Triple-gate enforcement for live: env + flag + config-mode. The
            # CLI flag check happens in __main__; here we re-verify env+mode as
            # defense-in-depth (cron path bypasses argparse).
            if futures_mode == "live" and os.environ.get("KRAKEN_FUTURES_LIVE") != "1":
                log.warning("futures_live_gate_blocked", reason="KRAKEN_FUTURES_LIVE env not set")
                futures_mode = "paper"
            futures_kraken = KrakenFuturesClient(
                paper_mode=(futures_mode == "paper"),
            )
            futures_execution = FuturesExecutionEngine(
                futures_kraken,
                mode=futures_mode,
                post_only_default=getattr(futures_cfg, "prefer_maker_when_possible", True),
                max_leverage=float(getattr(futures_cfg, "max_leverage", 1.0)),
            )
            log.info(
                "futures_engine_ready",
                mode=futures_mode,
                max_leverage=float(getattr(futures_cfg, "max_leverage", 1.0)),
            )
        except Exception as e:
            log.warning("futures_engine_init_failed", error=str(e), tb=traceback.format_exc())
            futures_execution = None

    # 4) Build focused context blocks straight from snapshot. The snapshot
    # already mirrors loop._build_signals output, so we slice + reformat
    # rather than recomputing indicators.
    feats_by_sym = snap.get("feats_by_sym") or {}
    positions_raw = snap.get("positions") or []
    equity_usd = float(snap.get("equity_usd") or 0.0)
    day_start_equity = float(snap.get("day_start_equity") or equity_usd or 0.0)
    prescan_by_sym = snap.get("prescan_by_sym") or {}
    reflections_by_sym_all = snap.get("reflections_by_sym") or {}
    macro_envelope = snap.get("macro_envelope")
    freshness_map = snap.get("freshness_map") or {}
    news_brief = snap.get("news_brief")

    # Position objects for the risk state.
    positions: list[Position] = []
    for p in positions_raw:
        try:
            positions.append(
                Position(
                    symbol=p.get("symbol"),
                    side=p.get("side", "long"),
                    size_base=float(p.get("size_base", 0.0) or 0.0),
                    avg_entry=float(p.get("avg_entry", 0.0) or 0.0),
                    unrealized_pnl=float(p.get("unrealized_pnl", 0.0) or 0.0),
                )
            )
        except Exception:
            continue

    risk_state = RiskState(
        equity_usd=equity_usd,
        day_start_equity=day_start_equity,
        positions={p.symbol: p for p in positions},
        orders_last_minute=int(snap.get("orders_last_minute") or 0),
        kill_switch=bool(snap.get("kill_switch", False)),
        symbol_correlations={},
    )

    # Focus: restrict feats / reflections / prescan to the request's symbols.
    focused_feats = {s: feats_by_sym.get(s, {}) for s in symbols if s in feats_by_sym}
    focused_reflections = {s: reflections_by_sym_all.get(s, []) for s in symbols}
    focused_prescan = {s: prescan_by_sym.get(s, []) for s in symbols}
    focused_positions = {s: p.__dict__ for s, p in risk_state.positions.items() if s in symbols}

    # On-demand enrichment for universe-entrant symbols that aren't in the
    # watcher's hot loop (BTC/ETH/SOL). The watcher snapshot only contains
    # precomputed feats for those three — when the brain is asked to opine on
    # ARX/USD or SYND/USD it would otherwise see freshness=null, regime=null,
    # microstructure=null and (correctly) refuse to trade. This patches the
    # gap by pulling REST OHLC + ticker + book + trades for missing focus
    # symbols and computing the same feature stack the hot path uses.
    missing = [s for s in symbols if s not in focused_feats or (focused_feats.get(s) or {}).get("incomplete")]
    if missing:
        try:
            from agent.on_demand_features import (
                enrich_focus_symbols,
                load_pair_lookup,
                synthesize_kraken_pair,
            )
            pair_lookup = load_pair_lookup(REPO_ROOT / "state" / "watchlist.json")
            # Also seed from in-process config (BTC/ETH/SOL canonical pairs)
            # so on-demand can still run when the watchlist hasn't refreshed.
            for sc in config.symbols:
                pair_lookup.setdefault(sc.symbol, sc.kraken_pair)
            # Last-resort altname guess for universe entrants that cycled
            # out of the top-25 watchlist before the brain woke up. Kraken
            # accepts the altname form for the vast majority of USD pairs.
            for sym in missing:
                if sym not in pair_lookup:
                    guess = synthesize_kraken_pair(sym)
                    if guess:
                        pair_lookup[sym] = guess
            feats_delta, fresh_delta = await enrich_focus_symbols(
                kraken=kraken,
                focus_symbols=symbols,
                missing_only=missing,
                pair_lookup=pair_lookup,
                logger=log,
            )
            for sym, f in feats_delta.items():
                focused_feats[sym] = f
            # freshness_map mutated below at the fresh_payload assembly
            freshness_map = dict(freshness_map)
            freshness_map.update(fresh_delta)
        except Exception as e:
            log.warning(
                "on_demand_enrich_unexpected_error",
                error=str(e),
                tb=traceback.format_exc()[:500],
            )

    # Fee block — mirror loop._build_contexts shape (brain reads this to
    # gate edge vs. roundtrip breakeven).
    fees_cfg = getattr(config, "fees", None)
    fees_block = None
    if fees_cfg is not None:
        taker = float(fees_cfg.taker_bps)
        maker = float(fees_cfg.maker_bps)
        slip = float(fees_cfg.slippage_bps_per_leg)
        prefer_maker = bool(getattr(fees_cfg, "prefer_maker_when_possible", True))
        maker_rt = 2 * (maker + slip)
        taker_rt = 2 * (taker + slip)
        maker_taker_rt = (taker + slip) + (maker + slip)
        # The execution engine post_only_default=True means entries route as
        # maker-first with a taker fallback only on watchdog forced exits.
        # The brain should evaluate edge against the maker_maker breakeven —
        # that's the realistic round-trip cost. Use taker_taker only when the
        # decision is a forced market exit (stop trip, kill switch).
        headline_rt = maker_rt if prefer_maker else taker_rt
        fees_block = {
            "schedule": "kraken_pro_spot_tier0",
            "taker_bps_per_leg": taker,
            "maker_bps_per_leg": maker,
            "assumed_slippage_bps_per_leg": slip,
            "prefer_maker_when_possible": prefer_maker,
            "headline_breakeven_bps_roundtrip": headline_rt,
            "routing": "maker_first_post_only" if prefer_maker else "taker_market",
            "breakeven_bps_roundtrip": {
                "taker_taker": taker_rt,
                "maker_maker": maker_rt,
                "maker_taker": maker_taker_rt,
            },
            "min_edge_after_fees_bps": float(fees_cfg.min_edge_after_fees_bps),
        }

    slow = json.dumps(
        {
            "positions": {
                s: {"side": p["side"], "size_bucket": round(float(p["size_base"]), 4)}
                for s, p in focused_positions.items()
            },
            "equity_bucket_usd": round(equity_usd, -2),
            "kill_switch": risk_state.kill_switch,
            "fees": fees_block,
            "mode": mode,
        },
        default=str,
        sort_keys=True,
    )

    medium = json.dumps(
        {
            sym: {
                "trend": f.get("trend"),
                "volatility": f.get("volatility"),
                "structure": f.get("structure"),
                "options": f.get("options"),
                "regime": f.get("regime"),
            }
            for sym, f in focused_feats.items()
        },
        default=str,
        sort_keys=True,
    )

    fresh_payload = {
        "_trigger": {
            "trigger": trigger,
            "magnitude": magnitude,
            "notes": notes,
        },
        "_live": {
            "equity_usd": equity_usd,
            "positions_pnl": {
                s: p.unrealized_pnl for s, p in risk_state.positions.items()
            },
        },
        "_freshness": {s: freshness_map.get(s) for s in symbols},
        **{
            sym: {
                "ts": int(f.get("ts") or 0),
                "price": f.get("price"),
                "momentum": f.get("momentum"),
                "microstructure": f.get("microstructure"),
                "regime_confidence": f.get("regime_confidence"),
                "prescan": focused_prescan.get(sym, []),
                "reflections": focused_reflections.get(sym, []),
            }
            for sym, f in focused_feats.items()
        },
    }
    if macro_envelope is not None:
        fresh_payload["_macro"] = macro_envelope
    if news_brief is not None:
        fresh_payload["_news_brief"] = news_brief

    # Universe ranking — give the brain visibility into WHAT ELSE the scanner
    # is seeing right now, not just the focused symbol the watcher woke us on.
    # Without this block the brain has no idea the universe contains 24 other
    # scored pairs; with it, it can reason "RIZE entered, but DASH scored
    # higher and POPCAT has cleaner microstructure — why was I woken on RIZE?"
    # Trimmed to top-15 with score_parts to keep token cost bounded (~3000
    # tokens; we already pay similar for _catalysts).
    try:
        watchlist_path = REPO_ROOT / "state" / "watchlist.json"
        if watchlist_path.exists():
            wl = json.loads(watchlist_path.read_text())
            pairs = (wl.get("pairs") or [])[:15]
            if pairs:
                fresh_payload["_universe_top"] = {
                    "scoring_version": wl.get("scoring_version") or "?",
                    "scanned_at_ts": wl.get("scanned_at_ts") or wl.get("ts"),
                    "pairs": [
                        {
                            "symbol": p.get("symbol"),
                            "score": p.get("score"),
                            "vol_24h_usd": p.get("vol_24h_usd"),
                            "spread_bps": p.get("spread_bps"),
                            "signals": p.get("signals") or {},
                            "score_parts": p.get("score_parts") or {},
                        }
                        for p in pairs
                    ],
                    "notes": (
                        "Top-15 of watchlist (regime-conditional scoring v2). "
                        "Use this to (a) sanity-check whether the focused symbol "
                        "is actually the best opportunity right now and (b) if "
                        "the focus is a hold, consider whether any other pair "
                        "deserves a query_ohlc/query_orderbook call before deciding."
                    ),
                }
    except Exception as _e:
        log.debug("universe_top_inject_failed", error=str(_e))

    # Futures context block — brain reads this BEFORE deciding to route a
    # trade to futures. Tells it whether the futures wallet is funded, what
    # the live max-leverage cap is, and what fees apply. Omitted entirely
    # when futures is disabled — the absence is the signal to stay on spot.
    if futures_execution is not None and futures_cfg is not None:
        futures_eq = float(snap.get("futures_equity_usd") or 0.0)
        fresh_payload["_futures"] = {
            "enabled": True,
            "mode": getattr(futures_cfg, "mode", "paper"),
            "wallet_equity_usd": futures_eq,
            "max_leverage": float(getattr(futures_cfg, "max_leverage", 1.0)),
            "taker_bps": float(getattr(futures_cfg, "taker_bps", 5.0)),
            "maker_bps": float(getattr(futures_cfg, "maker_bps", 2.0)),
            "min_edge_after_fees_bps": float(getattr(futures_cfg, "min_edge_after_fees_bps", 10.0)),
            "headline_breakeven_bps_roundtrip": float(
                2.0 * getattr(futures_cfg, "maker_bps", 2.0)
                + 2.0 * getattr(futures_cfg, "slippage_bps_per_leg", 1.0)
            ),
            "routing": "maker_first_post_only",
            "notes": (
                "Set decide(market='futures') to route here. Adapter HARD-rejects "
                "any trade exceeding 1.0x leverage. Wallet equity 0 = futures unusable, "
                "stay on spot. Use for shorts in trend_down regimes or when spot fee "
                "wall blocks an otherwise valid setup."
            ),
        }

    # Catalysts dispatcher — shared synthesis of market-moving events from
    # news + macro + onchain. Read-only consumer of state/catalysts.json
    # which the watcher's macro loop refreshes every 5 min. We surface up
    # to 15 most-recent catalysts to the brain so it has Tradurai-grade
    # situational awareness without paying for an LLM pass per tick.
    try:
        catalysts_path = REPO_ROOT / "state" / "catalysts.json"
        if catalysts_path.exists():
            cdata = json.loads(catalysts_path.read_text())
            recent_catalysts = cdata if isinstance(cdata, list) else cdata.get("catalysts", [])
            if recent_catalysts:
                # Filter to relevant symbols + global catalysts (symbol=None)
                rel = [
                    c for c in recent_catalysts
                    if not c.get("symbol") or c.get("symbol") in symbols
                ][:15]
                if rel:
                    fresh_payload["_catalysts"] = rel
    except Exception as e:
        log.debug("catalysts_load_skipped", error=str(e))

    # Aggregate news sentiment per focus symbol from the LLM-tagged
    # sentiment cache (state/news_sentiment.json). Falls back silently if
    # the engine hasn't run yet.
    try:
        sent_path = REPO_ROOT / "state" / "news_sentiment.json"
        if sent_path.exists():
            sentiment_state = json.loads(sent_path.read_text())
            tags = sentiment_state if isinstance(sentiment_state, list) else sentiment_state.get("tags", [])
            if tags:
                # 1h window aggregate per symbol
                now = time.time()
                per_sym: dict[str, dict] = {}
                for t in tags:
                    ts_t = float(t.get("classified_at") or 0.0)
                    if now - ts_t > 3600:
                        continue
                    pol = (t.get("polarity") or "neutral").lower()
                    imp = float(t.get("importance") or 0.0)
                    for s in (t.get("affected_symbols") or []):
                        if s not in symbols:
                            continue
                        agg = per_sym.setdefault(s, {"polarity_score": 0.0, "count": 0, "sum_importance": 0.0})
                        sign = 1.0 if pol == "bullish" else (-1.0 if pol == "bearish" else 0.0)
                        agg["polarity_score"] += sign * imp
                        agg["count"] += 1
                        agg["sum_importance"] += imp
                if per_sym:
                    # Normalize polarity_score to [-1, 1] by sum_importance
                    for s, agg in per_sym.items():
                        if agg["sum_importance"] > 0:
                            agg["polarity_score"] = round(agg["polarity_score"] / agg["sum_importance"], 3)
                        agg["avg_importance"] = round(agg["sum_importance"] / max(1, agg["count"]), 3)
                        agg.pop("sum_importance", None)
                    fresh_payload["_news_sentiment"] = per_sym
    except Exception as e:
        log.debug("news_sentiment_load_skipped", error=str(e))

    # Funding/OI z-score anomalies from the FundingOIScanner (15-min refresh
    # in the watcher macro loop). Surface only non-zero anomalies to keep
    # the context lean. The scanner uses Coinalyze symbols (e.g.
    # 'BTCUSD_PERP.A'); we normalize back to our trading symbols.
    try:
        funding_path = REPO_ROOT / "state" / "funding_history.json"
        if funding_path.exists():
            fdata = json.loads(funding_path.read_text())
            latest = fdata.get("latest") if isinstance(fdata, dict) else None
            if latest and isinstance(latest, dict):
                # Map BTCUSD_PERP.A -> XBT/USD, ETHUSD_PERP.A -> ETH/USD, etc.
                def _norm(coinalyze_sym: str) -> str | None:
                    base = coinalyze_sym.split("USD_PERP")[0]
                    if base == "BTC":
                        base = "XBT"
                    candidate = f"{base}/USD"
                    return candidate if candidate in symbols else None
                rel_funding = {}
                for csym, snap in latest.items():
                    our_sym = _norm(csym)
                    if our_sym:
                        rel_funding[our_sym] = snap
                if rel_funding:
                    fresh_payload["_funding_oi"] = rel_funding
    except Exception as e:
        log.debug("funding_oi_load_skipped", error=str(e))

    # News fallback: only ship per-symbol news_top_3 when the catalysts
    # dispatcher had nothing (empty file or filter dropped everything).
    # _catalysts is the canonical synthesis when present — duplicating
    # raw headlines on top wastes tokens. Capped at top-3 to stay lean.
    if "_catalysts" not in fresh_payload:
        per_sym_news = {}
        for sym, f in focused_feats.items():
            nt = ((f.get("news") or {}).get("top_5") or [])[:3]
            if nt:
                per_sym_news[sym] = nt
        if per_sym_news:
            fresh_payload["_news_fallback"] = per_sym_news

    if research is not None:
        # Inline ONLY the brain-safe fields. Sources are logged but not surfaced.
        # Symbol is already the focus — no need to echo it back in the payload.
        fresh_payload["_research"] = {
            "summary": research.get("summary"),
            "bullets": research.get("bullets") or [],
        }
        log.info(
            "research_attached",
            symbol=research.get("symbol"),
            sources=research.get("sources") or [],
            confidence=research.get("confidence"),
        )

    # Hermes-powered self-memory: surface the brain's own recent learnings.
    # `HermesMemoryBridge.read_recent()` resolves the path off HERMES_PROFILE
    # (set by the cron / run_tick.sh wrapper). When no profile is bound this is
    # a no-op — the brain just doesn't see any prior memory. Budgeted to 8
    # entries × 1800 chars so it can't dominate the fresh_ctx leg.
    try:
        from agent.hermes_memory import default_bridge as _mem_bridge
        _mem = _mem_bridge().read_recent(max_entries=8, max_chars=1800)
        if _mem:
            fresh_payload["_self_memory"] = _mem
            log.info("self_memory_attached", entries=len(_mem))
    except Exception as e:
        log.debug("self_memory_read_failed", error=str(e))

    # Signal-feed inbox — recent deterministic pattern alerts the brain may
    # promote to the curated channel via `promoted_signals` in its decision
    # JSON. Cheap on-disk read; budgeted to last 20 events. See agent/signal_feed.py.
    try:
        from agent.signal_feed import read_recent as _sig_recent
        _sigs = _sig_recent(n=20)
        if _sigs:
            # Trim verbose detail dicts to keep token cost in check.
            slim = []
            for s in _sigs:
                slim.append({
                    "symbol": s.get("symbol"),
                    "pattern": s.get("pattern"),
                    "direction": s.get("direction"),
                    "price": s.get("price"),
                    "bucket_ts": s.get("bucket_ts"),
                    "key_detail": {
                        k: v for k, v in (s.get("detail") or {}).items()
                        if k in {"support", "resistance", "distance_bps",
                                 "pct_decrease", "pct_increase", "multiple",
                                 "from", "to", "fng_score",
                                 "premium_bps", "discount_bps", "body_pct"}
                    },
                })
            fresh_payload["_signal_inbox"] = slim
            log.info("signal_inbox_attached", entries=len(slim))
    except Exception as e:
        log.debug("signal_inbox_read_failed", error=str(e))

    fresh = json.dumps(fresh_payload, default=str)

    # 5) Brain decision. Provider is selectable via BRAIN_PROVIDER env:
    #   - 'hermes' (default) — invoke `hermes -z` as a subprocess so the brain
    #     runs as a real Hermes agent under HERMES_PROFILE=trader with native
    #     memory tool, session_search, skill loading, and web research access.
    #   - 'sdk' — legacy raw Anthropic SDK path via OpusEngine.decide(). Kept
    #     as a rollback knob; flip via `BRAIN_PROVIDER=sdk` in .env if a Hermes
    #     regression ever blocks the cron path.
    # `decision_input` shape is identical across providers; downstream risk +
    # execution + memory machinery is unchanged.
    brain_provider = (os.environ.get("BRAIN_PROVIDER") or "hermes").strip().lower()

    if brain_provider == "hermes":
        try:
            from agent.hermes_brain import decide as _hermes_decide
            decision_input, usage = await _hermes_decide(
                slow_ctx=slow,
                medium_ctx=medium,
                fresh_ctx=fresh,
                logger=log,
            )
        except Exception as e:
            log.error("hermes_brain_call_failed", error=str(e), tb=traceback.format_exc())
            # Transient — leave the request for the next cron tick.
            return 1
    else:
        # Legacy SDK path. No tool dispatcher beyond `decide` — turns=1 so any
        # other tool_use would be wasted; we hand back an empty dispatch.
        async def _noop_tool(name: str, inp: dict) -> dict:
            return {"error": f"tools disabled in tick-mode (got {name})"}

        try:
            decision_input, usage = await opus.decide(
                slow_ctx=slow,
                medium_ctx=medium,
                fresh_ctx=fresh,
                tool_dispatch=_noop_tool,
            )
        except Exception as e:
            log.error("opus_call_failed", error=str(e), tb=traceback.format_exc())
            # Transient — leave the request in place for the next cron tick.
            return 1

    if not decision_input:
        decision_audit(log, {"action": "hold", "reason": "no_decision"}, {}, usage)
        # Persist a hold-row so reflections capture the trigger context.
        await persistence.record_decision(
            {"action": "hold", "symbol": symbols[0], "reason": f"{trigger}:no_decision"},
            json.dumps({"trigger": trigger, "magnitude": magnitude}),
            True,
            None,
        )
        # Candidate flags still notify on prescan_fresh_setup even on no_decision.
        if trigger == "prescan_fresh_setup":
            sent = False
            try:
                from agent.notifier import TraderNotifier as _TN  # local import for fallback safety
                _n = _TN(mode=mode)
                try:
                    await _n.notify_candidate(
                        symbols[0],
                        trigger,
                        0.0,
                        "long",
                        "—",
                        {},
                        trigger=trigger,
                    )
                    sent = True
                finally:
                    with contextlib.suppress(Exception):
                        await _n.aclose()
            except Exception as e:
                log.debug("notify_failed", error=str(e))
            if not sent:
                target = secrets.get("notify_target")
                if target:
                    with contextlib.suppress(Exception):
                        await hermes_notify(
                            target,
                            f"🟡 **CANDIDATE · {symbols[0]}** · trigger `{trigger}` · brain returned **no_decision**\n-# req `{req_id}`",
                            rate_key=f"cand:{symbols[0]}",
                            bypass_rate_limit=True,
                            logger=log,
                        )
        _archive(req_path)
        return 0

    # 6) Risk gate — identical call site as loop.tick().
    dec = Decision(
        action=decision_input.get("action", "hold"),
        symbol=decision_input.get("symbol", symbols[0]),
        side=decision_input.get("side"),
        size_frac=float(decision_input.get("size_frac", 0.0) or 0.0),
        order_type=decision_input.get("order_type", "limit") or "limit",
        limit_price=decision_input.get("limit_price"),
        stop_loss=decision_input.get("stop_loss"),
        take_profit=decision_input.get("take_profit"),
        time_in_force=decision_input.get("time_in_force") or "GTC",
        reason=decision_input.get("reason", ""),
    )

    sf = focused_feats.get(dec.symbol) or {}
    price = sf.get("price") or (sf.get("microstructure") or {}).get("mid")
    atr_pct = (sf.get("volatility") or {}).get("atr_pct")
    sym_cfg = symbol_cfgs.get(dec.symbol)
    sym_min = float(getattr(sym_cfg, "min_size", 0.0) or 0.0) if sym_cfg else 0.0

    # Kelly-sizing veto: if the strategy has insufficient evidence of edge,
    # cap the LLM's requested size. Never INCREASES size — only floors at
    # 5% (probe size) and ceilings at half-Kelly. Skipped for HOLD/PASS.
    if dec.action.lower() in ("buy", "open", "scale_in", "sell", "close", "scale_out"):
        try:
            from agent.risk.kelly_sizing import KellySizer
            kelly = KellySizer(
                persistence=None,
                state_path=str(REPO_ROOT / "state" / "strategy_stats.json"),
                kelly_fraction_cap=0.25,
            )
            blended = kelly.get_blended_size(
                {
                    "strategy": decision_input.get("strategy") or "unknown",
                    "regime": sf.get("regime") or "unknown",
                    "size_frac": dec.size_frac,
                    "action": dec.action,
                },
                equity_usd=equity_usd,
                max_position_notional_pct=float(getattr(config.risk, "max_position_notional_pct", 40.0)),
            )
            if blended != dec.size_frac:
                log.info(
                    "kelly_sized",
                    symbol=dec.symbol,
                    strategy=decision_input.get("strategy"),
                    regime=sf.get("regime"),
                    llm_size=dec.size_frac,
                    kelly_size=blended,
                )
                if TraderNotifier is not None:
                    try:
                        _kn = TraderNotifier(mode=mode)
                        try:
                            await _kn.notify_kelly_sized(
                                dec.symbol,
                                float(dec.size_frac or 0.0),
                                float(blended or 0.0),
                                f"strategy={decision_input.get('strategy')} regime={sf.get('regime')}",
                            )
                        finally:
                            await _kn.aclose()
                    except Exception as _ke:
                        log.debug("kelly_notify_failed", error=str(_ke))
                dec = replace(dec, size_frac=float(blended))
        except Exception as e:
            log.warning("kelly_sizing_skipped", error=str(e))

    approved, sized, deny = evaluate(
        dec,
        risk_state,
        config,
        price=price,
        atr_pct=atr_pct,
        symbol_min_size=sym_min,
    )

    await persistence.record_decision(
        decision_input,
        json.dumps({"trigger": trigger, "magnitude": magnitude, **(sf or {})}, default=str),
        approved,
        deny,
    )
    decision_audit(log, decision_input, {"regime": sf.get("regime"), "trigger": trigger}, usage)

    # 7) Execute (paper or live, decided by config). Route to spot or futures
    # based on the brain's market selection (decision_input['market']).
    exec_ok = True
    exec_err: str | None = None
    selected_market = (decision_input.get("market") or "spot").lower()
    if approved:
        pos = risk_state.positions.get(sized.symbol)
        # Pick engine
        if selected_market == "futures":
            if futures_execution is None:
                exec_ok = False
                exec_err = "futures_market_requested_but_engine_unavailable"
                log.error(
                    "execution_routing_error",
                    requested_market="futures",
                    futures_enabled=bool(futures_cfg and getattr(futures_cfg, "enabled", False)),
                )
            else:
                try:
                    # Futures engine signature mirrors spot but takes equity
                    # for adapter-level leverage cap enforcement.
                    futures_equity = float((snap.get("futures_equity_usd") or 0.0))
                    result = await futures_execution.execute(
                        sized,
                        position=pos,
                        equity_usd=futures_equity,
                    )
                    exec_ok = bool(result.ok)
                    exec_err = result.error if not result.ok else None
                    if not result.ok:
                        log.error(
                            "futures_execution_error",
                            error=result.error,
                            cl_ord_id=result.cl_ord_id,
                        )
                except Exception as e:
                    exec_ok = False
                    exec_err = str(e)
                    log.error("futures_execution_crashed", error=str(e), tb=traceback.format_exc())
        else:
            try:
                result = await execution.execute(sized, position=pos)
                exec_ok = bool(result.ok)
                exec_err = result.error if not result.ok else None
                if not result.ok:
                    log.error("execution_error", error=result.error, cl_ord_id=result.cl_ord_id)
            except Exception as e:
                exec_ok = False
                exec_err = str(e)
                log.error("execution_crashed", error=str(e), tb=traceback.format_exc())

    # 8) Persist a reflection marker (outcome=None — filled when position closes
    # via the live loop's existing close-time reflection path).
    with contextlib.suppress(Exception):
        await persistence.record_reflection(
            symbol=sized.symbol if approved else dec.symbol,
            strategy=(decision_input.get("strategy") or trigger),
            regime=sf.get("regime"),
            side=dec.side,
            entry_price=price,
            exit_price=None,
            size_base=None,
            pnl_usd=None,
            pnl_pct=None,
            hold_minutes=None,
            close_reason=None,  # not a close — this is an open/hold marker
            lesson=f"trigger={trigger} mag={magnitude} action={dec.action} approved={approved} deny={deny or '-'} reason={dec.reason[:200] if dec.reason else ''}",
        )

    # 9) Discord notify via rich TraderNotifier (falls back to legacy hermes_notify).
    target = secrets.get("notify_target")
    action_lc = (dec.action or "hold").lower()
    is_open = action_lc in ("buy", "sell", "scale_in")
    is_close = action_lc in ("close", "flatten")
    notifier = None
    if TraderNotifier is not None:
        try:
            notifier = TraderNotifier(mode=mode)
        except Exception as e:
            log.debug("notifier_construct_failed", error=str(e))
            notifier = None

    notify_sent = False
    if notifier is not None:
        try:
            if trigger == "prescan_fresh_setup" and action_lc in ("hold", "no_decision"):
                # Candidate flag — brain didn't trade but the setup is interesting.
                features_summary = {
                    k: v for k, v in (sf or {}).items()
                    if k in ("rsi_14", "macd_hist", "adx", "atr_pct", "bb_width", "book_imbalance", "spread_bps")
                }
                await notifier.notify_candidate(
                    dec.symbol,
                    decision_input.get("strategy") or trigger,
                    float(decision_input.get("conviction") or 0.0),
                    dec.side or "long",
                    sf.get("regime") or "—",
                    features_summary,
                    trigger=trigger,
                )
                notify_sent = True
            elif is_open or is_close or action_lc != "hold":
                # Tag risk-denied / exec-failed before sending.
                deco = dict(decision_input)
                if not approved and action_lc != "hold":
                    deco["reason"] = f"RISK-BLOCKED {deny} :: " + (deco.get("reason") or "")
                if not exec_ok:
                    deco["reason"] = f"EXEC-FAILED {exec_err} :: " + (deco.get("reason") or "")
                await notifier.notify_decision(
                    deco,
                    {"regime": sf.get("regime"), "trigger": trigger, **{
                        k: v for k, v in (sf or {}).items()
                        if k in ("rsi_14", "macd_hist", "adx", "atr_pct_z", "bb_width", "book_imbalance", "spread_bps")
                    }},
                    usage,
                    mode=mode,
                    tick_n=None,
                )
                notify_sent = True
            elif action_lc == "hold":
                # Brain woke + considered + decided to hold. Send full stream
                # (operator wants tradurai-style decision firehose to DM).
                deco = dict(decision_input)
                await notifier.notify_decision(
                    deco,
                    {"regime": sf.get("regime"), "trigger": trigger, **{
                        k: v for k, v in (sf or {}).items()
                        if k in ("rsi_14", "macd_hist", "adx", "atr_pct_z",
                                 "bb_width", "book_imbalance", "spread_bps")
                    }},
                    usage,
                    mode=mode,
                    tick_n=None,
                )
                notify_sent = True
        except Exception as e:
            log.debug("notify_failed", error=str(e))

        # Brain curation: render `promoted_signals` from decision JSON to the
        # curated signal channel. Brain picks 0-2 highest-conviction signals
        # from `_signal_inbox` and re-broadcasts them with its take. The raw
        # firehose still streams to DM via signal_feed.SignalFeedScanner.
        try:
            promoted = decision_input.get("promoted_signals") or []
            if isinstance(promoted, list) and promoted:
                from agent.signal_feed import read_recent as _sig_recent_curated
                _inbox = {f"{e.get('symbol')}:{e.get('pattern')}:{e.get('bucket_ts')}": e
                          for e in _sig_recent_curated(n=50)}
                for ps in promoted[:2]:  # cap at 2 promotions per tick
                    if not isinstance(ps, dict):
                        continue
                    key = f"{ps.get('symbol')}:{ps.get('pattern')}:{ps.get('bucket_ts')}"
                    base = _inbox.get(key)
                    if not base:
                        continue
                    enriched = dict(base)
                    take = (ps.get("take") or "").strip()
                    if take:
                        d = dict(enriched.get("detail") or {})
                        d["brain_take"] = take[:300]
                        enriched["detail"] = d
                    try:
                        await notifier.notify_signal_alert(enriched)
                        log.info("signal_promoted", key=key,
                                 take_chars=len(take))
                    except Exception as _e:
                        log.debug("signal_promote_failed", error=str(_e))
        except Exception as e:
            log.debug("promoted_signals_path_failed", error=str(e))
        finally:
            try:
                await notifier.aclose()
            except Exception:
                pass

    # Legacy hermes_notify fallback — only used if rich notifier was unavailable or
    # didn't send (preserves backwards-compat with the deprecated path).
    if not notify_sent and target and ((action_lc != "hold") or (trigger == "prescan_fresh_setup")):
        try:
            body = format_decision_message(
                decision_input,
                {"regime": sf.get("regime"), "trigger": trigger, **{
                    k: v for k, v in (sf or {}).items()
                    if k in ("rsi", "macd_hist", "adx", "atr_pct_z", "bb_width", "book_imbalance", "spread_bps")
                }},
                usage,
                mode=mode,
                tick_n=None,
            )
            if not approved and action_lc != "hold":
                body = f"⛔ **RISK-BLOCKED** `{deny}`\n\n" + body
            if not exec_ok:
                body = f"⚠️ **EXEC-FAILED** `{exec_err}`\n\n" + body
            await hermes_notify(
                target,
                body,
                rate_key=f"{action_lc}:{dec.symbol}",
                bypass_rate_limit=True,
                logger=log,
            )
        except Exception as e:
            log.debug("notify_failed", error=str(e))

    # 9b) Persist / archive the position state file used by the watcher's
    # deterministic exit manager.
    if approved and exec_ok and is_open:
        try:
            from scripts import position_open as _po  # type: ignore
            atr_pct_val = (sf.get("volatility") or {}).get("atr_pct")
            entry_px = sized.limit_price or price
            size_base = float(getattr(sized, "size_base", 0.0) or 0.0) or float(sized.size_frac or 0.0)
            if atr_pct_val and entry_px and size_base > 0:
                side_str = "long" if (sized.side or dec.side or "long").lower() in ("long", "buy") else "short"
                argv = [
                    "--symbol", sized.symbol,
                    "--side", side_str,
                    "--entry", str(float(entry_px)),
                    "--size", str(float(size_base)),
                    "--atr-pct", str(float(atr_pct_val)),
                    "--mode", mode,
                    "--force",
                ]
                rc = _po.main(argv)
                log.info("position_file_written", rc=rc, symbol=sized.symbol)
        except Exception as e:
            log.warning("position_open_failed", error=str(e))
    elif approved and exec_ok and is_close:
        try:
            pos_dir = REPO_ROOT / "state" / "positions"
            fname = (sized.symbol or dec.symbol).replace("/", "_").upper() + ".json"
            p = pos_dir / fname
            if p.exists():
                closed = pos_dir / "closed"
                closed.mkdir(exist_ok=True)
                p.rename(closed / f"{p.stem}-{int(time.time())}.json")
                log.info("position_file_archived", path=str(p))
        except Exception as e:
            log.warning("position_archive_failed", error=str(e))

    # 10) Archive the request.
    _archive(req_path)

    # 11) Hermes-powered self-memory write: record interesting decisions back
    # into the brain's MEMORY.md so future ticks (and the operator's main
    # Hermes chat via session_search) see them. The bridge's own gate keeps
    # plain holds out — only trades, risk-blocks, and exec-failures are
    # recorded. Best-effort: never let memory bookkeeping fail a tick.
    try:
        from agent.hermes_memory import default_bridge as _mem_bridge
        _wrote = _mem_bridge().write_decision(
            trigger=trigger,
            symbol=dec.symbol,
            action=dec.action,
            side=dec.side,
            size_frac=float(dec.size_frac or 0.0),
            reason=dec.reason,
            approved=approved,
            deny=deny,
            exec_ok=exec_ok,
            regime=sf.get("regime"),
        )
        if _wrote:
            log.info("self_memory_written", symbol=dec.symbol, action=action_lc)
    except Exception as e:
        log.debug("self_memory_write_failed", error=str(e))

    # 12) Brain self-reschedule + post the "next wake" footer to the Discord
    # stream. The footer makes the stream's lifecycle obvious:
    #   - cron's existing interval (brain held without rescheduling), OR
    #   - in **47m** at 07:30 UTC, OR
    #   - in **240m** (brain asked 999m, clamped) at 11:13 UTC, OR
    #   - reschedule failed (rc=1...) · cron interval unchanged
    # We only post the footer when the trader-stream transport is configured
    # (env detection lives in agent/discord_stream.py); otherwise it's a no-op.
    nwm = (decision_input or {}).get("next_wake_minutes")
    _resched_ok = False
    _resched_msg: str | None = None
    _resched_info: dict = {}
    if nwm is not None:
        try:
            from agent.self_scheduler import reschedule as _reschedule
            _resched_ok, _resched_msg, _resched_info = await _reschedule(int(nwm), logger=log)
            if _resched_ok:
                log.info("self_reschedule_applied",
                         requested_minutes=nwm,
                         applied_minutes=_resched_info.get("applied_minutes"),
                         next_run_at=_resched_info.get("next_run_at"))
            else:
                log.warning("self_reschedule_failed", requested_minutes=nwm, error=_resched_msg)
        except Exception as e:
            log.debug("self_reschedule_call_crashed", error=str(e))

    # Footer is best-effort: same failure-open contract as the plugin.
    try:
        from agent.discord_stream import have_transport as _stream_have, \
            post as _stream_post, fmt_next_wake_line as _stream_fmt
        if _stream_have():
            line = _stream_fmt(
                requested_minutes=nwm,
                applied_minutes=_resched_info.get("applied_minutes"),
                next_run_at_iso=_resched_info.get("next_run_at"),
                reschedule_ok=bool(_resched_ok),
                reschedule_msg=_resched_msg,
            )
            _stream_post(line)
    except Exception as e:
        log.debug("next_wake_footer_failed", error=str(e))

    log.info(
        "tick_handled",
        id=req_id,
        trigger=trigger,
        action=action_lc,
        symbol=dec.symbol,
        approved=approved,
        deny=deny,
        exec_ok=exec_ok,
        usage=usage,
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--research-file",
        type=str,
        default=None,
        help="Optional JSON file with research findings to inline into the prompt.",
    )
    args = ap.parse_args()
    try:
        return asyncio.run(_amain(args))
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        print(f"handle_tick fatal: {e}", file=sys.stderr)
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

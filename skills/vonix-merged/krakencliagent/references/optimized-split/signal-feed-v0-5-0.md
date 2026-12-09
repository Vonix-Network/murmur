# Signal feed (v0.5.0+)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

Phone-app-style deterministic pattern alerts. `agent/signal_feed.py` runs as a watcher background loop (`_signal_feed_loop`), scans `_wcfg.hot_symbols` every 60s, fires on closed 1h candles via:

| Pattern | Direction | Source |
|---|---|---|
| `support_break` / `resistance_break` | bear/bull | Donchian-20 cross (prior bars only) |
| `bullish_engulfing` / `bearish_engulfing` | bull/bear | classical engulfing w/ min-body 0.1% guard |
| `pct_decrease_24h` / `pct_increase_24h` | bear/bull | current vs 24h hi/lo, threshold 5% default |
| `vwap_reclaim` / `vwap_lose` | bull/bear | close vs vwap of same bar |
| `volume_spike` | bull/bear by bar color | ≥3× median of last 24 bars |
| `fng_regime_shift` | bull/bear by bucket index | F&G 5-bucket transition off `state/last_macro_envelope.json` |

Dedupe key: `{symbol}:{pattern}:{bucket_ts}` (`bucket_ts` = closed candle epoch; for fng, UTC midnight + from>to). State at `state/signal_feed/seen.json` + `recent.jsonl` (size-rotated 2MB).

**Brain curation:** `handle_tick.py` injects last 20 inbox entries (slim form) as `fresh_payload._signal_inbox`. Brain returns `promoted_signals: [{symbol, pattern, bucket_ts, take}]` (≤2). Downstream loops `notifier.notify_signal_alert(enriched)` with brain's `take` appended to detail. Non-matching keys silently dropped.

**Routing:** `DISCORD_SIGNAL_CHANNEL_ID` env → dedicated channel for these embeds; else falls through to DM (when `DISCORD_DM_USER_ID` set) or `DISCORD_CHANNEL_ID`. Operator preference: keep raw firehose on DM, set `DISCORD_SIGNAL_CHANNEL_ID` for curated promotions only.

**Knobs (env):** `SIGNAL_FEED_DISABLED=1` kill switch, `SIGNAL_FEED_INTERVAL_S=60`, `SIGNAL_FEED_PCT_THRESHOLD=5.0`, `SIGNAL_FEED_VOLUME_MULT=3.0`.

**Verified live 2026-06-25:** first tick fired `ETH/USD pct_decrease_24h -5.74%` matching operator's third-party phone app to the dollar (1561.97 vs 1561.91 there).

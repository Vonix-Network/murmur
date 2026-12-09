# Verifying exchange fees (MANDATORY before encoding fee defaults)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

Never guess. Kraken Pro Spot tier-0 = 80 bps taker / 40 bps maker per leg → round-trip 164 bps taker / 84 bps maker. The first cut shipped with Binance-ish 25/10 and silently invalidated the strategy book.

Verification (Wayback bypasses Kraken's JS-rendered fee page):
```bash
curl -sL -A "Mozilla/5.0" "https://web.archive.org/web/2026/https://www.kraken.com/features/fee-schedule" \
  | python3 -c "import sys,re; t=sys.stdin.read(); t=re.sub(r'<script[\s\S]*?</script>',' ',t); t=re.sub(r'<style[\s\S]*?</style>',' ',t); t=re.sub(r'<[^>]+>',' ',t); t=re.sub(r'\s+',' ',t); m=re.search(r'Spot Crypto[\s\S]{0,5000}',t); print(m.group(0) if m else t[:2000])"
```

### Verifying CURRENT tier on this account (preferred — Wayback is the table, not your tier)

The Wayback table tells you *what the ladder is*. To know *which rung you sit on*, query the account directly:

```bash
kraken volume 2>&1 | head -10
```

Returns 30d spot volume in USD. Cross-reference against the ladder above to pick the right `taker_bps`/`maker_bps`. Verified 2026-06-25 on this account: `volume=$4,301.16 → tier $2,500+ (0.30 maker / 0.60 taker per leg, 60bps roundtrip maker-maker)`. Stale config silently inflates breakeven, brain-rejects marginal-but-real setups, and the operator sees 100% hold rate. **Re-run `kraken volume` and reconcile `config.yaml fees:` whenever the operator says "fees look wrong" or after any month-end.**

### Verified ladder (snapshot 2026-06-21):

| 30-Day Vol | Maker | Taker |
|---|---|---|
| $0+ | 0.40% | 0.80% |
| $2,500+ | 0.30% | 0.60% |
| $10,000+ | 0.22% | 0.38% |
| $25,000+ | 0.20% | 0.35% |
| $50,000+ | 0.14% | 0.24% |
| $100,000+ | 0.12% | 0.22% |
| $250,000+ | 0.10% | 0.20% |
| $10M+ | 0.00% | 0.10% |

When 30d volume crosses a tier, edit `config.yaml` `fees:` and `systemctl restart kraken-watcher`. Stablecoin/FX pairs use a flat 0.20%/0.20% — universe scanner filters those out.

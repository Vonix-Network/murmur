# Brain runs as Hermes itself (v0.2.0+)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

The per-tick brain is a `hermes -z` subprocess under `HERMES_PROFILE=trader`, NOT a raw Anthropic SDK call. This gives the brain native access to the `memory` tool, `session_search`, skill loading, `web_search`, and `file` at decision time.

```
handle_tick.py
  └── BRAIN_PROVIDER env switch (default 'hermes', fallback 'sdk')
       └── agent.hermes_brain.decide(slow, medium, fresh)
            └── subprocess: hermes -z <strict-JSON prompt>
                            -t memory,session_search,file,skills,web
                            --skills kraken-trader-persona,kraken-trading-strategies
                            --yolo --ignore-rules
                            env: HERMES_PROFILE=trader
            └── parse: fenced ```json``` → balanced-brace scan → raw json.loads
            └── return (decision_input, usage) — same shape as OpusEngine.decide()
```

Knobs (all env):
- `BRAIN_PROVIDER=hermes|sdk` — hot-swap; `sdk` falls back to legacy `OpusEngine.decide()` raw SDK path. **This is the panic button** — flip it in `.env`, next cron tick reverts. No restart.
- `HERMES_BRAIN_TIMEOUT=240` — subprocess kill timeout in seconds (default 240; cron tick budget is 60s but Hermes startup + skill load + decide takes ~30-40s warm).
- `HERMES_BRAIN_TOOLSETS=memory,session_search,file,skills,web` — comma-separated.
- `HERMES_BRAIN_SKILLS=kraken-trader-persona,kraken-trading-strategies` — comma-separated.
- `HERMES_BIN=hermes` — path override for non-PATH installs.

The brain's `decision_input` shape is unchanged across providers — downstream risk + execution + memory machinery is provider-blind. Two memory channels by design: brain's native `memory` tool writes are PRIMARY (free-form lessons), `agent/hermes_memory.py` bridge writes are STRUCTURED BACKSTOP (`[trader/decision.trade]`, `[trader/decision.blocked]`, `[trader/decision.exec_failed]` — greppable for forensics).

**Verified per-tick latency:** ~37s warm round-trip (paper, synthetic BTC/USD vol_surge). Hermes startup + skill load + Opus call + JSON parse. Fits inside the 60s cron tick window.

The legacy `agent/loop.py` daemon path (old `krakenagent.service` — now `not-found`) had two `default_bridge()` callsites. That service is gone; the cron path is the live one. Don't reintroduce the daemon — the cron-tick architecture is the chosen shape.

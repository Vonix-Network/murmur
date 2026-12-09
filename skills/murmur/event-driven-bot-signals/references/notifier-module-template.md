# Notifier Module Template

A working shape for a Discord embed notifier following all the rules in the parent SKILL.md. Lift, adapt, ship.

## Module structure

```
agent/notifier.py
├── _fmt_int / _fmt_usd / _fmt_pct / _fmt_score          # type-specific formatters
├── _field(name, value, inline=True)                      # auto-renders dict/list nicely
├── _pretty_key(snake_case) -> "Title Case"               # field name humanizer
├── _embed_to_markdown(embed)                             # fallback for hermes send CLI
├── COLOR_* constants                                     # semantic palette
└── class TraderNotifier:
        def __init__(self, mode="PAPER")
        async def notify_decision(...)                    # one method per event class
        async def notify_candidate(...)
        async def notify_position_exit(...)
        async def notify_universe_entrant(...)
        async def notify_macro_anomaly(...)
        async def notify_onchain_alert(...)
        async def notify_position_update(...)
        async def notify_daily_summary(...)
        async def notify_watcher_status(...)
        async def _send(embed, rate_key)                  # transport + rate limit
        def _build_embed(title, color, fields, ...)       # common embed wrapper
        async def aclose()
```

## Key design moves

### Per-method description prose

Every `notify_*` method composes its own description string. This is the prose that tells the user WHAT happened and WHY. Example shape:

```python
async def notify_universe_entrant(self, symbol, score, regime, sub_scores):
    # Top drivers by sub-score
    sorted_subs = sorted(sub_scores.items(), key=lambda x: -float(x[1] or 0))[:4]
    drivers_dense = " · ".join(
        f"**{_pretty_key(k)}** `{_fmt_score(v)}`" for k, v in sorted_subs
    )
    description = (
        f"**{symbol}** joined the watchlist with a strong **{regime}** signal.\n"
        f"Top drivers: {drivers_dense}"
    )
    fields = [
        _field("Symbol", symbol),
        _field("Score", _fmt_score(score)),
        _field("Regime", regime),
    ]
    embed = self._build_embed(
        title=f"⭐ Top-5 Entrant · {symbol}",
        color=COLOR_BLUE,
        description=description,
        fields=fields,
    )
    return await self._send(embed, rate_key=f"entrant:{symbol}")
```

### Auto-detect JSON-strings inside `_field`

When a watcher passes `detail=json.dumps(d)` (because the notifier signature was `detail: str`), `_field` should auto-parse the string back into a dict and render properly:

```python
def _field(name, value, inline=True):
    # Coerce JSON strings to dicts
    if isinstance(value, str) and value.strip().startswith("{") and value.strip().endswith("}"):
        try: value = json.loads(value)
        except: pass
    # Render by type
    if isinstance(value, (dict, list)):
        s = f"```json\n{json.dumps(value, indent=2)[:1018]}\n```"
    elif isinstance(value, bool):
        s = "✅" if value else "❌"
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        s = _fmt(value)
    else:
        s = str(value) if value is not None else "—"
    return {"name": str(name)[:256], "value": s[:1024] or "—", "inline": bool(inline)}
```

This + the dict-or-string signature on `notify_watcher_status(status, detail: Any)` means the same method handles both `detail="starting up"` (string) and `detail={"symbols": [...], "pid": 1234}` (dict) without callers having to know which is expected.

### Semantic color map

```python
COLOR_GREEN  = 0x2ECC71   # boot, buy, win, take_profit
COLOR_RED    = 0xE74C3C   # shutdown, sell-close, loss, stop_loss
COLOR_BLUE   = 0x3498DB   # candidate, universe_entrant, position_update
COLOR_GOLD   = 0xF1C40F   # macro_anomaly, onchain_alert, daily_highlight
COLOR_PURPLE = 0x9B59B6   # daily_summary
COLOR_GRAY   = 0x95A5A6   # skipped, no-op states
```

Pick the color by event semantic, not by event source. A "watcher boot" is green not gray — booting is success.

### Three-way transport

```python
async def _send(self, embed, rate_key):
    # 1. Rate-limit per key (2s default)
    if not self._can_send(rate_key): return False

    # 2. Try Discord bot REST API (richest)
    if self.bot_token and self.channel_id:
        return await self._send_via_bot_api(embed)

    # 3. Try Discord webhook URL (no bot token needed)
    if self.webhook_url:
        return await self._send_via_webhook(embed)

    # 4. Fall back to `hermes send` CLI with markdown rendering
    return await self._send_via_hermes_cli(_embed_to_markdown(embed))
```

Each fallback layer gracefully degrades. All errors are caught + logged via structlog, NEVER raise — a notifier failure must NEVER crash the bot.

## Tests every notifier needs

```python
# Embed shape per method
def test_notify_X_has_required_fields(monkeypatch):
    n, captured = _make_notifier(monkeypatch)
    asyncio.run(n.notify_X(...))
    fields = captured[0]["fields"]
    names = {f["name"] for f in fields}
    assert {"Expected", "Field", "Names"} <= names

# Color by semantic
def test_notify_boot_is_green(monkeypatch):
    ...
    assert captured[0]["color"] == COLOR_GREEN

# Dict detail renders as multiple fields, not one JSON blob
def test_dict_detail_unpacked(monkeypatch):
    n, _ = _make_notifier(monkeypatch)
    asyncio.run(n.notify_watcher_status("boot", {"symbols": [...], "pid": 1234}))
    names = {f["name"] for f in captured[0]["fields"]}
    assert "Symbols" in names and "Pid" in names
    assert "Detail" not in names

# Fallback to hermes send when no token
def test_fallback_to_cli(monkeypatch):
    monkeypatch.delenv("DISCORD_BOT_TOKEN", raising=False)
    ...
    assert subprocess_was_called

# Rate limit throttles same key
def test_rate_limit_same_key(monkeypatch):
    ...
    # First send returns True, second within 2s returns False

# Failed POST is swallowed
def test_http_error_swallowed(monkeypatch):
    # patch aiohttp to raise — assert no exception propagates
```

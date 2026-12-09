# Discord embed style for KrakenCLIAgent (Vonix server-card aesthetic)

Operator's preferred Discord embed style. Strongly opinionated — getting this wrong looks like spam, gets corrected on every iteration.

## The aesthetic (what to copy)

Vonix server cards in `#minecraft-servers`:
- Vertical-stacked fields, each on its own row
- Emoji prefix on every label (`📊 Watching`, `🎯 Hot Symbols`, `💰 Magnitude`)
- Values in inline code blocks
- No description prose between the title and the fields
- Color-coded vertical accent bar on the left (Discord renders the embed `color` as this)

```
🟢 Watcher · Boot
   📊 Watching   `BTC, ETH, SOL`
   🔧 PID        `12,345`
   ⏱️ Mode       `PAPER`
```

## The anti-pattern (what gets corrected)

Don't do horizontal middle-dot prose runs:

```
❌ 🟢 Watcher · Boot
   📊 Watching · BTC, ETH, SOL · 🔧 PID · 12,345
```

This is what `_embed_to_markdown` (the fallback path in TraderNotifier) emits when there's no `DISCORD_BOT_TOKEN` and the bot falls back to `hermes send`. Symptom: middle-dots instead of stacked rows.

Don't do description prose:

```
❌ 🟢 Watcher · Boot
   Watcher started on host servercheap monitoring 3 symbols.
   📊 Watching   `BTC, ETH, SOL`
   ...
```

The description block is noise. Operator wants pure structured fields.

## The contract per method

All `notify_*` methods in `agent/notifier.py` must:

1. Pass `description=None` to `_build_embed`. Pure field cards only.
2. Use `inline=False` on every field — forces vertical stacking.
3. Emoji-prefix the field name (`📊 Watching`, not `Watching`).
4. Wrap the value in inline backticks for monospace rendering (`f"`{value}`"`).
5. Pick a color from the palette (don't invent new ones):
   - `COLOR_GREEN` (0x2ECC71) — opens / wins / boot
   - `COLOR_RED` (0xE74C3C) — closes / losses / shutdown
   - `COLOR_BLUE` (0x3498DB) — candidates / brain plan / normal triggers
   - `COLOR_GOLD` (0xF1C40F) — macro / onchain alerts / urgent triggers
   - `COLOR_PURPLE` (0x9B59B6) — daily summary / scheduled check-in
   - `COLOR_GRAY` (0x95A5A6) — watcher status fallback
   - `COLOR_ORANGE` (0xE67E22) — position updates

## Emoji palette (the working set)

| Concept | Emoji |
|---|---|
| Reason / type / category | 📡 |
| Magnitude / score / size | 📊 |
| Threshold / target | 🎯 |
| Hot symbols / focus | 🎯 (yes, same emoji — both are "what we're watching") |
| Money / value | 💰 |
| PID / config / settings | 🔧 |
| Mode / toggles | 🎛️ |
| Time / since / next | 🕐 / 🕘 / ⏭️ / ⏰ |
| Priority | ⏱️ |
| Notes / rationale | 📝 |
| Sensitivity / dial | 🎚️ |
| Boot / alive | 🟢 |
| Shutdown / killed | 🔴 |
| Crash | 💥 |
| Restart | 🔄 |
| Trigger urgent | 🚨 |
| Trigger normal | ⚡ |
| Trigger review (low-pri) | 🔎 |
| Scheduled wake | ⏰ |
| Brain plan | 🧠 |
| Symbol / asset | 💎 |
| Regime | 🌊 |
| Overflow indicator | ➕ |

## Single agent-triggered embed (collapse rule)

Old code emitted a SEPARATE embed per trigger hit on each watcher iteration:
- `notify_universe_entrant` for each entrant
- `notify_macro_anomaly` for each stablecoin/funding/onchain reason
- `notify_onchain_alert` for each TVL alert

This produced 4–10 embeds per iteration when conditions were active. Spammed the channel. Brain wakes at most ONCE per iteration regardless (handle_tick processes one tick-request at a time).

**New rule: one `notify_agent_triggered` per tick-request write.** All the per-event embeds are gutted. The single embed carries:
- Title: `🚨 Agent Triggered` (urgent) / `⚡ Agent Triggered` (normal) / `🔎 Agent Triggered` (review)
- `📡 Reason` — the head trigger name in pretty-case
- `🎯 Focus` — up to 6 short symbols + overflow indicator
- `📊 Magnitude` (or `📊 Score`, `📊 Z`, `📊 Delta Usd`) — first informative scalar in detail dict
- `➕ Also` — count of additional triggers bundled in this tick-request
- `⏱️ Priority` — `urgent` / `normal` / `review`

Brain follows up with `notify_decision` once it wakes — that's the "what the bot decided" embed.

## Scheduled vs triggered wake (separate embeds)

The watcher path = `🚨/⚡/🔎 Agent Triggered` — there's a real signal.

The scheduled path (brain's self-timer fires) = `⏰ Scheduled Check-in` — no signal, just brain doing a routine survey. Fields: 📡 Reason, 🕐 Since Last, 🎛️ Mode, 🎯 Hot.

This distinction matters: a chat full of `🚨 Agent Triggered` when there's no actual signal looks broken. Separating the two visually keeps the urgent-tag credible.

## `notify_brain_plan` shape

When brain writes a new watcher_config:

```
🧠 Brain Plan
   🎛️ Mode             `scanning`
   🎯 Hot Symbols      `BTC, ETH, SOL`
   ⏭️ Next Wake        `30m`
   🎚️ Sensitivity     `macro_anomaly: 1.2×`
                       `vol_regime_change: 1.1×`
   📝 Notes            Boot scan on majors; broad triggers live...
```

Only show non-1.0 sensitivity multipliers. Max 4. Truncate notes at 200 chars.

## Bot-token gotcha (markdown fallback)

`TraderNotifier` chooses transport at init based on env:
- `DISCORD_BOT_TOKEN` present → native HTTP embed POST → vertical stacked fields ✅
- only `DISCORD_WEBHOOK_URL` present → webhook embed POST → vertical stacked fields ✅
- neither → fallback to `hermes send` CLI → markdown flattening ❌

Symptom: embeds look fine in local smoke tests (which load `.env` from the project) but ugly in production watcher (which runs under systemd with a narrower env).

Fix: ensure the systemd unit declares BOTH env files:
```ini
EnvironmentFile=-/root/DEV/KrakenCLIAgent/.env
EnvironmentFile=-/root/.hermes/.env
```

Verify the running process has the token:
```bash
pid=$(systemctl show kraken-watcher --property=MainPID --value)
sudo tr '\0' '\n' < /proc/$pid/environ | grep -lE '^DISCORD_BOT_TOKEN='
```

(Yes, `sudo` here is the rare legitimate use — Hermes is root but `tr` reading `/proc/<pid>/environ` of a systemd-owned process needs root regardless.)

## Test pattern

Notifier tests in `tests/test_notifier.py` use a fake transport and assert on field names:

```python
names = {f["name"] for f in e["fields"]}
assert {"📡 Type", "💰 Magnitude", "🎯 Threshold"} <= names
mag_field = next(f for f in e["fields"] if f["name"] == "💰 Magnitude")
assert "M" in mag_field["value"] and "$" in mag_field["value"]
```

Note: tests assert on the EMOJI-PREFIXED name. If you rename `Magnitude` → `💰 Magnitude` in the notifier method, update the test. Pre-existing failures from this rename are the most common drift signal.

## Negative claims to avoid

- Don't say "Discord embeds don't support X" — Discord embeds support a lot more than the bot ever uses (videos, thumbnails, author blocks). Stick with the field card pattern because it's what the operator likes, not because anything's broken.
- Don't say "the markdown fallback is broken" — it's the intended fallback for when the bot isn't configured. Fix the env, don't patch the fallback.

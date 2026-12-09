# Profile distribution + brain self-scheduling + watcher pre-empt

Captures three intertwined patterns landed in trader v0.3.0 (2026-06-25).
Generalizes to any Hermes-powered autonomous agent on this stack — not
KrakenCLIAgent-specific in shape, only in nouns.

## 1. Trader as a versioned Hermes profile distribution

The trader Hermes profile (`~/.hermes/profiles/trader/`) is now a packaged,
versioned, installable distribution. Operator on a fresh box runs:

```bash
git clone <KrakenCLIAgent-repo> /root/DEV/KrakenCLIAgent
hermes profile install <distribution-source> -y
# fills .env from .env.EXAMPLE, then:
hermes -p trader gateway install   # only when ready to flip live
```

### `distribution.yaml` schema (real, working example)

Lives at the profile root: `~/.hermes/profiles/trader/distribution.yaml`.

```yaml
name: trader
version: 0.3.0
description: KrakenCLIAgent Hermes brain profile
author: WeedMeister
license: Proprietary

# .env.EXAMPLE is auto-generated from this block on install.
env_requires:
  - name: ANTHROPIC_API_KEY
    description: "Anthropic-compatible API key (real Anthropic or g0i.ai proxy)"
    required: true
  - name: ANTHROPIC_BASE_URL
    description: "Override base URL when using a proxy like g0i.ai (NO /v1 suffix — SDK appends)"
    required: false
    default: ""
  - name: KRAKEN_LIVE
    description: "Set to 1 to allow real orders. Triple-gate: this AND --live AND config.mode=live."
    required: false
    default: "0"
  - name: HERMES_PROFILE
    description: "Always 'trader' — handle_tick.py and the memory bridge resolve the profile path off this."
    required: true
    default: "trader"
  - name: BRAIN_PROVIDER
    description: "Decision provider: 'hermes' (default — runs as Hermes subprocess) or 'sdk' (legacy rollback)."
    required: false
    default: "hermes"
  # ... etc

# Files the installer replaces wholesale on update.
# Everything else is user-owned and preserved across updates.
distribution_owned:
  - SOUL.md
  - cron/jobs.json
  - distribution.yaml
  - skills/kraken-trader-persona/SKILL.md
  - skills/kraken-trader-tick/SKILL.md
  - skills/kraken-trader-tick/scripts/handle_tick.py
  - skills/kraken-trading-strategies/SKILL.md
```

### What ships vs what doesn't

The distribution is the **Hermes interface layer**, not the engine:

- ✅ SHIPS: `SOUL.md`, skills, cron job declarations, distribution manifest
- ❌ NOT IN DISTRIBUTION: `/root/DEV/KrakenCLIAgent/agent/*`, `watcher/*`,
  `tests/*`, `config.yaml`, `.env`

This is intentional. The engine has its own git repo + venv + secrets +
runtime state. The two artifacts are decoupled on purpose:
- distribution is small, version-bumpable, and can be re-installed cleanly
- engine is heavy, has its own SemVer + CHANGELOG + tests

A user on a fresh box clones BOTH, then `hermes profile install` for the
interface and `pip install -e .` (or equivalent) for the engine.

### Install + E2E verification recipe

```bash
# Dry-run install into a throwaway name first
hermes profile install /root/.hermes/profiles/trader --name trader-test -y

# Verify: .env.EXAMPLE generated, distribution metadata present
ls /root/.hermes/profiles/trader-test/
cat /root/.hermes/profiles/trader-test/.env.EXAMPLE
hermes profile info trader-test            # shows trader@<version>
hermes -p trader-test cron list            # both jobs declared, status [active]

# Cleanup
hermes profile delete trader-test -y
```

`hermes profile list` shows `Distribution: <name>@<version>` once a profile
is installed from a distribution.

### Cron-job declarative-vs-runtime split

`cron/jobs.json` ships **declaratively** in the distribution. On install, the
jobs appear in `hermes -p <profile> cron list` as `[active]` but they do
NOT auto-schedule until the operator runs `hermes -p <profile> gateway
install`. This is the Hermes profile-distribution contract — gateway must
be explicitly started per profile.

Practical consequence for trader:
- `default` profile's gateway is what runs today (live runtime)
- `trader` profile's gateway is `stopped` — its cron jobs are declarative
  source-of-truth for the eventual flip
- Self-rescheduling (`hermes cron edit`) writes to whichever profile's job
  ID matches. As long as `default` is the live one, schedule edits hit
  `default`'s cron.json. Once trader's gateway flips on, schedule edits
  target trader's cron.json.

## 2. Brain-driven self-scheduling

The brain emits `next_wake_minutes` in its decision JSON. After the tick is
archived, `agent/self_scheduler.py` calls:

```bash
hermes cron edit <job_id> --schedule '<N>m'
```

### Why this works (verified internal mechanics)

`/usr/local/lib/hermes-agent/cron/jobs.py::update_job()` (line ~872)
recomputes `next_run_at` IMMEDIATELY when the schedule changes. So a brain
self-reschedule takes effect on the **next scheduler tick** — not the one
after.

This contradicts the older pitfall about cron prompt-snapshot caching. The
distinction:
- **Prompt body changes** (editing `prompt:` field) — snapshot caches for
  one tick, so the next tick uses the OLD prompt and the one after uses the
  new one
- **Schedule changes** (editing `schedule:` field) — `next_run_at` is
  recomputed in `update_job()` synchronously and the scheduler picks it up
  on the very next poll iteration

If the operator confuses these, point them at `cron/jobs.py:872`.

### Safety hardening in `self_scheduler.py`

The adapter is fire-and-forget but defensive:
- `job_id` is whitelisted (no shell metacharacters allowed) — `re.match(r'^[a-zA-Z0-9_-]+$', ...)`
- `next_wake_minutes` is clamped to `[5, 240]` (matches existing
  `save_next_wake()` floor/ceiling)
- subprocess `timeout=20s` — never blocks the tick
- any error is logged and SWALLOWED — a missed reschedule means cron
  stays at its previous interval (degraded, not broken)
- never raises into the tick path

The brain's prompt now includes a `next_wake_minutes` field in the strict-JSON
schema and a "Self-scheduling" section with cadence heuristics by position
state.

## 3. Watcher pre-empt for urgent triggers

When the watcher (no-LLM daemon) detects something urgent, it shouldn't have
to wait for the cron's polling cadence. `watcher/cron_preempt.py` does:

```bash
hermes cron run <job_id>    # fire-and-forget, immediate brain wake
```

### Pre-empt policy (`should_pre_empt`)

Fire pre-empt if ANY of:
- `priority == "urgent"` in the tick-request payload
- `trigger ∈ {macro_anomaly, vol_regime_change, news_catalyst,
  position_exit, kill_switch, boot_plan_request}`
- `kind == "plan"` (planning ticks are always urgent — they're the brain
  deciding the next watcher mode)

Routine triggers (`heartbeat`, `universe_entrant`, `vol_surge` of normal
size, etc.) do NOT pre-empt — they wait for the cron's natural cadence (or
the brain's self-scheduled wake, whichever comes first).

### Fire-and-forget shape

```python
import subprocess
subprocess.Popen(
    ["hermes", "cron", "run", job_id],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    start_new_session=True,  # decouple from watcher lifecycle
)
```

Never `subprocess.run()` — that would block the watcher loop. Watcher loop
must stay sub-100ms per iteration. Pre-empt is best-effort signaling; if it
fails, the tick-request is still on disk and the next cron tick will pick
it up.

## 4. Architectural shift made permanent

Previous model: 1-min cron polls and wakes Opus on every tick (zero-token
early-exit if no tick-request pending, but still scheduler overhead and
Hermes startup cost).

New model:
- **Cron is the floor**, not the heartbeat
- Watcher fires `hermes cron run` on urgent events → brain wakes within
  seconds
- Brain self-schedules between watcher events via `next_wake_minutes`
- 1-min cron remains as a safety net but rarely triggers a "real" wake

### Operator-visible effects

- Token cost drops significantly (brain only wakes when needed)
- Latency on urgent events drops (no waiting for next 1-min poll boundary)
- Brain owns its own cadence — can decide to wake every 5m in volatile
  regimes or every 4h when holding a relaxed position
- Pre-empt path works regardless of where the brain self-scheduled — even
  if it scheduled itself 4h out, an urgent watcher event wakes it instantly

### Rollback knobs

Three independent rollback levers, in order of escalation:

1. **Brain stops emitting `next_wake_minutes`** → cron stays at whatever
   interval it had → no code revert needed, brain just behaves as before
2. **Comment out `cron_preempt` import in `watcher/main.py`** + watcher
   restart → urgent triggers wait for the 1-min cron poll like before
3. **`git reset --hard <prior-version-sha>`** → full revert, distribution
   metadata in trader profile stays but is non-load-bearing

Most rollbacks should be (1) — it's the safest and the brain naturally
falls back to the cron's polling cadence.

## 5. Verification report shape (for the operator)

After landing this kind of architectural change, the watch-report should
hit these beats in order:

1. What changed (3-5 bullets, concrete file names and behaviors)
2. What was verified (E2E install/uninstall, full pytest count, watcher
   restart status with `is-active` + `journalctl` last lines)
3. What's still open (gateway not flipped, no `git push`, manual operator
   actions deferred)
4. Architectural shift in plain English (one paragraph max)
5. Rollback knobs explicitly

The pattern matches the operator's stated reporting preference: tight,
result-then-detail-then-stop, no filler.

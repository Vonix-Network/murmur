# Versioned profile distribution + self-scheduling brain (v0.3.0+)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

The trader profile (`~/.hermes/profiles/trader/`) is a packaged, versioned Hermes profile distribution. `hermes profile install` clones it to another box; `hermes profile update` pulls updates while preserving memories/sessions/.env. Three pieces interlock:

### 1. Profile distribution layer

- `~/.hermes/profiles/trader/distribution.yaml` — `name: trader, version: 0.3.0`, `env_requires:` block drives `.env.EXAMPLE` autogen, `distribution_owned:` list controls what gets replaced on update.
- `~/.hermes/profiles/trader/SOUL.md` — trader identity layer (distinct from `kraken-trader-persona` skill — SOUL is loaded by Hermes at every brain wake; persona is loaded as a skill for strategy-book content).
- `~/.hermes/profiles/trader/cron/jobs.json` — declarative versioned copy of `kraken-trader-tick` + `kraken-trader-daily-summary`. **Declarative-only until `hermes -p trader gateway install`** — until then, the live cron lives in the default profile. Schedule edits via `hermes cron edit` hit whichever profile's gateway is running.
- What DOESN'T ship in the distribution: `/root/DEV/KrakenCLIAgent/agent/*`, `watcher/*`, `tests/*`. Engine and Hermes-interface are decoupled artifacts on purpose. A fresh-box install = clone both repos + `hermes profile install` for the interface + `pip install -r requirements.txt` for the engine.
- E2E install recipe: see `references/profile-distribution-and-self-scheduling.md` section 1.

### 2. Brain self-scheduling

The brain emits `next_wake_minutes` (5–240 clamp) in its decision JSON. After archive, `agent/self_scheduler.py` calls `hermes cron edit <job_id> --schedule '<N>m'`. **Schedule edits take effect on the NEXT scheduler poll** (verified against `cron/jobs.py::update_job()` line ~872 — `next_run_at` is recomputed synchronously, no two-tick lag). Defensive shape: job_id whitelist (no shell metachars), clamp at adapter level, 20s subprocess timeout, never raises into the tick path.

Brain prompt now includes `next_wake_minutes` field in the strict-JSON schema with cadence heuristics by position state. See `agent/hermes_brain.py::_build_prompt()` for the canonical wording.

### 3. Watcher pre-empt

`watcher/cron_preempt.py` calls `hermes cron run <job_id>` fire-and-forget on urgent triggers, so brain wakes within seconds regardless of self-scheduled cadence. Policy (`should_pre_empt()`): `priority=urgent` OR `trigger ∈ {macro_anomaly, vol_regime_change, news_catalyst, position_exit, kill_switch, boot_plan_request}` OR `kind=plan`.

`subprocess.Popen(..., start_new_session=True, stdout=DEVNULL, stderr=DEVNULL)` — NEVER `subprocess.run()`. Watcher loop must stay sub-100ms per iteration. Pre-empt is best-effort signal; if it fails, the tick-request is on disk and the next cron poll catches it.

### Architectural shift in one sentence

The cron is now the **floor** (1-min safety net), not the heartbeat — watcher pre-empts urgent events, brain self-schedules between them, and the brain decides its own cadence.

### Rollback knobs (ordered by escalation)

1. Brain stops emitting `next_wake_minutes` → cron stays at whatever interval it has, brain behaves as before (no code revert).
2. Comment out `cron_preempt` import in `watcher/main.py` + restart → urgent triggers wait for 1-min cron poll like pre-v0.3.0.
3. `git reset --hard <prior-version-sha>` → full revert. Distribution metadata in trader profile stays but is non-load-bearing.

# Hermes-as-brain subprocess pattern

When a cron/daemon needs an LLM decision per tick and the operator wants the LLM
to BE a Hermes agent (with memory, session_search, skill loading, web_search),
the right shape is a `hermes -z` subprocess called from a thin Python adapter
that hides the boundary behind the same `(decision_input, usage)` tuple the
SDK code path used. Canonical implementation: `agent/hermes_brain.py` in
KrakenCLIAgent v0.2.0.

This file is the distilled pattern, useful when porting to other event-driven
bots / cron systems on the same host (Vonix services, KrakenCLIAgent
successors, other autonomous decision loops).

## Boundary contract

```python
async def decide(
    *,
    slow_ctx: str,    # JSON string, slow-changing context (cached)
    medium_ctx: str,  # JSON string, medium-cadence context
    fresh_ctx: str,   # JSON string, per-tick context
    toolsets: str | None = None,
    skills: str | None = None,
    timeout_sec: int | None = None,
    logger=None,
) -> tuple[dict, dict]:
    """Returns (decision_input, usage). Empty dicts on any failure."""
```

The dict shapes MUST match whatever the legacy SDK call returned so risk +
execution + persistence + notifier code paths stay provider-blind. In
KrakenCLIAgent that's `{action, symbol, side, size_frac, order_type,
limit_price, stop_loss, take_profit, time_in_force, reason, ...}` plus
optional pass-throughs (`strategy`, `conviction`, `expected_edge_bps`).

## Prompt assembly

The persona/strategies/decision-protocol live in skills loaded via `--skills`.
The per-tick prompt supplies ONLY contexts + the strict-JSON output contract:

```python
def _build_prompt(slow_ctx: str, medium_ctx: str, fresh_ctx: str) -> str:
    return (
        "You are being woken for ONE trading decision. Your persona, "
        "strategies, risk policy, and decision protocol are loaded as "
        "skills — follow them.\n\n"
        "## Slow context\n```json\n" + slow_ctx + "\n```\n\n"
        "## Medium context\n```json\n" + medium_ctx + "\n```\n\n"
        "## Fresh context\n```json\n" + fresh_ctx + "\n```\n\n"
        "## Your decision\n\n"
        "You MAY use the `memory` tool to write a durable lesson. You MAY "
        "use `session_search` to look up a past decision. You MAY use "
        "`web_search` if a macro_anomaly or news_catalyst trigger needs "
        "live context. Tool use is OPTIONAL — only call if it changes "
        "the decision.\n\n"
        "Output EXACTLY ONE JSON object as your final response with the "
        "shape: { 'action': '...', 'symbol': '...', ... }\n"
        "No prose after the JSON. Markdown fencing around it is fine."
    )
```

Key invariants:
- Persona NEVER goes in this prompt; it's a skill (cacheable, versioned, editable without code change).
- `_self_memory` (when host injects it) goes in `fresh_ctx`, not in a separate prompt section — keeps prompt structure stable.
- Output contract is ONE JSON object. Multiple JSON objects = brain reconsidering; parser takes the LAST one.

## Subprocess argv

```python
argv = [
    HERMES_BIN,           # default "hermes", env-overridable
    "-z", prompt,
    "-t", toolsets,        # "memory,session_search,file,skills,web"
    "--skills", skills,    # "kraken-trader-persona,kraken-trading-strategies"
    "--yolo",              # unattended tool use; risk gates downstream
    "--ignore-rules",      # don't load operator's per-cwd AGENTS.md
]
env = dict(os.environ)
env.setdefault("HERMES_PROFILE", "trader")  # critical — brain runs in profile X, not caller's profile
```

Safety belt rationale:
- `--yolo` is REQUIRED for unattended cron use. The real safeguards are downstream (risk gate, execution engine, triple-gate live mode, Hermes plugin trust-gate).
- `--ignore-rules` prevents the brain from inheriting per-cwd AGENTS.md/CLAUDE.md rules that were written for a different agent context.
- `HERMES_PROFILE` env propagation is non-negotiable — without it the brain runs in the calling user's profile, polluting their memory with trade decisions and missing the trader's own learning history.

## JSON-extraction parser (the load-bearing piece)

Brains output JSON in three common shapes. Parse in priority order:

```python
import re, json

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_LAST_OBJECT_RE = re.compile(r"(\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})")

def _extract_json(text: str) -> dict | None:
    if not text:
        return None
    # Strategy 1: fenced ```json ... ``` (most common with thinking models)
    for candidate in reversed(_JSON_FENCE_RE.findall(text)):
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict) and "action" in obj:
                return obj
        except Exception:
            continue
    # Strategy 2: balanced-brace scan, last-match first (prose-wrapped inline)
    for candidate in reversed(_LAST_OBJECT_RE.findall(text)):
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict) and "action" in obj:
                return obj
        except Exception:
            continue
    # Strategy 3: raw json.loads (terse brain that just dumped the object)
    try:
        obj = json.loads(text.strip())
        if isinstance(obj, dict) and "action" in obj:
            return obj
    except Exception:
        pass
    return None
```

The `"action" in obj` discriminator is what stops the parser from matching
random `{}` chunks in the brain's prose (a stray `{"oh": "wait"}` thought
won't be accepted as a decision). Adjust the discriminator key to whatever
your contract requires.

## Failure modes (return empty, never raise)

| Mode | Detection | usage shape |
|---|---|---|
| Hermes binary missing | `FileNotFoundError` from `create_subprocess_exec` | `{"error": "hermes_binary_missing"}` |
| Subprocess hung past timeout | `asyncio.TimeoutError` after `wait_for(proc.communicate(), timeout=N)` | `{"error": "timeout", "elapsed_s": N}` |
| Nonzero exit | `proc.returncode != 0` | `{"error": "nonzero_exit", "rc": N, "stderr_tail": "..."}` |
| No parseable JSON | `_extract_json()` returned None | `{"error": "no_json", "raw": stdout[-2000:]}` |
| Caller-side spawn failure | Generic `Exception` around `create_subprocess_exec` | `{"error": "spawn_failed: <msg>"}` |

Return `({}, usage)` in all failure cases. Caller's existing `if not decision_input` branch records a `hold` and archives the request — safe default for a trader, equivalent safe default for any decision system.

## Hot-swap rollback knob

Wire `BRAIN_PROVIDER` env at the call site:

```python
brain_provider = (os.environ.get("BRAIN_PROVIDER") or "hermes").strip().lower()
if brain_provider == "hermes":
    from agent.hermes_brain import decide as _hermes_decide
    decision_input, usage = await _hermes_decide(slow_ctx=slow, medium_ctx=medium, fresh_ctx=fresh, logger=log)
else:
    # legacy SDK path
    decision_input, usage = await opus.decide(...)
```

The legacy SDK engine stays constructed (cheap) so flipping `BRAIN_PROVIDER=sdk` in `.env` is a hot revert without restart. **This is the panic button.** If the Hermes subprocess path ever regresses in production, the operator flips one env var, next cron tick is back on the SDK.

## Latency budget

Real measurement (KrakenCLIAgent v0.2.0, paper mode, BTC/USD vol_surge synthetic):
- Hermes startup + config load: ~3-5s
- Skill loading (2 skills): ~1-2s
- Opus call w/ thinking (focused 1-3 symbol payload): ~25-30s
- JSON parse + return: <100ms
- **Total warm round-trip: ~37s**

Default `HERMES_BRAIN_TIMEOUT=240` is loose; cron tick budget is 60s. If your decision needs to happen faster (every-30s loop, every-15s loop), the SDK path is faster (no Hermes startup overhead) — wire BOTH and pick `BRAIN_PROVIDER=sdk` for the tight-loop case.

## When NOT to use this pattern

- Decision cadence < 60s and persona/strategies are static (no benefit from skill loading, latency hurts).
- The "brain" is actually deterministic logic with one LLM call for narrative (use raw SDK + a memory-bridge sidecar — see `agent/hermes_memory.py` pattern in the umbrella SKILL).
- Operator hasn't asked for it. The strangler-fig pattern (host-side memory bridge around raw SDK) is the right call when self-memory IS the ask. Match the operator's level of ambition.

# Verified research patterns — actual prompts that worked (2026-06-21)

Reference for `verify-before-build` skill. These are the actual subagent
context blocks + deliverable format that produced cited, useful research
in one session. Copy-adapt for new domains.

## Pattern A — "does vendor X's claimed feature exist?"

Use when operator references a vendor product you can't verify from training.

```python
delegate_task(tasks=[{
    "goal": "Determine what 'official Robinhood agentic / API setup' actually exists as of mid-2026, with citations to docs/announcements. The operator wants to build a stock-focused trading bot 'using the official agentic setup.' I do not want to invent something that doesn't exist.",
    "context": """Research-only, no code. Use web tools. Return verified findings with URLs.

Specific questions to answer with sources:

1. **Robinhood's official API surface for stocks (equities).** Is there a public, documented REST/WS API for stock trading from Robinhood as of 2026? Cite the canonical URL. (As of my training I believe the only OFFICIAL public API is `/api/v1/crypto/trading/` Ed25519-signed, crypto-only. Confirm or refute with a real docs link.)

2. **Robinhood Cortex AI** — confirm/refute: is this a consumer-facing AI assistant inside the Robinhood app (read-only portfolio insights) or has it been extended to programmatic agent control? Find the canonical announcement / docs URL.

[... 6 more specific verifiable questions ...]

Deliverable format:
  A. Per-question answer with at least one cited URL each (DOC, BLOG, GITHUB, or PRESS-RELEASE).
  B. If you cannot find a real source for something, SAY 'no verified source found' — do NOT invent.
  C. Final ranked recommendation with reasoning.

The operator's #1 value is honest uncertainty over confident guesses. If something doesn't exist, say so plainly.""",
    "toolsets": ["web", "terminal"],  # CRITICAL — see notes below
}])
```

**Why this worked:**
- "Determine what actually exists" framing — operator wants verification, not invention
- Operator's actual quoted phrase included so the agent knows what's being asked
- "No verified source found" is explicitly named — gives the agent a graceful out instead of padding
- Numbered specific questions with hypotheses to refute — not open-ended "tell me about X"
- "Cited URL each" — concrete deliverable spec
- `terminal` in toolsets so the agent can curl/web_extract when search rate-limits

**Result:** 22 api_calls, 254s duration, found Robinhood Agentic Trading MCP launched 2026-05-27 with verified endpoint + tool list + docs URLs.

## Pattern B — "SOTA in domain Y, given we already have these things"

Use when surveying the field around an existing system. The "given we already have" framing is load-bearing — it prevents the subagent from listing what you already have as recommendations.

```python
{
    "goal": "Survey 2026 state of the art in agentic + algorithmic CRYPTO trading. Identify signal sources, infrastructure patterns, and agent architectures we should consider for a Kraken-focused LLM-driven trader that's already substantially built.",
    "context": """Use web_search and curl/web_extract via terminal. Cite real URLs for every claim. If you cannot verify, say 'no verified source found' — do NOT invent.

Current state of the operator's bot at /root/DEV/KrakenCLIAgent (so you don't recommend things we already have):
- Kraken spot via official `kraken` CLI v0.3.2+
- Claude Opus 4.7 brain, 4-block prompt-cache topology (system / slow / medium / fresh), extended-cache-ttl-2025-04-11 beta header
- Strategy book in system prompt: EMA-trend-pullback, Donchian-breakout, RSI-reversion, options-skew-reversal, news-momentum
- [... 10 more existing capabilities ...]

QUESTIONS — answer each with cited URLs:

1. **MISSING signal sources for 2026-era crypto algo bots.** For EACH source listed below, find: official URL, 2026 free tier limits, paid pricing, what signal it gives a trend-or-breakout bot. Use curl to hit their docs/pricing pages if needed.
   - Glassnode (on-chain)
   - [... 15 specific sources to verify ...]

2. **MCP servers for crypto data / exchanges** that exist in 2026. Specifically search github.com/modelcontextprotocol/servers and broader. List any with: repo URL, what it exposes, stars, last-push date.

[... more focused buckets ...]

DELIVERABLE format:
A. Numbered findings, every claim cited.
B. TOP 5 signal sources to add, ranked by signal-value-per-implementation-hour. For each: (source, free-tier limit, what signal, ~hours to wire, why it matters).
C. Architecture patterns worth adopting, with link to canonical implementation.
D. Honest 'we already have this' callouts.
E. 'No verified source found' wherever you can't cite.""",
    "toolsets": ["web", "terminal"],
}
```

**Why this worked:**
- Inventory of existing capabilities prevents the agent from listing them back as recs
- Specific named sources to verify (not "find good signal sources" — actually 15 candidates with names)
- "TOP 5 ranked by signal-value-per-implementation-hour" — forces prioritization
- "Honest 'we already have this' callouts" — invites the agent to push back on its own list
- `curl` mentioned explicitly so agent knows to fall back to direct fetch when search fails

**Result:** 21 api_calls, 399s. Verified pricing for Coinalyze ($0 with key), DefiLlama (free no key), Whale Alert (free tier). Listed 14 MCP servers by repo/stars/last-push. Called out 11 existing capabilities the bot already had.

## The toolsets gotcha — symptoms of a no-web dispatch

Without `toolsets=["web", "terminal"]`, subagents return broken output. Real session samples:

**Symptom 1: Looped plan**
```
"I'll research this systematically. Let me start with the broker landscape, since that's the foundation.
;
## Phase 1: Broker APIs
;
## Phase 1: Broker APIs
;
## Phase 1: Broker APIs
[... 25 more repeats ...]"
```
The agent typed out its own plan, then looped because it had no tool to actually execute the research.

**Symptom 2: Literal tool-call as text**
```
"{\"name\": \"skill_view\", \"input\": {\"name\": \"hermes-agent\"}}"
```
The agent tried to invoke a tool and failed; the text version leaked into output.

**Symptom 3: Confident output, zero URLs**
Long, fluent markdown with no citations. The agent hallucinated.

**Fix in all cases:** re-dispatch with `toolsets=["web", "terminal"]`. Confirm via the result's `api_calls` count (should be 10+) and `tool_trace` (should show real `terminal` / `web_search` calls).

## Verifying the result before trusting it

Look at the returned `tool_trace` array. Healthy traces look like:
```json
[
  {"tool": "terminal", "args_bytes": 124, "result_bytes": 665, "status": "ok"},
  {"tool": "terminal", "args_bytes": 298, "result_bytes": 459, "status": "ok"},
  ...
]
```

Red flags:
- `tool_trace: []` — agent did nothing
- 1-2 entries when the question had 8 sub-questions — surface-level
- All `"status": "error"` — tools were failing; result is hallucinated

Healthy `api_calls` count: 15-40 for a substantive research task. <5 means it didn't really try.

## Synthesis output format that worked

After subagents return, present to operator with these sections in order:

1. **Headline finding** — "🟢 Verified: X exists" or "🔴 X does not exist as described, but Y does"
2. **What the verified thing IS** — endpoint, auth, capability — every claim with the source URL inline
3. **Architecture diagram** — text/ASCII showing how the pieces fit
4. **What's verified, what's blocked, what's TBD** — explicit
5. **Cost/time estimate** — phases with hours, blockers named
6. **Decision matrix via `clarify()`** — 3-4 paths, operator picks

Don't write code in this turn. The synthesis IS the deliverable for sign-off.

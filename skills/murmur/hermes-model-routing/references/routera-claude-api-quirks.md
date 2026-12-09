# Routera Claude API — `/v1/messages` operational quirks (observed 2026-08-05)

Verified against `https://api.routera.one/v1/messages` with `x-api-key` + `anthropic-version: 2023-06-01`, model `anthropic/claude-opus-5`, plain HTTPS (no SDK).

## Available models on the Anthropic path
The Chat/Responses model listing (`routera_one/v1/models`) does NOT expose Anthropic models. Usable Anthropic-family IDs live only on the `/messages` path. Confirmed live 2026-08-05: `anthropic/claude-opus-5`, `anthropic/claude-opus-4-8`, `anthropic/claude-sonnet-4-6`. Sonnet 5 is G0I-only.

## Anatomy of a working call
```json
{
  "model": "anthropic/claude-opus-5",
  "max_tokens": 8000,
  "thinking": {"type": "enabled", "budget_tokens": 2000},
  "messages": [{"role": "user", "content": "..."}]
}
```
Model id must carry the `anthropic/` prefix on this route.

## Failure modes observed (all 100% reproducible)

### 1. Thinking token drain — empty text
With no `thinking` field (or `"adaptive"`), the model spends the ENTIRE `max_tokens` as
`thinking_tokens`, returns `HTTP 200` with `content=[{"type":"thinking",...}]` and **no text block**.
Mitigation: set `max_tokens` well above the thinking budget (e.g. `budget_tokens=2000`, `max_tokens=8000+`) so headroom exists after thinking.

### 2. `thinking:"disabled"` is rejected
```
HTTP 400 — "`clear_thinking_20251015` strategy requires `thinking` to be enabled or adaptive"
```
The Routera wrapper is spec-noncompliant here; it refuses the standard Anthropic "off" knob. Do not send `thinking: {"type":"disabled"}`.

### 3. `upstream_unavailable` under real load
With reasoning enabled and a substantive (~600+ input tokens, high budget) prompt, requests
repeatedly return:
```
HTTP 502 — {"error":{"message":"The upstream model provider was unavailable.","code":"upstream_unavailable"}}
```
Observed at ~60s gateway timeout, 3/3 consecutive on 2026-08-05. Small / trivial prompts on the same route succeed in seconds (e.g. "17*23" → `text` returned, `thinking_tokens: 0`). Diagnosis: the upstream becomes flaky exactly when reasoning load is non-trivial. Today this makes Opus 5 unfit for long verification/analysis calls; retry trivial probes to distinguish re-connected vs still-degraded.

### 4. Anthropic-side endpoint must be `/messages`
The `chat/completions` path answers with
`HTTP 400 — Anthropic models must use the /v1/messages endpoint.`
Never send Claude to `routera_openai` or `routera_codex`.

## What "Claude Opus 5 is down" actually meant
On 2026-08-05 the route answered trivial probes (HTTP 200 → "OK") but was unusable for real work. Callers must distinguish "model reachable" from "model usable for its lane": probe with a small analytical question, check for both a `text` block AND `thinking_tokens > 0` (meaninging reasoning actually happened), and never treat "OK" as verdict evidence.

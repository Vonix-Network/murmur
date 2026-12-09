# Routera model-prefix and endpoint-shape pitfalls

This file records Routera-specific invocation failures corrected **after** a prior model list was cached and assumed static. The prior skill's `observed route facts` table (with exact model IDs) is a *snapshot*, not a guarantee.

## 1. Bare model IDs may return 404 after the inventory changes

**Observed (2026-08-05):** The `routera_claude` route rejected `claude-opus-4-5` with:

```
{"error":{"message":"The requested Routera model was not found.","code":"model_not_found"}}
```

**Diagnosis:** The prior `hermes-model-routing` skill's `Observed route facts` table was written when the route inventory included `claude-opus-4-5`. The live inventory changed (specifically: no `claude-*` models are currently exposed on that route under the bare name). The provisioned model identifiers moved to a namespaced form.

**Fix:** Before reporting "model not found" or falling back, **always** fetch the route's live model list and compare:

```bash
# cURL (or client) against the exact base URL; use only structural key/id extraction
source ~/.hermes/cache/claude-code-routera.env >/dev/null 2>&1 || true
curl -s --max-time 15 "${ANTHROPIC_BASE_URL}/v1/models" \
  -H "x-api-key: $ANTHROPIC_API_KEY" | jq -r '.data[].id' | grep -i claude || echo "no claude models listed"
```

**Pattern:** model IDs are volatile across providers. **Never trust a previously-learned model list** — re-fetch it when you see a `model_not_found` or `HTTP 404` on what *should* be a configured model.

## 2. Provider endpoint-shape matters: `/messages` vs `/chat/completions`

**Observed:** Three failure shapes on the *same* provider when the ID was still wrong or the transport shape was wrong:

| Invocation | HTTP | Error | What it tells you |
|---|---|---|---|
| `routera_claude` → bare name via `x-api-key` | **404** | `The requested Routera model was not found.` | ID not in live inventory; fetch list |
| `routera_claude` → same bare name via **Anthropic-style** `/v1/messages` | **404** | `Model 'anthropic/claude-opus-5' not found (ref=...)` | Provider does not recognize the Anthropic-shape message endpoint for that ID; not just a prefix issue |
| `routera_claude` → same name with `Bearer` to `/v1/chat/completions` | **400** | `Anthropic models must use the /v1/messages endpoint.` | Wrong endpoint *shape*; switch to `/v1/messages` with `x-api-key` |
| `routera_claude` → prefixed name with `x-api-key` to **`/v1/messages`** | **502** | `The upstream model provider was unavailable.` | Transport + shape were correct; upstream Routera/Claude infrastructure was unavailable at that moment |

**Fixes:**
- Any `400` that mentions an endpoint (e.g. "Anthropic models must use the /v1/messages endpoint") is a **transport-shape error** — not a model-unavailability error. Fix by using the endpoint shape the provider demands, not by changing models.
- A `502` from the upstream model provider is **infrastructure availability**, not config. Do NOT keep switching IDs or falling back. Record the error, stop, and reattempt later. Never say "the model doesn't exist" when you see a 502.

## 3. Correct pattern: fetch list → use prefixed ID → correct endpoint

```bash
# 1) Fetch live list (structural only — extract id, never the full file)
curl -s "${ANTHROPIC_BASE_URL}/v1/models" -H "x-api-key: $ANTHROPIC_API_KEY" | jq -r '.data[].id' | grep claude

# Returns (observed 2026-08-05): anthropic/claude-sonnet-4-6, anthropic/claude-opus-5, anthropic/claude-opus-4-8

# 2) Use the prefixed ID with the exact endpoint shape
curl -s --max-time 90 "${ANTHROPIC_BASE_URL}/v1/messages" \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  -d '{"model":"anthropic/claude-opus-5","max_tokens":100,"messages":[{"role":"user","content":"Hi"}]}'
```

**Do not:** fall back to a different model or route because of a `404` or `502` without fetching the list. A `502` is upstream unavailability, not a routing error.

## 4. Fallback policy after a verified infrastructure outage

After exhausting corrected retries (prefixed ID + correct endpoint shape) **and** fetching the live list:

1. **Stop.** Record the exact HTTP code, endpoint, and error message (e.g. `502 The upstream model provider was unavailable` on `routera_claude` / `anthropic/claude-opus-5` via `/v1/messages`).
2. **Wait.** The outage is infrastructure, not configuration. A second immediate retry within ~10 minutes is likely to hit the same upstream state.
3. **Escalate:** If an independent verifier (e.g. Sol) is pinned as required and the route is unavailable, do **not** substitute the orchestrator's or a lower-tier model's analysis as "independent." Deliver the analysis yourself, plainly labeled as *not independently verified*, and surface the infrastructure blocker to the owner. The failure is a `E-SOL-PREFLIGHT` class problem, not a justification to accept on your own.

The above is a **provider/transport pitfall**, not a general workflow rule. It is only effective if the caller treats model inventories as volatile and endpoint shapes as provider-dictated, not assume they persist from prior sessions.
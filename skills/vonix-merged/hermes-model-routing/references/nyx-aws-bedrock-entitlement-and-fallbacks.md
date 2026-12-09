# Nyx AWS/Bedrock entitlement and fallback evidence

Use this reference for live model selection on a custom OpenAI-compatible AWS Bedrock Mantle endpoint. It records the reusable method, not a permanent claim that a model will remain available.

## Redacted probe pattern

Read the bearer/API credential from the approved service environment without printing it, then make tiny authenticated requests:

```python
import json, urllib.request, urllib.error

base = "https://<mantle-host>/v1"
token = <read from approved environment; never print>
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Catalog visibility
GET /models

# Account-scoped status, when supported
GET /models/<model-id>

# Exact transport probe
POST /chat/completions
{
  "model": "<model-id>",
  "messages": [{"role": "user", "content": "Reply OK."}],
  "max_tokens": 8,
  "stream": false
}
```

Record only model, transport, HTTP status, latency, and a redacted error class/message. A model can appear in the catalog while the account-scoped status says `unavailable`; that is an entitlement blocker, not a Hermes routing bug.

## Fallback configuration shape

Use the current plural key and keep each candidate explicit:

```yaml
model:
  default: <verified-primary>
  provider: custom
  base_url: https://<mantle-host>/v1
  api_key: ${AWS_BEARER_TOKEN_BEDROCK}
  api_mode: chat_completions

fallback_providers:
  - provider: custom
    model: <verified-fallback-1>
    base_url: https://<mantle-host>/v1
    api_key: ${AWS_BEARER_TOKEN_BEDROCK}
    api_mode: chat_completions
  - provider: custom
    model: <verified-fallback-2>
    base_url: https://<mantle-host>/v1
    api_key: ${AWS_BEARER_TOKEN_BEDROCK}
    api_mode: chat_completions
```

Do not retain a parallel legacy `fallback_model` key. Do not put secret values inline in a skill, report, diff, or chat message.

## Acceptance sequence

1. Back up the live config.
2. Probe the catalog and account status.
3. Probe every candidate independently using the exact intended API mode.
4. Rank by capability fit first, then latency/reliability and cost.
5. Configure primary, ordered fallbacks, and auxiliary routes.
6. Preserve ownership/permissions and restart the service.
7. Verify service readiness, MCP health, the product verification script, and a fresh non-sensitive Hermes request.
8. Inspect the per-turn log to prove the effective provider, model, base URL, API mode, and successful completion.

## Observed session lesson

In the inspected Mantle account, `zai.glm-5`, `moonshotai.kimi-k2.5`, `minimax.minimax-m2.5`, and `deepseek.v3.2` all passed small `/chat/completions` probes, while GPT-5.6 entries did not accept either `/responses` or `/chat/completions` despite catalog visibility. `xai.grok-4.3` exposed a large capability profile but did not pass the chat route and timed out on the response route; it was therefore not accepted as a fallback. These observations are time- and account-scoped and must be re-probed before reuse.

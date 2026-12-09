# Hermes provider cache diagnostics: GPT custom vs Claude Anthropic-compatible

Use this reference when a Hermes setup shows unexpectedly high fresh input, low cache-read ratio, or context-overflow on a model route that should be cheap/cache-heavy.

## Durable lesson

Prompt-cache behavior is route/protocol dependent, not just model-name dependent.

In one observed setup:
- Claude Opus 4.7 via a custom provider with `api_mode: anthropic_messages` triggered Hermes' Anthropic prompt-caching path (`cache_control` breakpoints on system + last 3 non-system messages).
- GPT 5.5 via a generic custom `chat_completions` endpoint did not trigger the Anthropic cache-control path and was not on the Codex Responses transport that sends `prompt_cache_key`.

Result pattern from Hermes session DB aggregates:
- `claude-opus-4-7`: cache reads far exceeded fresh input because explicit Anthropic cache markers were active.
- `gpt-5.5` custom chat-completions: cache reads were much closer to fresh input and did not show the same cache-heavy behavior.

## Diagnostic steps

1. Check current model route:
   - `model.provider`
   - `model.base_url`
   - `model.api_mode`
   - custom provider entry for that model.

2. Compare session-level aggregates by model from `state.db.sessions`:
   - `input_tokens`
   - `output_tokens`
   - `cache_read_tokens`
   - `cache_write_tokens`
   - `api_call_count`

   Useful ratios:
   - `cache_read_tokens / input_tokens`
   - average fresh input per call: `input_tokens / api_call_count`
   - average cache read per call: `cache_read_tokens / api_call_count`

3. Inspect `agent.log` API call lines:
   - `model=... provider=... in=... out=... cache=X/Y (%)`
   - context errors like `Your input exceeds the context window of this model`.

4. If an endpoint rejects around ~240K tokens while config declares 1M, lower the custom provider model `context_length` to an empirically safe value so Hermes compresses before provider rejection.

## Pitfalls

- Do not assume `context_length: 1000000` creates cache hits; it only changes when Hermes decides to compress.
- A generic custom OpenAI-compatible `chat_completions` route may not receive explicit cache controls unless the provider/profile supports them.
- If GPT-family custom route overflows, using the same route for auxiliary compression can fail or time out. Prefer a reliable auxiliary compression model/route when available.
- Dotted config paths can mis-handle model IDs containing dots (for example `gpt-5.5`) by splitting the model ID. For nested custom-provider edits involving dotted model names, verify the YAML structure afterward and avoid leaving accidental keys like `gpt-5: { 5: ... }`.

## Fix pattern

For a custom GPT route whose real usable window is ~240K, set the custom provider model entry to a conservative limit, then restart or reset the session:

```yaml
custom_providers:
  - name: GPTG0i
    base_url: https://api.g0i.ai/v1
    api_mode: chat_completions
    models:
      gpt-5.5:
        context_length: 240000
```

After changing config, start a fresh session or restart the gateway so running agents reload the limit.

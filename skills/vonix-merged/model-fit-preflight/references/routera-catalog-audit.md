# Routera catalog audit reference

Use this reference for the repeatable shape of a current Routera model/pricing audit. Values are dated observations, not durable truth; re-probe before routing changes.

## Observed 2026-08-04

- `https://www.routera.one/models` hydrated to **24 web catalog entries**.
- `GET https://api.routera.one/v1/models` returned **17 OpenAI-compatible entries**.
- `GET https://api.routera.one/v1/models?compat=anthropic` returned **7 Anthropic-compatible entries**.
- The split is expected: Routera's docs explicitly say the default API catalog excludes Anthropic Messages models.
- The web catalog shows Routera multipliers and model detail pages; the API catalogs show stable IDs, protocol, context, capability flags, and raw `pricing.prompt` / `pricing.completion` strings.

## Routera billing formula

Routera's public token-accounting docs define:

```text
weighted_tokens =
  uncached_input
  + output * 2
  + cache_reads * 0.1
  + cache_writes * 2

billed_tokens = ceil(
  weighted_tokens
  * model_multiplier
  * applicable_context_multipliers
)
```

For supported OpenAI models, input above 272K applies the documented long-context modifiers (input/cache 2x, output 1.5x). Routera PAYG observed on the homepage was `$30 / 100M` billed tokens; plans are a separate subscription calculation. Never convert raw provider `$ / M-token` fields directly into tenant credits without applying the Routera accounting contract and Tecton's own margin/credit policy.

## Current catalog IDs observed

OpenAI-compatible:

```text
openai/gpt-5.5
openai/gpt-5.6-sol
openai/gpt-5.6-terra
openai/gpt-5.6-luna
xai/grok-4.5
grok-imagine-video
xai/composer-2.5-fast
xai/hidden-not-4.5-low
grok-imagine-video-1.5
xai/hidden-not-4.5-medium
moonshot/kimi-2.6
moonshot/kimi-k3
z-ai/glm-5.1
minimax/minimax-2.7
google/gemini-3.1-flash-image-preview
google/gemma-4-31b-it
qwen/qwen3.5-27b
```

Anthropic-compatible:

```text
anthropic/claude-opus-4.8
anthropic/claude-fable-5
anthropic/claude-opus-4.7
anthropic/claude-opus-5
anthropic/claude-opus-4.6
anthropic/claude-sonnet-4.6
anthropic/claude-haiku-4.5
```

Special media models use native pricing, not comparable text token pricing: Grok Imagine Video `$0.02/second`, Grok Imagine Video 1.5 `$0.04/second`, and Gemini 3.1 Flash Image Preview `$0.01/1K image` for the listed 1024x1024 size.

## Tecton reconciliation rule

The six-agent architecture is authoritative in current source (`control-plane/src/agents_cfg/mod.rs` and `AGENT-ARCHITECTURE.md`). Historical docs and migrations may still say four/eight agents or seed old names such as `claude-sonnet-4` and `claude-opus-4-8`; inspect source, migrations, and live database state separately. Updating `agent_default_models`, `model_prices`, provider protocol, or billing semantics is R3 control-plane work. Require exact IDs, provider/API mode, deterministic metering tests, migration read-back, and an independent review before accepting the candidate.

## Pitfalls

- Calling only `/v1/models` and reporting it as "all Routera models" omits the Anthropic catalog.
- Treating the model page's friendly label as the stable API ID.
- Treating Routera's raw prompt/completion price as the same thing as the Routera multiplier or Tecton credit charge.
- Assigning an alias with an opaque/undocumented-looking slug without an exact-ID probe.
- Using stale Tecton migration seed values as current Routera pricing.

# Velt/Nyx Bedrock routing reference

Session-derived details for the reusable Hermes model-routing workflow.

## Target

Velt/Nyx is a separate Hermes home at `/root/DEV/VeltSupport/hermes_home`; do not assume it shares the default `/root/.hermes` profile state.

## Confirmed Bedrock IDs

- Primary Ministral: `mistral.ministral-3-14b-instruct`
- Qwen coding delegate: `qwen.qwen3-coder-30b-a3b-v1:0`
- DeepSeek model catalog ID labeled DeepSeek-V3.1: `deepseek.v3-v1:0`

The user initially referred to `qwen.qwen3-coder-30b-a3b-instruct` and `deepseek.v3.1`; the Bedrock model cache resolved these to the exact IDs above. Always prefer current account/region discovery over stale remembered IDs.

## Fallback ordering used

1. Bedrock DeepSeek V3.1
2. OpenRouter Gemini 2.5 Flash
3. OpenRouter NVIDIA Nemotron 3 Ultra Free
4. OpenRouter Qwen3 Coder Free
5. OpenRouter NVIDIA Nemotron 3 Super Free
6. OpenRouter Gemma 4 27B Free
7. OpenRouter Llama 3.3 70B Free
8. OpenRouter Hermes 3 405B Free

## Important implementation limitation

Normal Hermes delegation config pins one child provider/model. It cannot select Qwen versus DeepSeek per individual `delegate_task` call from the default model-facing schema. Implement nuanced routing in the profile's SOUL/context instructions; use the configured delegate for deliberate balanced coding work and use DeepSeek as fallback/escalation where the runtime supports it.

## Secret handling

Credentials belong in the target profile's `.env` or AWS credential chain. Use metadata-only checks such as key-presence/count or file stat. Never read or print `.env` contents, copy secrets into SOUL.md, or include them in delegation context.

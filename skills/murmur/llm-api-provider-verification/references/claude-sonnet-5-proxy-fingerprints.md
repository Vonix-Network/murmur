# Claude Sonnet 5 proxy fingerprints: Cavoti session notes

Purpose: reusable evidence pattern for future “is this actually Claude?” investigations. No API keys are stored here.

## Observed Cavoti behavior

Endpoint: `https://cavoti.com/` claimed model `claude-sonnet-5`.

Cavoti homepage identified the service as Chinese “大模型 API 中转站” — a large-model API relay/intermediary. Treat it as a router/proxy unless provider-side evidence proves otherwise.

Working surfaces:

- `GET /models` and `GET /v1/models`
- `POST /chat/completions` and `POST /v1/chat/completions`
- `POST /messages` and `POST /v1/messages`
- OpenAI-style streaming and Anthropic-style streaming
- OpenAI tools and Anthropic tools

The Anthropic-style `/messages` response contained proxy/wrapper fields:

- `conversationId`
- `conversation_id`
- `tool_calls` alongside Anthropic `content` blocks
- multilingual error payloads (`message_zh`, `message_en`)
- router wording like “not supported by any configured account in this group”

Auth/version laxity:

- Accepted `x-api-key` with `anthropic-version`.
- Accepted `Authorization: Bearer` with `anthropic-version`.
- Accepted both headers.
- Accepted `x-api-key` even without `anthropic-version`.

That is not strong Anthropic API fidelity.

## Official Claude Sonnet 5 checks that should fail with 400

Official Claude Sonnet 5 documentation says these behavior changes apply:

- Non-default `temperature`, `top_p`, or `top_k` returns HTTP 400.
- Manual extended thinking, e.g. `thinking: {"type":"enabled","budget_tokens":1024}`, returns HTTP 400.
- Assistant message prefill returns HTTP 400.

In the Cavoti session all of these returned HTTP 200, often with normal text output. This is strong evidence that the endpoint is not a faithful raw Anthropic Claude Sonnet 5 API surface, even if the upstream could still be some Claude-family model.

## Scored benchmark follow-up

A later exact-scored mini benchmark across the seven exposed Claude aliases found only two aliases were exhausted (`claude-fable-5`, `claude-sonnet-4-5` returned 403 `All available accounts exhausted`). The working aliases (`claude-opus-4-6`, `claude-opus-4-7`, `claude-opus-4-8`, `claude-sonnet-4-6`, `claude-sonnet-5`) scored poorly on simple deterministic tasks, with `claude-sonnet-5` scoring 2/6 on both OpenAI `/chat/completions` and Anthropic `/messages` surfaces. Failures included arithmetic, string transformation, JSON filtering, and Python trace tasks; all working aliases got only the self-referential truth puzzle and suffix-sort task reliably.

Routing/accounting clues from that benchmark:

- Successful aliases had nearly identical latency (~2.5–2.9s) and almost identical usage accounting.
- On `/messages`, `claude-opus-4-8` and `claude-sonnet-5` reported identical per-task `input_tokens`/`output_tokens` while producing different wrong answers.
- `claude-sonnet-5` again accepted documented first-party Sonnet 5 400 cases: non-default temperature, manual thinking, and assistant prefill all returned 200.

This scored run is not proof of a different upstream, but it materially weakens the claim that the alias behaves like first-party/frontier Claude Sonnet 5.

## Interpretation pattern

Recommended verdict wording for similar cases:

- “Functional compatibility: PASS/MIXED” when requests and streaming work.
- “Authenticity: UNPROVEN or FAIL” when documented provider behavior does not match.
- “Use as `provider/model-via-router`, not as first-party `anthropic/model`.”

Avoid saying “definitely fake model” unless there is direct evidence of a different upstream. The stronger, safer claim is: “this is a proxy/wrapper claiming the model; black-box tests do not certify the upstream, and API fidelity contradicts first-party behavior.”

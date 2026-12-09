# Claude Opus route identity and cache evidence

Use this reference whenever an Opus 5 advisory/review is requested or when route-specific behavior, caching, or provider usage is being reported.

## Model identity is not transport identity

`anthropic/claude-opus-5` identifies the requested model, but it does not prove which client or API surface carried the request. Record all of:

- invocation client: Hermes direct, Claude SDK/API, Claude Code wrapper, or Codex CLI;
- provider alias and endpoint family;
- API mode: Anthropic Messages, Codex Responses, or OpenAI-compatible Chat Completions;
- exact model ID;
- output path and usage telemetry source.

A `codex exec -m anthropic/claude-opus-5 -c model_provider=routera` invocation uses Codex's configured Routera OpenAI-compatible `/v1` provider unless the invocation explicitly selects the Claude/Anthropic-Messages route. It is therefore not evidence that Hermes `routera_claude` or the Claude SDK path was exercised.

The intended Claude route in the reviewed Hermes config is structurally distinct:

```text
provider: routera_claude
api_mode: anthropic_messages
endpoint: Routera base + /v1/messages
model: anthropic/claude-opus-5
```

Do not describe a Codex/Routera OpenAI-compatible run as an "approved Claude route" merely because the model string contains `anthropic/`.

## Cache evidence rules

- A provider usage record with `cache_read_tokens: 0` and positive `cache_write_tokens` proves a fresh cache-write event for that recorded call, not a cache hit.
- Absence of a usage record for the substantive call is **unverified**, not proof of zero cache reads.
- A separate probe's cache write cannot be assumed to benefit a later new session; cache keys, route, prompt prefix, provider, and session continuity must match.
- Codex token events, Hermes raw transport input, and Routera ledger usage are different evidence sources. Do not infer Claude-route cache behavior from Codex output alone.
- Report route-specific cache conclusions only from usage telemetry tied to the exact substantive invocation, model, provider, and API mode.

## Required report wording

Before reporting an Opus result, state the verified route in compact form:

```text
client / provider / endpoint-family / API mode / model / usage-source
```

If any field is missing, label route or cache behavior unverified and do not generalize the result to the intended Claude SDK/Anthropic-Messages path.

## Safe verification sequence

1. Prepare a non-sensitive bounded prompt and durable output path.
2. Select the exact intended Claude route, not a generic model string.
3. Verify the provider/API mode in the live config without exposing credentials.
4. Invoke through that route.
5. Read back the durable report and the route-specific usage record.
6. Check HTTP/transport completion, complete output, model, provider, API mode, cache-read, cache-write, and output tokens.
7. Treat missing/partial usage or route mismatch as no route-specific evidence; preserve the advisory content only as model-output data.

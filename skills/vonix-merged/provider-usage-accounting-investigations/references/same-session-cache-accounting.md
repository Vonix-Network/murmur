# Same-session cache and accounting comparison

Use this reference for provider token/charge investigations involving Grok Build, Routera, or OAuth routes.

## Reproduction contract

1. Start one bounded session with a pinned model and route.
2. Send multiple turns through the same session/resume ID; never use separate one-turn sessions when testing chat reuse.
3. Capture raw structured JSON per turn without credentials or prompt secrets.
4. Verify session-ID continuity before aggregating.
5. Record, when present: request ID, uncached input, cache-read input, cache-write input, output, reasoning, provider total, reported cost, retry count, and rate-limit data.
6. If a rate limit interrupts the run, preserve the session and retry the missing turn after the provider window. Do not restart and call the result same-chat evidence.

## Interpretation

Providers expose different contracts:

- OpenAI Responses/Chat Completions often report a prompt/input total that includes cached input; cached tokens are a subset in a details field.
- Anthropic-style responses expose uncached input and cache-read/cache-write buckets separately.
- Codex exec and app-server contracts are version/event specific. A native exec `input_tokens` field can include `cached_input_tokens`; do not treat it as uncached input or assume a camelCase event uses the same convention. Inspect the matching raw usage contract before subtraction or aggregation.

Normalize before comparing. A displayed total of uncached input + cache-read input + output is a token-volume field, not proof that all input was billed at the fresh-input rate.

## Routera/OAuth fault isolation

Separate these measurements:

- tokens sent over the wire;
- normalized uncached input;
- cache-read/cache-write input;
- provider-calculated charge;
- actual credit/account ledger delta;
- accepted upstream request count and retries.

A gateway may appear to double-count if it treats an API prompt total as uncached input and then adds its cached subset again. Real token growth instead points toward cache-key invalidation, changing request prefixes, OAuth/session wrapper changes, or retries after an accepted request. A CLI comparison can show cache behavior and transparent cost, but cannot prove a Routera ledger defect without request-ID and provider-ledger read-back.

## Reporting shape

Report:

```text
route/model/session continuity
per-turn usage buckets and cost
aggregated fresh vs cached input
retry/rate-limit events
what is proven
what remains unknown
safe route decision
```

Never report credential values, raw authorization data, or provider account identifiers.

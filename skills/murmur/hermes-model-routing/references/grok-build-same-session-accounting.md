# Grok Build same-session accounting

Use this reference when investigating whether Grok token/credit usage is being duplicated or merely displayed as input plus cache-read.

## Required test shape

Run multiple bounded messages in one authenticated Grok Build CLI session. Separate one-turn invocations do not test conversational cache reuse.

```bash
set -eu
work=/tmp/grok-accounting
mkdir -p "$work"

# First turn: capture the returned sessionId.
grok -p 'Reply with exactly: ACCOUNTING_TURN_1' \
  -m grok-4.6 --cwd /tmp --output-format json --max-turns 1 \
  --no-subagents --no-plan --permission-mode plan --disable-web-search \
  > "$work/turn1.json"

# Resume that exact session for subsequent turns.
grok --resume <session-id> -m grok-4.6 --cwd /tmp \
  --output-format json --max-turns 1 --no-subagents --no-plan \
  --permission-mode plan --disable-web-search \
  -p 'Reply with exactly: ACCOUNTING_TURN_2' > "$work/turn2.json"

grok --resume <session-id> -m grok-4.6 --cwd /tmp \
  --output-format json --max-turns 1 --no-subagents --no-plan \
  --permission-mode plan --disable-web-search \
  -p 'Reply with exactly: ACCOUNTING_TURN_3' > "$work/turn3.json"
```

Use the live CLI help and `grok models` before dispatch; exact flags change across versions. Pin the returned model ID rather than inventing `grok-build`. Keep prompts non-sensitive and use a disposable cwd.

## Evidence to capture per turn

- `sessionId` — must remain identical across resumed turns;
- `requestId` — should differ per request;
- `usage.input_tokens`;
- `usage.cache_read_input_tokens`;
- `usage.cache_creation_input_tokens`;
- `usage.output_tokens` and, where present, `reasoning_tokens`;
- `usage.total_tokens`;
- `modelUsage` fields;
- `total_cost_usd` / `modelUsage.<model>.costUSD`.

Check the arithmetic explicitly:

```text
input_tokens + cache_read_input_tokens + cache_creation_input_tokens + output_tokens = total_tokens
```

That equality describes the provider's token accounting shape. It does not establish that cache-read tokens were billed as fresh input. Prefer the provider's authoritative cost field and compare the cost of cache-heavy versus cache-light turns.

## Verified result pattern

A three-turn subscription-backed `grok 1.0.0` test on 2026-08-08 reused one session ID:

```text
turn 1: input=11759, cache_read=128,  output=34, total=11921, cost=$0.0237604
turn 2: input=5426,  cache_read=6528, output=27, total=11981, cost=$0.0129724
turn 3: input=11886, cache_read=128,  output=24, total=12038, cost=$0.0239544
```

The cache-heavy second turn cost materially less. The result supports cache pricing/reuse, not duplicate fresh-input billing. It does not by itself prove Routera's separate billing display is correct; attribute Hermes and standalone CLI paths independently.

## Interpretation and limits

- Raw prompt size is not proof of fresh billed input.
- A UI showing input and cache-read separately may look like double counting even when the provider's cost field applies cache pricing.
- A CLI success, model self-report, or cost field is not acceptance evidence for code or production work.
- Do not send secrets, protected payloads, private session contents, or credential-bearing files through this diagnostic.
- If the CLI subscription/default route fails, retry only the same Grok Build CLI with the exact live model ID when the failure is transient and the contract remains valid; do not silently switch to direct Routera OpenAI/G0I Grok. Use the approved Luna/native same-contract fallback or stop according to the risk contract.

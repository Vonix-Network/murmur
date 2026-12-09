<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Same-chat accounting and verification

For charge investigations, test multiple messages in one session—not separate one-turn sessions:

```bash
grok -p "..." -m grok-4.6 --cwd /tmp --output-format json --max-turns 1 ...
grok --resume <same-session-id> -m grok-4.6 --cwd /tmp --output-format json --max-turns 1 ...
```

Capture `sessionId`, `requestId`, `usage`, `modelUsage`, `total_cost_usd`, and `total_tokens` for every turn. In the verified 2026-08-08 subscription test, all three turns reused one session; turn 2 reported `input_tokens=5426`, `cache_read_input_tokens=6528`, `output_tokens=27`, `total_tokens=11981`, and `costUSD=0.0129724`. The total is the sum of input + cache-read + output; the lower cost demonstrates cache pricing, not duplicate fresh-input billing. Raw prompt size alone is not proof of billing.

After quiescence, record candidate HEAD/status, read the actual log, inspect the diff, rerun tests/build/runtime gates, and reject empty/no-op or parse-failure runs. Worker PASS is not acceptance.

### OpenCode reference

Load this only when the user explicitly selects OpenCode or the approved workflow calls for it. The common packet, safety, and verification contract remains in `agent-delegation`.

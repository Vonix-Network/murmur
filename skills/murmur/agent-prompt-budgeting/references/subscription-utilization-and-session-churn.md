# Subscription utilization and session-churn reference

Use this reference when an authenticated Grok subscription is depleting quickly or when a worker fleet is producing many short sessions, probes, retries, or review loops.

## Evidence boundary

The Grok CLI can expose local session telemetry, but local context/token fields are not the provider's weekly quota ledger. Keep these distinct:

```text
local contextTokensUsed / turnCount / toolCallCount
provider-reported usage or quota
actual subscription allowance remaining
```

Never claim that prompt compression saved subscription quota unless the provider's own usage surface confirms it.

## Local trace workflow

After a completed session, export locally without uploading the trace:

```bash
grok trace <SESSION_ID> --local --json
```

The archive contains `summary.json` and `signals.json`. Read only sanitized metadata. Useful fields include:

- `current_model_id` and `reasoning_effort`;
- `turnCount`, `toolCallCount`, and `toolFailureCount`;
- `contextTokensUsed`, `contextWindowTokens`, and `compactionCount`;
- `sessionDurationSeconds`, `errorCount`, and `modelsUsed`.

Do not print or transmit prompts, system prompts, cookies, credentials, or protected file contents from the archive.

## Reasoning-effort lanes

Do not make the most expensive reasoning level the global default merely for convenience. Select it per task:

- `medium`: bounded mechanical/static work, simple documentation, deterministic inspection;
- `high`: normal implementation, integration, UI, and broad debugging;
- `xhigh`: architecture, difficult concurrency/lifecycle failures, arbitration, or a hard final review.

Verify the live CLI and model configuration before relying on flags; the installed CLI exposes `--reasoning-effort` and `--max-turns` in its help output.

## Bounded workflow shape

Prefer one bounded workflow over open-ended chat ping-pong:

```text
inspect → plan artifact when needed → implement → named checks → one targeted review → one repair for concrete defects → final result
```

Every dispatch should define a turn budget, a maximum review/repair count, named checks, and a terminal result schema. Treat these as starting operational budgets, not provider pricing facts:

- static/mechanical: 8–12 turns;
- normal implementation: 25–40 turns;
- difficult debugging: 40–60 turns;
- read-only review: 10–15 turns.

Stop on missing evidence, ambiguity, or a failed repair boundary. Do not ask a worker to continue until it is "completely satisfied".

## Probe and continuation discipline

A route proof remains a required safety gate where the active routing policy requires it. Do not remove or silently cache that gate. Instead:

1. prevent duplicate marker-probe sessions for the same dispatch/window;
2. launch the substantive bounded job immediately after a successful proof;
3. continue a coherent phase with the exact warm session and a compact successor packet;
4. create a new session only when scope, workspace, risk, or lineage materially changes;
5. treat empty/no-summary sessions, retries, and status-only turns as utilization signals to investigate.

## Prompt compression pattern

Keep worker packets to mission, exact owned paths, forbidden paths/effects, source-located inputs, executable gates, stop conditions, budget, and a fixed result schema. Store large plans, inventories, logs, and review packets in durable artifacts and reference their paths instead of pasting them into every continuation.

## Interpretation

A high `contextTokensUsed` value can indicate oversized retained context, but a low value does not prove low provider charge. A high turn count can indicate review churn, but a short session can still be expensive if the provider prices reasoning or long-context requests differently. Use trace data to rank candidates for investigation, then reconcile with the provider's authoritative usage surface.

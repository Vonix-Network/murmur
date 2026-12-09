# Grok local activity audit and safe optimization setup

Use this reference when an authenticated SuperGrok/Grok CLI allowance appears to deplete quickly and the provider's authoritative weekly ledger is unavailable.

## Evidence boundary

Local Grok session metadata is activity evidence, not provider billing. Keep these separate:

- local session/turn/tool/compaction/error counters;
- raw transport input and provider-reported usage, when present;
- cache-read/cache-write/uncached buckets;
- accepted upstream request count and retries;
- provider ledger debit and remaining weekly allowance.

Do not read or aggregate prompts, chat transcripts, memtrace, cookies, environment files, or credential stores for a usage report. A safe local audit reads only per-session `summary.json` and `signals.json` metadata and reports model, reasoning effort, turn count, context-token counters, tool calls, failures, errors, cancellations, and compactions. Never print session summaries or payload bodies merely to identify expensive work.

## SOL advisory route through Hermes

For a non-sensitive advisory about provider economics or workflow optimization, use a bounded route probe followed by one substantive read-only advisory. The verified pattern in this class is:

```bash
hermes chat -Q \
  --provider routera_openai \
  --model openai/gpt-5.6-sol \
  --reasoning xhigh \
  -q 'Reply with exactly SOL_ROUTER_OPENAI_PROBE_OK and nothing else.'
```

Then pass the full sanitized context with `--query-file`, retaining the returned Hermes session ID. Verify the exact model and session in Hermes logs/state; a clean exit or marker alone does not prove route identity. Hermes may normalize the custom provider label in logs, so reconcile the invocation alias with the active provider configuration without exposing credentials.

The advisory must recommend only; it must not accept candidates, authorize effects, silently change Hermes owner-facing routing, or weaken protected-data/risk gates.

## Safe reversible Grok optimization candidate

When the owner explicitly requests setup and no gateway action is authorized:

1. Read the live Grok config and record the active CLI version, model, provider, config source, and warnings.
2. Back up `~/.grok/config.toml` before editing.
3. For normal non-sensitive work, stage:
   - default reasoning `high`;
   - `medium` only for bounded mechanical/static lanes;
   - explicit `xhigh` only for architecture, difficult lifecycle/concurrency failures, arbitration, or hard final reviews;
   - auto-compaction at the documented `85%` headroom point for a 200k context guard.
4. Remove or comment unsupported/unknown config keys only after preserving the original in the backup; an ignored key is not an active privacy or usage control.
5. Run `grok inspect --json` and require the intended model/config source plus no warnings.
6. Run one fresh non-sensitive Grok marker probe with the reasoning flag omitted, then inspect its fresh trace/session metadata to confirm the new default effort actually loaded.
7. Verify the gateway/service boundary separately. A Grok CLI config change must not trigger a gateway restart; record unchanged gateway PIDs when the owner requested no restart.

These changes may improve activity efficiency, but do not claim a percentage saving unless provider-ledger evidence supports it.

## Bounded workflow templates

Templates reduce usage only when they prevent broad exploration, repeated checks, retries, or unbounded self-review. Keep them opt-in until activation is verified. If creating native Grok `.rhai` workflows, follow the installed `create-workflow` procedure: validate one representative path before saving and do not claim catalog activation from file presence. Portable prompt templates are safer when native workflow smoke-checking is not being run.

Recommended starting caps, not targets:

| Lane | Effort | Cap |
|---|---|---:|
| micro-fix | medium | 10 turns |
| bug repair | high | 20 turns |
| bounded feature | high | 28 turns |
| read-only review | high; xhigh only when justified | 14 turns |
| targeted repair | high | 8 turns |

Every template should name exact paths, checks, forbidden effects, no-broad-search/no-narration rules, stop-on-blocker behavior, and a structured candidate result. Use `--no-subagents` by default; fan out only for genuinely large, disjoint lanes.

## Interpretation and deferred decisions

- A high xhigh proportion, many one-turn probes, no-summary sessions, repeated errors/tool failures, or compactions are useful local churn signals; investigate them without treating counts as universal thresholds.
- Same-session continuation can avoid repeated orientation, but a long retained context may become more expensive than a compact successor packet. Compare both shapes rather than assuming warm is always cheaper.
- Do not assume Grok 4.5 has a separate or cheaper SuperGrok quota pool from model-list visibility alone.
- Do not install automatic Routera substitution as a way to extend SuperGrok usage. Routera is an explicit fallback with separate route/accounting semantics.
- Do not convert local telemetry, a provider UI estimate, or an advisory model opinion into billing truth. Reconcile with the provider ledger when making quota claims.

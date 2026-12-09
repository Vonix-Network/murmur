# Grok 4.6 / Opus 5 / GPT-5.6 routing research

Reviewed 2026-08-13. This is research detail, not acceptance evidence and not a substitute for live route probes or a pinned Vonix evaluation.

## Primary public sources

- Grok 4.6 announcement: https://x.ai/news/grok-4-6
- Claude Opus 5 announcement: https://www.anthropic.com/news/claude-opus-5
- Claude model overview: https://platform.claude.com/docs/en/about-claude/models/overview
- OpenAI model catalog: https://developers.openai.com/api/docs/models
- GPT-5.6 Luna: https://developers.openai.com/api/docs/models/gpt-5.6-luna
- GPT-5.6 Terra: https://developers.openai.com/api/docs/models/gpt-5.6-terra
- GPT-5.6 Sol: https://developers.openai.com/api/docs/models/gpt-5.6-sol

## Vendor-published comparison

xAI's Grok 4.6 page reports the following values. Column order is Grok 4.6 High, Grok 4.5 High, GPT-5.6 Sol Max, Fable 5 Max:

| Evaluation | Grok 4.6 | Grok 4.5 | GPT-5.6 Sol | Fable 5 |
|---|---:|---:|---:|---:|
| Artificial Analysis Intelligence Index | 61 | 56 | 61 | 62 |
| GDPVal-AA v2 | 1753 | 1526 | 1728 | 1741 |
| CursorBench v3.2 | 69.9% | 66.7% | 67.2% | 70.5% |
| DeepSWE v1.1 | 65.9% | 54.0% | 73.0% | 70.0% |
| FrontierCode v1.1 Extended | 61.3% | 56.6% | 60.6% | 63.6% |
| APEX-Agents | 57.5% | 47.1% | 56.7% | 59.2% |
| Terminal-Bench v3.0 | 26.0% | 15.7% | 34.6% | 34.1% |
| APEX-SWE | 56.4% | 53.6% | — | 58.8% |
| AA-Briefcase | 1577 | 1313 | 1502 | 1574 |
| Harvey LAB (Vals) | 15.8% | 12.9% | 2.5% | 11.3% |

Interpretation: Grok 4.6 is near Sol on the aggregate index and leads Sol on several knowledge-work/interactive metrics, but trails substantially on DeepSWE and Terminal-Bench. These are vendor-published/compiled figures and justify matched evaluation, not automatic route promotion.

xAI describes Grok 4.6 as focused on long-running agents, broad research, codebase work, and visual/interactive artifacts. It states pricing starts at $2/M input and $6/M output, with a fast variant at twice the price. Treat token-efficiency claims as hypotheses until measured on Vonix tasks.

Anthropic's Opus 5 page describes Opus 5 as a complex agentic coding and enterprise-work model, with strong Frontier-Bench, CursorBench, ARC-AGI 3, AutomationBench, OSWorld, visual-artifact, and long-horizon claims. The Claude model overview documents 1M context, 128K max output, adaptive thinking, and $5/M input + $25/M output. These are strong reasons for trigger-only elevated structure/design review, not a reason to replace independent Sol verification.

OpenAI's model catalog documents the GPT-5.6 family as:

- Sol: frontier complex professional work; $5/M input, $30/M output; 1.05M context; 128K max output.
- Terra: intelligence/cost balance; $2/M input, $12/M output; 1.05M context; 128K max output.
- Luna: cost-sensitive high-volume work; $0.20/M input, $1.20/M output; 1.05M context; 128K max output.

## Hermes routing implications

1. Keep role separation: planner, builder, verifier, classifier, and effect authority remain distinct.
2. Grok 4.6 is a candidate planner/long-running non-sensitive worker lane. It never accepts or independently verifies its own lineage.
3. Luna remains the default implementation/high-volume lane unless a pinned internal evaluation proves a better task-specific route.
4. Terra is a medium-cost typed/build lane; Sol remains the exact independent verifier for locked R3/R4 checks.
5. Opus 5 is trigger-only for elevated structure/design/arbitration review; it is not a standing default or substitute verifier.
6. Benchmark model choice by cost per independently accepted candidate, deterministic-gate pass rate, defect escape rate, latency, retries, and artifact quality—not leaderboard rank alone.
7. A public provider catalog page or successful tiny probe proves neither persistent Hermes inventory nor full capability. Probe the exact model/API pair and update route configuration only with separate authority.

## Route-probe lesson

A bounded non-sensitive `hermes -z` probe using the exact model and provider is valuable when a newly released model is absent from local inventory. In the reviewed session, probes completed for `xai/grok-4.6`, `anthropic/claude-opus-5`, `openai/gpt-5.6-sol`, and `openai/gpt-5.6-terra`. Probe completion proves transport/model availability for that request only; it does not prove tool compatibility, context limits, entitlement durability, or acceptance quality.

## Current-state discrepancy to re-check

The reviewed local config had Grok 4.5 in the configured Routera OpenAI inventory, GPT-5.6 context values of 272K, and no fallback providers, while public OpenAI pages documented a 1.05M context window. Preserve the lower configured ceiling until the exact Routera path is independently capability-probed; never infer provider capability from public documentation or configuration alone.

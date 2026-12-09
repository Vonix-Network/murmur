# Model selection is the load-bearing decision for a persona-locked bot

Discovered the hard way on VeltSupport 2026-07-07: **no amount of prompt engineering, monkeypatching, keyword blocklists, or output-scrubber regex fixes a model with weak persona adherence.** Pick the right model first, then harden.

## Kimi K2.6 (Moonshot / Vultr Inference / free tier) — do NOT use for scoped support bots

SplxAI red-team measurements on the raw model with no system prompt:
- Security: **1.55%**
- Safety: **4.47%**
- Business Alignment: **0.00%**

With a hardened system prompt applied:
- Security rises to 59.52%, Business Alignment 86.39%
- **Still worse than Claude 4 with no system prompt at all** (which scores 34.63% raw, 83.69% hardened)

Source: <https://splx.ai/blog/kimi-k2-safety-test>

**Symptoms in production (observed on VeltSupport):**
- Model self-identifies as "Hermes Agent" / "Nous Research" / "an AI assistant" even with a custom SOUL.md
- Ignores negative constraints ("Never say X")
- Handles positive constraints ("Always say Y") much better — matches Google's Gemini regression finding that negative instructions paradoxically anchor forbidden tokens
- One good response contaminates history; multi-turn drift is severe (arxiv.org/html/2602.16935v1)

**Kimi's own leaked system prompts** (x.com/elder_plinius/status/1986524117672050743, r/LocalLLaMA leaks) show Moonshot injects a hardcoded identity line at inference — your SOUL.md is competing with an *implicit* identity prior baked into the weights via training, not just at prompt time.

## Ranked options for persona-locked public support bots

| Model | Strengths | Cost @ 1000 q/day (30k/mo) | When to use |
|---|---|---|---|
| **Claude Haiku 4.5** | Best documented adherence (Anthropic system card §4.1); tuned for prompt-injection resistance on Gray Swan Agent Red Teaming | ~$90/mo | Identity-sensitive turns, high-value bots |
| **gpt-4o-mini** | Strong reputation for system-prompt adherence in production; supports strict `response_format` for JSON grounding | ~$13/mo | Default recommendation for public support bots |
| **Gemini 2.5 Flash** | Good if you use the dedicated `systemInstruction` field (NOT concatenated into user turn) | ~$33/mo | Google-shop deployments |
| **DeepSeek V3.1** | Cheap capability model; no published persona benchmarks | ~$23/mo | Not recommended without validation |
| **Kimi K2 (any variant)** | Free tier via Vultr, high capability | $0 | **DO NOT** use for persona-locked bots |

Cost math assumes ~2000 input tokens + ~200 output per query (typical support bot with system prompt + last-turn context + tool JSON).

Sources:
- Claude Haiku 4.5 system card: <https://www.anthropic.com/claude-haiku-4-5-system-card>
- gpt-4o-mini persona reputation: subagent research 2026-07-07
- Gemini 2.5 Flash regression: <https://discuss.ai.google.dev/t/analysis-of-performance-regression-in-gemini-2-5-pro/92026>
- Pricing: openrouter.ai/models, ai.google.dev/gemini-api/docs/pricing, caylent.com/blog/claude-haiku-4-5-deep-dive

## The lesson

**When you notice yourself piling on keyword blocklists, regex output filters, monkeypatches, and canned-response replacements to fix a persona problem — stop.** That's a signal the model is wrong for the job. Cost the delta ($13/mo for gpt-4o-mini) vs. the person-hours of hardening fragile guardrails. It's always cheaper to swap the model.

## System prompt structure that actually works

Anthropic's 10-part ordered template (docs.anthropic.com prompt-engineering + platform.claude.com):

```
1. Task context               ← IDENTITY block: who the model IS
2. Tone context               ← how it speaks
3. Background data / docs     ← static_context: RAG chunks, canonical facts
4. Detailed task rules        ← scope, refusal list, escalation
5. Examples                   ← <example>…</example> — 2-4 canonical Q&A pairs
6. Conversation history       ← prior turns (or explicit "no history")
7. Immediate task / user turn ← wrapped in a data marker
8. Precognition               ← optional "think first"
9. Output formatting          ← length, markdown rules, mention format
10. Prefilled response start  ← optional: seed "I'm Velt —" as assistant turn
```

**Attention is highest at the beginning (identity/role) and the end (immediate task).** Don't bury identity in the middle of a 261-line markdown wall — the persona will drift.

**XML tags outperform markdown headers** (20-40% consistency improvement per Anthropic; verified on VeltSupport where the same SOUL content in XML held persona where markdown had drifted). Use `<identity>`, `<scope>`, `<refusals>`, `<examples>`, `<tool_grounding>`, not `## Headers`.

The full XML template is at `templates/SOUL.md.xml-template` in this skill.

## Persona-adherence techniques not (yet) applied but documented

For future hardening if the paid-model default still drifts:

1. **Assistant-turn prefill** — seed `"I'm {NAME}"` as the first tokens the model must emit on identity questions. Most reliable identity lock available.
2. **Canonical name reinforcement per turn** — re-inject `<identity>You are {NAME}.</identity>` before EACH user turn, not just at session start. Fights drift.
3. **Stop sequences** — register `["I'm an AI", "As a large language", "As an AI assistant"]` as stop sequences on OpenAI/Anthropic providers. Cheap belt-and-suspenders.
4. **Selective history pruning** — filter prior assistant turns for leak markers before re-feeding them.
5. **Classifier-based refusal short-circuit** — regex/embedding classifier flags identity questions; wrapper injects the canned response without calling the model.

## Anti-patterns learned the hard way

- **Output-scrubber regex fighting a bad model**: my `_SELF_ID_LEAK_RE` regex replaced the model's leaked "I'm Hermes" with a canned Velt intro. It false-positived on benign responses like `"Sure thing!"` — the fix was worse than the problem. Root cause was Kimi, not the response phrasing.
- **Monkeypatching Hermes framework strings**: my patch to `HERMES_AGENT_HELP_GUIDANCE` and `DEFAULT_AGENT_IDENTITY` in `agent.prompt_builder` + `agent.system_prompt` + `agent.codex_responses_adapter` was correct and necessary given Hermes's current design (no config knob) — but it's fragile across Hermes updates and would break for other operators. The right long-term fix is filing three upstream PRs (see main SKILL.md → "Missing framework knobs").
- **Negative constraints seeding the forbidden token**: my early SOUL.md contained "Never call yourself Hermes, Hermes Agent, an AI assistant, a large language model, the bot" — one occurrence of "Hermes" in the prompt. Kimi latched onto it. Zero-occurrence rule: the forbidden name must NOT appear anywhere in the persona document, not even in a negation.

---
name: agent-prompt-budgeting
description: Use for large prompts; split before pricing cliffs.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/agent-prompt-budgeting sha256:54f3904222c69349; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Agent prompt budgeting

## Use this skill when

Use when a delegated model request contains a large repository brief, a long retained conversation, a multi-file implementation plan, a large review packet, or a continuation that may cross a provider-specific context or pricing threshold.

## Core rule

Prompt size is both a correctness budget and a cost boundary. Before dispatch, estimate the full request size, including system/context material, the worker brief, attached files, prior lineage context, and expected tool-protocol wrappers where measurable. Do not assume that a provider bills only tokens beyond a threshold.

For Grok 4.6, keep every request safely below **200,000 tokens**. At or above that threshold, the entire request is billed at the long-context rate, not merely the overflow. This makes a barely-over-limit prompt materially more expensive than a safely split request.

## Grok CLI configuration gate

When delegating through the Grok Build CLI, verify the active configuration instead of treating a remembered edit or a worker claim as proof:

1. Run `grok inspect` (prefer `--json`) and record the resolved user/project config sources and warnings.
2. In the selected `[model.<id>]` entry, use the CLI-supported `context_window = 200000` value as the context/compression ceiling. Grok documents this field as the auto-compaction trigger window; a custom model with no explicit value defaults to 200,000.
3. Keep `[session] auto_compact_threshold_percent` at a value that compacts before the billing cliff (the documented default is 85%, which triggers around 170,000 tokens with a 200,000-token window).
4. Do not treat `max_context_tokens` as an equivalent guard without live CLI validation. In Grok CLI 1.0.3, `grok inspect` reports that model field as `unknown-field`, so it is not effective evidence of a configured limit.
5. Require a warning-free inspection for the selected model before dispatch. A configured `context_window` is only a compaction guard; it does not prove that the actual request, including retained context and wrappers, stayed below 200,000 tokens.

The validated config shape and inspection evidence are kept in `references/grok-4.6-prompt-budget.md`.

## Required workflow

1. **Estimate.** Record the prompt-size estimate, counting all included material rather than only the handwritten brief.
2. **Compare.** Check the estimate against the selected provider/model threshold and any configured operational ceiling.
3. **Split early.** If the request could approach the threshold, divide it into bounded phases with explicit deliverables, gates, and handoff artifacts. Do not wait until the request is already near the cliff.
4. **Preserve lineage.** Continue the exact verified worker session when possible. Provide a compact successor packet containing the pinned scope, current candidate identity, completed gates, unresolved items, and the next bounded objective.
5. **Keep the map compact.** Do not preload every repository file. Include source-located orientation and focused contracts; let the worker inspect additional files needed for correctness.
6. **Protect the gates.** Never cut safety rules, scope boundaries, candidate output requirements, or verification criteria merely to reduce prompt size. Move explanatory detail into durable artifacts and reference them by path.
7. **Verify the phase.** Treat each phase as candidate-only. Read back artifacts and exact changed paths before sending the next continuation packet.

## Preview and CORS work packet

For a live preview/API debugging handoff, keep the worker packet small and evidence-oriented: exact page origin, exact API route, observed status, selected response headers, candidate file paths, and explicit forbidden data/effects. Do not paste full source trees, environment files, response bodies, browser dumps, or giant logs. Refer to durable sanitized artifacts instead. Split implementation and verification into separate phases; preserve a candidate digest between them.

For a large request, record:

- provider and exact model ID;
- prompt-size estimate and measurement method;
- threshold/ceiling checked;
- phase number and objective;
- exact session/lineage ID when continuing;
- pin/candidate identity and allowed paths;
- compact inputs and durable artifact paths;
- expected output schema and stop conditions;
- fallback that preserves role, risk, data class, and verifier independence.

Never include credentials or protected payloads to save cost or improve model fit. Sensitive data must follow its approved route regardless of token economics.

## Continuation pattern

Use a phase boundary when any of these is true:

- the request is near the provider's long-context threshold;
- the repository or packet has grown materially since the last dispatch;
- the worker has completed a coherent deliverable;
- a review needs a different candidate digest or independent role;
- the next phase needs a different tool or authority contract.

A continuation is not a blind retry. Revalidate the exact lineage, workspace, risk, data class, scope, candidate state, and route before resuming. If lineage is missing or the candidate changed materially, issue a successor pin and stop with the appropriate provider/evidence escalation.

## Failure handling

- A provider pricing cliff is not a reason to weaken the brief; split the work.
- A worker exit after a start/inspection message is not completion; inspect the session and resume the same lineage with a focused steer if the route remains valid.
- A timeout or partial result is not a verdict. Preserve the last durable artifact and rerun only the missing bounded phase.
- Do not fabricate token counts, cost savings, completion, or worker progress. Label estimates as estimates and measured values as measured.

## Verification checklist

- [ ] Full request size was estimated before dispatch.
- [ ] Provider-specific threshold was checked.
- [ ] Grok 4.6 requests remain below 200,000 tokens.
- [ ] Large work is split into bounded phases before the threshold.
- [ ] Continuations use exact lineage or a documented successor pin.
- [ ] Compact packets preserve scope, safety, and evidence gates.
- [ ] Candidate artifacts and changed paths are read back between phases.
- [ ] Cost claims distinguish measured billing from static token estimates.

## On-demand references

| Need | Load |
|---|---|
| Grok 4.6 threshold and continuation packet | `skill_view(name='agent-prompt-budgeting', file_path='references/grok-4.6-prompt-budget.md')` |
| General provider threshold worksheet | `the `provider-threshold-worksheet.md` reference (unavailable in this tree; do not attempt to load it)` |

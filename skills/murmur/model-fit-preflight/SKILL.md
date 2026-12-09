---
name: model-fit-preflight
description: Match models to work by capability, cost, and route.
license: MIT
author: Hermes
version: 2.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/model-fit-preflight sha256:e078011cae9c5c15; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Model-fit preflight

## Use this skill when

- selecting a main brain, delegated worker, CLI lane, fallback, or reviewer;
- comparing task fit, route economics, context cost, or provider availability;
- a route may change the required data boundary, verifier, authority, or acceptance procedure.

## Do not use it when

- the task is a single mechanical read or edit with an obvious deterministic check; use the direct Hermes tool;
- the request would require silently switching the current owner-facing session; record a recommendation and obtain explicit approval or use a fresh session.

## Authority and safety

- **Risk routes the work; evidence accepts it.** A model name, catalog row, subscription, auth status, PID, or transport success is not capability or acceptance proof.
- Select the cheapest route already proven to clear the task's quality floor. Cost MUST NOT lower the risk, data-class, capability, authority, or verifier-independence floor.
- Subscription-backed Grok Build, Routera endpoints, and native Hermes delegation are distinct routes even when they expose the same model family.
- Direct authenticated Grok Build CLI `grok-4.6` is a broad candidate-worker route for eligible non-sensitive implementation, research, UI, tests, and advisory review, plus explicitly bounded sanitized R3 candidates under an approved state owner. It is not the Hermes face, classifier, acceptor, effect authority, or independent verifier.
- Luna remains the owner-facing Hermes coordinator and integrator. Luna is also the approved same-contract fallback when direct Grok Build or Terra is unavailable or ineligible. Terra is a broader typed/schema-bound and R0–R2 candidate lane plus an explicitly bounded sanitized R3 candidate lane under an approved state owner; Terra is not the independent verifier. Routera/G0I Grok is not an automatic fallback; an owner-authorized exception needs its own route pin and fresh proof.
- Protected data requires an approved classified route. If the route is unavailable or ambiguous, STOP with the applicable route blocker.
- Maintain separate capability, route/entitlement, identity, and data-policy evidence. A provider catalog declares capability metadata; it does not prove behavior, current quota, or that the underlying model identity is known.
- For stealth or undisclosed models, do not attribute the model to a lab from self-description, tokenizer overlap, naming, or a community tracker. Report the identity as unknown, retain the strongest hypothesis and alternatives, and keep the hypothesis separate from route approval.
- Treat a free route as client-, account-, quota-, and time-bound. Record the exact model ID, client, endpoint shape, privacy terms, and a fresh task-shaped probe before routing work.

## Workflow

1. **Read live route state.** Use `read_file` or a secret-safe structured CLI inspection to record the active model, provider, API mode, session override, and delegation binding without printing credentials. Done when the current session route and profile default are distinct.
2. **Classify the task envelope.** Record domain/profile, workspace, data class, risk R0–R4, complexity, context size, modality, tool requirements, quality floor, verifier, and effect authority. Done when no material field is unknown.
3. **Separate and prove the route.** Keep declared capability metadata, exact route/entitlement, privacy/retention, and model-identity claims as separate evidence. For stealth or undisclosed models, record identity as unknown and preserve hypotheses and alternatives rather than treating self-report, tokenizer overlap, naming, or community attribution as proof. Then run one bounded, non-sensitive, no-tool probe through the exact client, provider, endpoint/API mode, model ID, and workspace intended for the work. Done only when complete usable output and route identity are recorded. A marker or catalog listing alone is insufficient.
4. **Compare economics after fit.** Compare cost per independently accepted candidate, including cache reads/writes, retries, latency, deterministic-gate failures, rework, and escaped defects. Do not infer Grok Build economics from Routera pricing or Routera entitlement from a working CLI.
5. **Issue a recommendation packet.** Return current route, task envelope, recommended route, rejected alternatives, route proof, expected trade-offs, required gates, fallback contract, verifier independence, and any owner approval required for a session switch.

## External free-route browser benchmarks

Use this procedure when comparing OpenCode/free routes on a browser or visual coding task:

1. Pin the exact provider/model IDs and record the client, API mode, entitlement, and data boundary; never treat a catalog listing, alias, or model self-identification as proof.
2. Use synthetic/public input in a disposable root. Create one clean subdirectory per route and write one immutable common prompt; never let a worker inspect sibling outputs or private project files.
3. Run a bounded no-tool route probe for every exact ID before spending a full build. Capture per-route stdout, stderr, exit status, and a positive marker. An unavailable route is a route blocker, not a failed candidate to rank.
4. Run eligible builds with the same prompt, timeout, runtime, viewport, CDN URL, and workspace contract. Capture logs and status per route; do not use fail-fast shell control across parallel routes because one transient failure can hide usable results from the others.
5. Enforce workspace scope after each run. Check both the candidate directory and its parent for escaped artifacts before acceptance; a successful build does not prove scope compliance.
6. Verify every artifact in the user runtime: parse the HTML, syntax-check extracted JavaScript, render the exact `file://` path in headless Chrome, save a screenshot and DOM dump, inspect browser stderr, and hash the accepted HTML and screenshot. Source markers are supporting evidence, never a substitute for rendered pixels.
7. Have an independent visual/read-only review inspect screenshots, then report capability, route/entitlement, identity, privacy, and acceptance evidence as separate claims. Rank only candidates that clear both the functional gates and the visual quality floor; state visible runtime defects such as low FPS explicitly.
8. Package the prompt, route probes, build logs, artifacts, screenshots, hashes, and exact blockers into a small evidence bundle. Report unavailable routes and unproven tool/modality behavior rather than silently substituting another model.

Load `skill_view(name='model-fit-preflight', file_path='references/model-strengths.md')` when comparing GLM 5.3 Flash, DeepSeek V4.1 Flash 1017, GPT 5.6 Luna, Gemini 4 Hydrogen, Grok 4.6, Muse Ember, or current OpenCode free routes. The reference separates capability evidence, route evidence, cost evidence, identity evidence, and task recommendations; it does not authorize a provider or replace live route probes.

## Selecting a model for a live agent (incumbent defense)

"Which model should run `<agent>`?" is not a greenfield pick: an incumbent already has live turn history, and a challenger must beat it on the measured field before it is a candidate at all.

1. **Prove the evidence source is live before ranking anything.** Read the mtime and last exit status of the benchmark and eval artifacts. A quality gate whose history file ends in a perfect score can have been dead for days: a scheduled eval that fails at config load records an empty score with a non-zero exit, and the stale green rows above it still read as current. Re-probe the routes yourself rather than trusting stored JSON whose harness may no longer exist on the host.
2. **Carry the incumbent's own reliability, not just its quality.** Count real failures in the live turn log (`provider:500`, deadline refusals, deflections) and its median turn time. A 2%-error, sub-4s-median incumbent is a high bar; state it as the number to beat.
3. **Run the cheap gates before any full pipeline bench**, in this order: entitlement/quota (`402` or budget body) → latency and tool-call emission on the exact wire shape → thinking-leak ratio → cost from real token counts → full pipeline bench. A candidate that fails a cheap gate is disqualified without spending a bench on it.
4. **Disqualify on the field that matters, not the average.** An empty-final-answer rate, a multi-fold latency regression, or a route whose cache accounting moves under a byte-identical request disqualifies a model even when its answered-count ties the incumbent.
5. **Answer as keep-or-replace**, with ranked alternatives and the specific disqualifier for each, per-turn cost computed from measured tokens × the live price table, and what would change the answer. Name any engine/version mismatch between the bench harness and production as a stated limitation — it caps how far the numbers can be trusted.

Cheap gate probe: `scripts/route-tool-probe.py` — tool-call emission, latency, and reasoning-leak ratio for a candidate route in one command.

## Route guide

| Work | Default route | Boundary |
|---|---|---|
| Mechanical, deterministic, small R0–R2 | Direct Hermes tools | Read back the artifact; do not delegate solely to avoid parent editing. |
| Eligible non-sensitive substantive candidate work | Authenticated Grok Build CLI `grok-4.6` after fresh proof | Broad implementation, research, UI, testing, and advisory review; candidate-only; parent owns gates and acceptance. |
| Coordination, integration, correctness-sensitive fallback | Luna/native Hermes route | Preserve the same contract; do not silently change the face. |
| Typed/schema-bound, broader R0–R2, or explicitly bounded sanitized R3 candidate | Terra when explicitly fit and proven under a state owner | Terra never receives protected payloads or replaces independent verification. |
| R3 data classification or protected handling | Approved Sonnet-class route | Classify before protected ingress; stop if unavailable. |
| Independent read-only verification | Exact Sol or named independent human route | Candidate-pinned, fresh, read-only, separate lineage. |
| Elevated structure/design/arbitration | Opus only on a named trigger or owner request | Not the everyday face or default worker. |

## Stop conditions

STOP on unknown or conflicting route identity, protected-data route failure, missing substantive proof, unsupported model/API mode, insufficient context, changed risk/data class, missing verifier, ambiguous authority, or an economics-only argument for lowering a required floor.

## Verification checklist

- [ ] Live model/provider/API mode and session override recorded without secrets.
- [ ] Risk, data class, workspace, authority, and verifier recorded.
- [ ] Exact route probe returned complete usable output.
- [ ] Subscription, Routera, and native routes were not conflated.
- [ ] Recommendation does not silently switch the owner-facing session.
- [ ] Candidate, acceptance, verification, and effect authority remain separate.
- [ ] Exact result and blockers are reported.

## On-demand references

| Need | Load |
|---|---|
| Grok/Luna/Terra/Sol task economics | `skill_view(name='model-fit-preflight', file_path='references/grok46-task-economics.md')` |
| Routera catalog verification | `skill_view(name='model-fit-preflight', file_path='references/routera-catalog-audit.md')` |
| route and provider diagnostics | `skill_view(name='hermes-model-routing', file_path='references/substantive-route-probe-gates.md')` |
| independent-verifier recovery | `skill_view(name='model-fit-preflight', file_path='references/verifier-failure-and-boundary-probes.md')` |
| evaluating models for a public support agent: gate order, reject signatures, advisory shape | `skill_view(name='model-fit-preflight', file_path='references/nyx-hermes-model-benchmarking.md')` |

# Model strengths and task fit

Use this reference to choose a candidate route, not to accept a candidate. Model names, public benchmarks, free listings, and local aliases are evidence leads only; verify the exact provider/model/API route before work.

## Decision rules

1. Start with the task shape: implementation, hard reasoning, multimodal input, repeated bounded execution, coordination, or independent review.
2. Prefer the cheapest route that has passed the task-shaped quality floor. Do not lower data-class, security, authority, or verifier requirements for cost.
3. Treat “free” as route-specific. Distinguish official free tier, promotional credit, user-pays access, free relay, and paid inference.
4. Use the exact model ID returned by the target provider. Similar family names are not interchangeable.
5. Measure accepted-result economics: provider cost, latency, tool success, retries, deterministic-gate failures, rework, and escaped defects.
6. Keep the owner-facing coordinator separate from candidate workers and independent verifiers.

## Model cards

### GLM 5.3 Flash — broad implementation default

Best fit:

- ordinary backend/API scaffolding, CRUD, validation, adapters, tests, and refactors;
- ordinary React/HTML/CSS implementation and responsive/accessibility passes;
- broad coding, debugging, research, and multimodal codebase inspection;
- high-volume work where low list pricing and 1M context matter.

Known evidence from the model research: native multimodal input, 1M context, and vendor-reported coding/agent results. Listed pricing was $0.15/M input, $0.03/M cached input, and $0.50/M output.

Do not infer that a free GLM route is stable from a search result. Current candidate free routes include OrcaRouter `z-ai/glm-5.3-flash-free`, UnoRouter `glm-5.3-flash:free`, and Puter `z-ai/glm-5.3-flash`; probe the exact route and privacy terms before use.

### DeepSeek V4.1 Flash 1017 — difficult reasoning and visual/debug specialist

Best fit:

- hard backend logic, authentication/session bugs, transactions, queues, retries, and concurrency;
- long-context debugging and cross-file state reasoning;
- screenshot-driven UI review, browser/visual-agent work, and rendered-candidate comparison;
- separately pinned read-only review when the implementation lineage is different.

Known evidence from the model research: native vision, tool calls, 1M context, up to 384K output, and strong vendor-reported coding/agent/visual results. Direct pricing was listed as $0.30/M input and $1.20/M output at peak, half-rate off-peak.

The exact OpenCode free route `opencode/deepseek-v4.1-flash-free` was locally verified: catalog presence, a real completion, exact marker, session export model identity, `providerID: opencode`, and `cost: 0`. That proves bounded free inference, not unlimited quota, privacy suitability, full tool behavior, or production reliability.

### GPT 5.6 Luna — coordinator and integrator

Best fit:

- owner-facing Hermes coordination;
- integration, requirement reconciliation, tool orchestration, structured outputs, and acceptance-ledger reporting;
- same-contract fallback when an approved worker route is unavailable.

Do not conflate ChatGPT Free or Codex Free access with a free reusable Luna API entitlement. A third-party free Luna relay is a separate route and may have different data-use terms.

### Gemini 4 Hydrogen — multimodal specialist

Best fit:

- audio/video/PDF/document-heavy work;
- large screenshot collections and multimodal product research;
- Google-grounded tasks when the grounding route is authorized;
- multimodal code/debug tasks where ordinary text/image input is insufficient.

Do not use Hydrogen for routine JSX/CSS, CRUD, or ordinary text/tool traffic when GLM or DeepSeek clears the gate. Free-tier usage is quota-limited and may have product-improvement data terms.

### Grok 4.6 — premium long-horizon worker

Best fit:

- difficult long-running interactive coding;
- ambiguous product/design exploration;
- cross-repository architecture and broad current-web/product research;
- hard first-pass implementation after cheaper routes fail task-shaped gates.

Do not use Grok as the default repetitive worker, Hermes coordinator, acceptance authority, or independent verifier of its own work. Confirm whether the route is xAI API, Grok Build, a subscription, or an unofficial relay; these are not interchangeable.

### Muse Ember — high-throughput bounded execution

Best fit:

- repeated tool calls, extraction, triage, routing, classification, and document processing;
- component/file inventories and small bounded coding subtasks;
- large collections of short or repetitive tasks.

Escalate hard single-shot coding, knowledge-heavy questions, and difficult visual coding to GLM, DeepSeek, Hydrogen, or Grok according to task shape. Do not assume a free Ember relay has the official Meta data policy.

## OpenCode free-route capability cards

Treat these as declared capability and policy metadata, not acceptance evidence. Refresh the exact OpenCode catalog and probe the route before use; only the DeepSeek free route has a completed local smoke in this reference.

- **Beam Free** — text-only sparse MoE reasoning route; reported tool calling, structured output, open weights, roughly 1M context, and large output. Fit long-context coding and tool-heavy work. OpenCode describes no training use but safety retention; verify regional and quota limits.
- **Big Pickle** — text-only stealth reasoning route with tools and structured output, roughly 200K context. Fit planning, codebase reading, and documentation. Identity is undisclosed; free-period data may improve the model. Sandbox Git and treat community quality reports as advisory.
- **Flint 40B Free** — text-only open-weight MoE coding route with reasoning, tools, and structured output, roughly 262K context. Fit bounded implementation and refactors. OpenCode reports free-period improvement use and 30-day retention.
- **Hy4 Flash Free** — Tencent-associated text/image reasoning route with tools and structured output, roughly 1M context. Fit visual UI/debug work and large documents. OpenCode describes zero retention/no training, but the free tier is client-bound and temporary.
- **Iceman Free** — text-only stealth reasoning route with tools, roughly 262K context. Identity is unknown; Microsoft MAI/MAI-Thinking-1 is only an unconfirmed hypothesis because self-report and tokenizer matches are non-unique. Free-period data is retained and used for improvement, so do not route protected data.
- **MiMo-V2.6-Flash Free** — Xiaomi-associated multimodal route accepting text, image, audio, and video metadata, with reasoning and tools. Fit multimodal coding and automation. Structured output and reliability require direct probes; do not infer them from modality support.
- **Nemotron 3.5 Lightning Free** — NVIDIA text-only reasoning/tool route with structured-output metadata, open weights, and roughly 262K context/output limits. Fit large-output agent tasks. Treat NVIDIA free-endpoint logging and improvement terms as a data boundary.
- **Nemotron 3.5 Super VL Free** — NVIDIA vision-language reasoning route accepting text and images on OpenCode, with tools and roughly 1M context. Fit screenshot/UI and image-grounded debugging. Do not assume the lab's video capability or structured output is exposed by this route.
- **Seaglass Alpha Free** — text-only stealth reasoning/tool route with roughly 1M context and large output. Fit public-repository mapping and long-context planning only; identity is undisclosed and free-period data is retained and used to improve the model.
- **Tidepool Alpha Free** — text-only stealth reasoning/tool route with roughly 1M context and large output. Fit public/synthetic long-context experiments; identity is undisclosed and free-period data is retained and used to improve the model.

## Task routing

- **Ordinary website backend:** GLM builder on a proven route; DeepSeek for hard logic and read-only review.
- **Free-first website backend:** OpenCode + `opencode/deepseek-v4.1-flash-free`; use only public/synthetic context until route privacy is verified.
- **Ordinary UI implementation:** GLM first; DeepSeek for rendered visual review or browser interaction reasoning.
- **Multimedia/document UI:** Hydrogen first for interpretation, then GLM or DeepSeek for implementation.
- **Long-running ambiguous architecture:** Grok candidate worker only when explicitly selected and route-proven.
- **Owner-facing coordination/integration:** Luna/Hermes; do not silently replace the current face.
- **Repeated bounded work:** Muse Ember when its exact route is economical and data-appropriate.

## Required route proof

A model catalog entry or config value is insufficient. Record:

- exact client and provider;
- exact model ID;
- API mode and endpoint shape;
- entitlement or free-tier status;
- data-retention/training terms;
- a bounded completion with a positive marker;
- tool/vision evidence when the task requires those capabilities;
- observed cost, quota, latency, and stop reason.

For R3/R4 work, keep candidate generation, parent gates, independent verification, Hermes acceptance, and owner effect authority separate.

## OpenCode/free visual benchmark recipe

Use this compact evidence shape for a disposable browser benchmark:

```text
benchmark-root/
  prompt.txt
  <exact-model-id>/
    route-probe.jsonl
    route-probe.stderr
    route-probe.status
    run.jsonl
    run.stderr
    run.status
    index.html
    chrome.stderr
    dom.html
    screenshot.png
```

Run route probes before builds, and make each probe print a positive marker. Launch independent routes with separate output files and explicit per-route exit statuses; avoid a single `set -e` wrapper that aborts the batch when one model returns an error. A route can pass the probe and still fail the task-shaped build, tool contract, performance bar, or privacy boundary.

For browser candidates, use one prompt and one `file://` headless-Chrome command shape across routes. Record HTML/JavaScript parse results, screenshot byte count and hash, DOM/fallback state, browser stderr, and a screenshot review. Validate interaction claims from both source/runtime evidence and visible rendered behavior; a visible button is not proof that its event path works, and a source token is not proof that the user sees the intended scene.

Report results in four separate lanes:

- **Capability:** what the artifact actually did, including visual quality and runtime performance.
- **Route/entitlement:** whether the exact client/model route was currently usable and free under the observed request.
- **Identity/privacy:** what is known about the underlying model and what data may safely cross the route.
- **Acceptance:** which deterministic and independent rendered-runtime gates passed for the exact artifact.

Treat HTTP `400`/unavailable responses as exact route blockers, not evidence that a similarly named route works. Keep successful artifacts and failed probes in the evidence bundle so the comparison remains reproducible.

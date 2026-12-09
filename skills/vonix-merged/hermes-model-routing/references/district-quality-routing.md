# District quality-first routing

Use this reference when designing or diagramming persistent project/business agents such as Minecraft, Tectonic, or Vonix Ops.

## Semantic model

- **Oro is a durable global identity/control plane**, not a single model.
- **A district is a durable business/domain identity** containing skills, repository state, ADRs, evals, decisions, and evidence.
- **A model is a temporary execution engine** selected per task. Never draw Luna, Grok, Opus, or any worker as owning or controlling a district.
- Workers produce candidates. Evidence gates accept them. Human authority remains separate for R4/external effects.

A valid architecture diagram must explicitly show Oro's model routes; leaving Oro's model unspecified while labeling district workers creates false ownership semantics.

## Mandatory task envelope

Classify before dispatch:

1. district/domain;
2. data class;
3. R0–R4 risk (unknown = at least R3);
4. task class (research, strategy, architecture, coding, debugging, bulk work, UI/vision, operations, security, billing/control plane, review);
5. C0–C4 complexity;
6. breadth (single, batch, large tasklist, multi-day);
7. context size;
8. modality;
9. explicit quality floor and deterministic gates;
10. verifier independence;
11. expected credits, multiplier, caching, retries, and latency;
12. effect authority.

## Selection rule

**Choose the cheapest route already proven to clear the quality floor.** When no district-specific eval exists, start with the stronger allowed model, establish the quality ceiling, then challenge cheaper routes on the same pinned cases. Cost optimization follows evidence; it never substitutes for it.

Typical work-shape routing:

- Grok 4.5/GrokBuild: broad, parallel, large fast R1/R2 tasklists and implementation.
- Luna: high-volume work and bounded correctness/control-plane implementation with deterministic tests; never district ownership.
- Terra: schema-bound balanced implementation.
- Sonnet 5: high-quality agentic coordination and complex brownfield work where the data route is approved.
- Sonnet 4.6: approved sensitive/mid-tier state route where policy requires it.
- Opus 4.8: hardest current enterprise architecture, coding, vision, and C4 candidates.
- Fable 5: benchmark ceiling above Opus 4.8, but not an active route until provider availability, data handling, economics, and district-specific gains are proven.
- Mythos 5: restricted Project Glasswing route, not general routing.
- Sol: independent read-only R3/R4 verification only.

## Diagram quality gate

Before delivery, visually verify:

- Oro's face/state/advisor/verifier model roles are named;
- no arrow implies a worker model owns a district;
- the district-versus-model distinction is stated in text, not color alone;
- font size and contrast survive full-page rendering;
- dense classifier content is readable without clipping or overlap;
- unknown provider multipliers are labeled unknown;
- source dates and advisory-versus-enforced status are visible.

If the diagram is dense, provide both an editable HTML/Markdown source and a full-resolution PNG; do not compress semantics into tiny unreadable labels.

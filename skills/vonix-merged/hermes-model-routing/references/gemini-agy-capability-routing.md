# Gemini and agy capability-routing notes

Reviewed: 2026-08-20 UTC

Use this reference when selecting Gemini through the local `agy` CLI for non-sensitive candidate work, multimodal analysis, or image/asset generation. These observations are route evidence, not a silent default-routing change.

## Evidence split

Keep four facts separate:

1. **Catalog visibility:** `agy models` lists the requested selector.
2. **Text-route usability:** a bounded, no-tool probe returns complete output for the exact selector.
3. **Image/asset-path usability:** the actual `agy` workflow accepts an image/asset request for the selected model and produces a real artifact.
4. **Quality fit:** a pinned golden-task benchmark shows the model clears the task's quality floor.

A model-list entry or successful text probe does not prove image generation. A CLI success message does not prove artifact acceptance; read back file type, dimensions, size, and visual content.

## Observed local agy inventory

The live CLI exposed these Gemini selectors:

- `gemini-3.1-pro-high`, `gemini-3.1-pro-low`
- `gemini-3.5-flash-high`, `gemini-3.5-flash-medium`, `gemini-3.5-flash-low`
- `gemini-3.6-flash-high`, `gemini-3.6-flash-medium`, `gemini-3.6-flash-low`
- `gemini-3.7-flash-high`, `gemini-3.7-flash-medium`, `gemini-3.7-flash-low`

Bounded exact-selector smoke probes returned complete sentinel output for 3.1 Pro High, 3.5 Flash Low, 3.6 Flash Medium, and 3.7 Flash Medium. Treat this as route-usability evidence only.

A real logo PNG was generated through `agy` with `gemini-3.7-flash-high` and independently read back as a valid 1024×1024 RGB PNG. This proves the combined local `agy` image workflow for that route at that time; it does not prove every Gemini selector or every provider API natively emits images.

## Capability-fit guidance

- **Gemini 3.1 Pro High:** difficult reasoning, long-context research, large-repository synthesis, multimodal architecture, and complex planning. Prefer when depth and context integration dominate latency.
- **Gemini 3.7 Flash High:** general Gemini asset/visual lane through `agy`, screenshot-to-UI, design adherence, coding agents, and reliable multi-step candidate workflows.
- **Gemini 3.7 Flash Medium/Low:** fast iteration, triage, drafts, extraction, and latency-sensitive analysis; challenge on hard architecture before promotion.
- **Gemini 3.6 Flash Medium:** routine coding, knowledge work, and multimodal volume work where token efficiency matters.
- **Gemini 3.5 Flash Low/Medium:** high-throughput summaries, formatting, labels, simple transforms, and test scaffolds; not the default for complex reasoning.

The wrapper's high/medium/low suffixes are observed selectors. Do not claim their exact latency/quality mapping without a local benchmark; vendor documentation establishes tunable thinking levels, not necessarily the wrapper's alias semantics.

## Image/asset workflow

1. Pin the exact model selector, prompt, reference inputs, output path, and forbidden elements.
2. Run `agy` with the reference image added as a workspace directory when visual continuity matters.
3. Require the agent to create the actual asset, not merely return a prompt or prose claim.
4. Verify the output path independently with file type, dimensions, byte size, and a visual inspection.
5. Keep the generated asset separate from production publication or deployment; those effects need their own authority.
6. For brand assets, request both a detailed master and a simplified small-size variant when scalability matters.

## Guardrails

Gemini/agy is a candidate-worker and asset lane, not an acceptance authority. Keep the Hermes face/orchestrator and independent verifier roles unchanged. Do not send protected data to an unapproved route. Do not make Gemini the default worker from catalog visibility or one successful artifact; use a pinned golden-task matrix covering code repair, long-context reasoning, screenshot-to-UI, asset generation, tool loops, structured output, citation quality, and regression tests.

## Primary sources

- https://deepmind.google/models/model-cards/gemini-3-1-pro/
- https://deepmind.google/models/model-cards/gemini-3-5-flash/
- https://deepmind.google/models/model-cards/gemini-3-6-flash/
- https://deepmind.google/models/model-cards/gemini-3-7-flash/
- https://ai.google.dev/gemini-api/docs/latest-model
- https://ai.google.dev/gemini-api/docs/image-generation

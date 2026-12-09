# Gemini model-fit reference

Use this as a starting recommendation, not acceptance evidence. The authoritative local check is `agy models`; the authoritative quality check is a pinned golden-task benchmark.

## Observed local selectors

- `gemini-3.1-pro-high`, `gemini-3.1-pro-low`
- `gemini-3.5-flash-high`, `gemini-3.5-flash-medium`, `gemini-3.5-flash-low`
- `gemini-3.6-flash-high`, `gemini-3.6-flash-medium`, `gemini-3.6-flash-low`
- `gemini-3.7-flash-high`, `gemini-3.7-flash-medium`, `gemini-3.7-flash-low`

The exact local catalog must be re-read before each substantive run.

## Starting fit map

| Selector family | Starting fit |
|---|---|
| Gemini 3.1 Pro High | difficult reasoning, long-context research, large-repository synthesis, multimodal architecture, complex planning |
| Gemini 3.7 Flash High | asset/visual work through AGY, screenshot-to-UI, design adherence, coding agents, reliable multi-step candidate workflows |
| Gemini 3.7 Flash Medium/Low | fast iteration, triage, drafts, extraction, latency-sensitive analysis |
| Gemini 3.6 Flash Medium | routine coding, knowledge work, and multimodal volume work where token efficiency matters |
| Gemini 3.5 Flash Low/Medium | high-throughput summaries, formatting, labels, simple transforms, and test scaffolds |

The suffixes are observed AGY selectors. Do not claim their exact latency/quality mapping without a local benchmark.

## Local route evidence

Exact no-tool sentinel probes passed for Gemini 3.1 Pro High, 3.5 Flash Low, 3.6 Flash Medium, and 3.7 Flash Medium on 2026-08-20 UTC. A real 1024×1024 RGB PNG was generated through AGY with Gemini 3.7 Flash High and independently read back. These facts prove route/artifact usability for those runs, not universal quality or native image output for every selector.

## Promotion benchmark

Before making Gemini a default worker, benchmark at least: code repair, long-context reasoning, screenshot-to-UI, image/asset generation, tool loop completion, structured JSON, citation quality, and regression tests. Count rework and failed gates, not just prose quality.

## Sources

- https://deepmind.google/models/model-cards/gemini-3-1-pro/
- https://deepmind.google/models/model-cards/gemini-3-5-flash/
- https://deepmind.google/models/model-cards/gemini-3-6-flash/
- https://deepmind.google/models/model-cards/gemini-3-7-flash/
- https://ai.google.dev/gemini-api/docs/latest-model

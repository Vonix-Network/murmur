# External memory provider benchmarking notes

Use when comparing Hermes native memory/session behavior against an external memory provider such as OpenViking, Honcho, Mem0, Supermemory, etc.

## Goal

Measure whether an external provider reduces uncached prompt/input tokens or improves retrieval without degrading answer quality. Compare against a native-Hermes baseline using the same model, prompts, toolsets, and task corpus.

## Safe benchmark shape

1. **Do not mutate the live profile.** Create isolated `HERMES_HOME` benchmark homes or Hermes profiles for each condition.
   - Native baseline: copied config/model credentials, provider disabled, representative built-in memories present.
   - Provider run: copied config/model credentials, external provider enabled, minimal built-in memory, provider preloaded with the same target facts/docs.
2. **Keep model variables fixed.** Same provider/model, same prompt text, same toolsets, same `--max-turns` where possible.
3. **Use normal Hermes usage accounting as the source of truth.** Read `state.db.sessions` after each run for `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `api_call_count`, `tool_call_count`, and session IDs.
4. **Score retrieval quality separately from final prose.** For each task, define expected facts/evidence before running and mark: all present, partial, wrong/stale, or hallucinated.
5. **Prefer artifacted runs.** Save prompt list, profile paths, session IDs, raw outputs, usage rows, and scoring rubric under a benchmark directory so later agents can rerun or audit.

## OpenViking-specific cautions

- Hermes has a built-in OpenViking memory provider plugin, but the OpenViking server/package may carry dependencies that conflict with Hermes' pinned runtime dependencies. Prefer installing/running the OpenViking server in a **separate venv** and pointing Hermes at it with `OPENVIKING_ENDPOINT`, rather than installing OpenViking into Hermes' main venv.
- If a package install briefly touches the Hermes venv, immediately verify and repair with `python -m pip check`; restore pinned packages when needed before continuing.
- For local test servers, configure a disposable OpenViking workspace and tenant/account/user values. Avoid indexing secrets or live operational data until retrieval/deletion behavior has been validated.
- OpenViking recall injects provider context into the prompt; lower token usage is not guaranteed. The benchmark must compare measured token accounting, not marketing claims.

## Minimal report format

```text
Verdict: pass / mixed / fail
Native: input, output, cache_read, cache_write, api_calls
Provider: input, output, cache_read, cache_write, api_calls
Delta: fresh input %, total billed-ish %, cache ratio
Retrieval quality: expected facts found / missing / wrong
Output quality: same / better / worse, with examples
Recommendation: enable / sandbox only / reject for now
Artifacts: paths + session IDs
```

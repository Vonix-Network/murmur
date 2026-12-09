# OpenViking memory-provider benchmarking pattern

Use when evaluating whether an external Hermes memory provider actually reduces token cost versus built-in Hermes memory/session_search.

## Method

1. Use isolated `HERMES_HOME` directories for each profile under a disposable benchmark directory.
   - Native profile: copied model config + current `memories/MEMORY.md` and `USER.md`; `memory.provider` disabled.
   - Provider profile: copied model config, minimal built-in memory, provider enabled and seeded with the same facts.
2. Keep model/provider/toolsets constant.
3. Run identical one-shot prompts with unique `--source bench-...` tags.
4. Read `state.db.sessions` for each source and compare:
   - `input_tokens`
   - `output_tokens`
   - `cache_read_tokens`
   - `cache_write_tokens`
   - `api_call_count`
   - `tool_call_count`
5. Score output quality by expected facts, including aliases; do not rely only on exact-string matching.
6. Compare both cold-start totals and warm-turn recurring cost. Warm-turn fresh input is often the real optimization signal.
7. Also run `hermes prompt-size --json` per profile to detect fixed prompt/tool-schema overhead.

## Findings from the Vonix/Hermes OpenViking benchmark

Benchmark: 5 regular Vonix/Hermes recall tasks: FTBAE update workflow, live-player safety, Astro deploy, Discord embed route, Cobble-J caveat.

Results:

| Profile | Quality | Input tokens sum | Warm avg fresh input | API calls | Tool calls |
|---|---:|---:|---:|---:|---:|
| Native Hermes memory | 24/26 | 19,028 | ~117 | 5 | 0 |
| OpenViking provider | 26/26 | 36,433 | ~3,297 | 6 | 1 |

Interpretation:

- OpenViking recall quality was slightly better on compact operational facts.
- Token usage was worse for this use case because automatic provider recall injected ~3.3k fresh input on warm turns, while native Hermes memory remained prompt-cached and required ~100 fresh input tokens.
- External memory providers can reduce fixed built-in memory size but still lose on total cost if recall injections are large or uncached.
- For compact, always-used, high-signal facts, prefer native Hermes memory or skills. Use OpenViking-style providers for large docs, resource stores, codebase knowledge, and shared context where search scope is too large for built-in memory.

## Setup pitfall

For OpenViking experiments, do not casually install `openviking` into Hermes' main venv. In the benchmark it pulled dependencies that conflicted with Hermes' pinned requirements. Prefer a separate venv for the OpenViking server and point Hermes at the local endpoint. If main venv is accidentally changed, run `python -m pip check` and restore Hermes-pinned dependencies before continuing.

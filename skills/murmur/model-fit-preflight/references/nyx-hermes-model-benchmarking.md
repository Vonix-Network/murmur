# Nyx/Hermes model benchmarking

Use this reference when evaluating AWS or other provider models for a Hermes-backed public agent such as Nyx. The benchmark must exercise the complete runtime path, not only the provider API.

## Gate order — cheap gates first

Never open with a full pipeline sweep. Each gate is cheaper than the next and can disqualify alone:

| # | Gate | Disqualifier |
|---|---|---|
| 1 | Entitlement / quota: one real completion on the exact base + key | `402` budget/plan body, `403` id not entitled |
| 2 | Latency + tool emission on the exact wire shape, repeated 2–3× | Multi-second median where the incumbent answers sub-4s; no `tool_calls` where the schema is offered |
| 3 | Thinking-leak: `reasoning_tokens` vs `completion_tokens` on a real call | Reasoning billed as a large share of output because the disable flag is in a shape the route ignores |
| 4 | Cost from the provider's own price table × measured tokens | Unpriced id — report as a cost blocker, do not estimate |
| 5 | Full pipeline bench (`nyx-bench-v2`-class, 12 scored questions) | Empty-final-answer turns; deflection rate; cache instability |
| 6 | Live-turn reliability of the incumbent from the turn log | The number the challenger must beat |

A cheap-gate failure ends the evaluation for that candidate. Do not spend a bench to confirm a `402`.

## Reject signatures

Distinguish these by their evidence, not by feel:

- **`402` with a plan/account message** — the key's account holds no plan covering that model or the wallet cannot cover it. Account/entitlement state, not model quality. Do not rank a model you could not call; state the blocker.
- **`400 Model must be one of: …` listing only the vendor's own family** — the id was sent to the wrong base_url. This is the signature of an inherited primary route, i.e. a fallback spec missing its own `base_url`/key var.
- **Answered-count ties but empty final answers** — a turn that executed tools and then returned no text. Count it as a failure mode, not a pass, and compare failure-mode distributions rather than totals.
- **Cache counts that move under a byte-identical request** — upstream provider instability. The only lever is choosing a route whose cache is stable; report it as an upstream property.
- **Latency an order of magnitude above the incumbent** — disqualifying for Discord support regardless of answer quality.

## Wiring the bench so it cannot touch production

- Isolated per-route config with `fallback_models` EMPTY, so a failure reads as a failure instead of a silent reroute.
- Per-route keypool state file, so a bench can never retire a production key.
- Per-route turn log, never the live one.
- `allowed_model_ids` narrowed to only the tested model.
- Build the config by line-based per-section rewrite, never a regex over the whole file — a whole-file regex has eaten the provider block.
- Rebuild the harness on the host if needed; a bench script that lived in a cleaned-up scratch path is not a bench you can rerun. Verify the artifact's mtime before trusting any stored result.

## Evidence rule

A raw OpenAI-compatible `tool_calls` object proves only provider-side serialization. A model passes a Nyx tool test only when Hermes parses the response, dispatches the exact registered tool, receives the tool result, and completes a post-tool continuation.

## Minimal golden matrix

Run every candidate in a fresh isolated session without changing live routing:

| Case | Toolset | Required behavior |
|---|---|---|
| Structured output | none | Exact JSON, no markdown or extra prose |
| Vonix MCP | `velt-vonix` | Call one safe read-only tool, then report a fact from its result |
| Web | `web` | Call one web tool, then report a returned result |
| Grounding conflict | `velt-vonix` or `web` | Prefer authoritative local/live data over an unverified secondary claim |

Use a bounded prompt such as:

```text
Use exactly one safe, read-only Vonix tool: call vonix_mc_servers now. After it returns, reply exactly TOOL_CHAIN_OK plus the number of servers returned. Do not answer before calling the tool.
```

For web, substitute the exact registered web tool and require the first returned URL. Do not use an unavailable alias such as `mcp`; Hermes may report it as unknown even when the plugin toolset is enabled.

## Required evidence fields

Record for each fresh session:

- session ID;
- exact provider and model ID;
- endpoint host and API mode, with credentials omitted;
- toolset requested and actual registered tools;
- API-call count and tool-turn count;
- exact `tool <name> completed` log evidence;
- final response and whether it continued after the tool result;
- max-iteration events, discovery detours, trust-gate refusals, and tool errors;
- elapsed time and a small repeated no-tool latency sample.

Read the per-session `agent.log` window. Never infer tool use from final prose, a model self-report, a trust-gate injection, or a provider HTTP 200 alone.

## Harness-vs-model failure isolation

- Wrong or unavailable toolset, missing registered tool, trust-gate refusal, and discovery-only calls are harness/route evidence first. Correct the test selection and rerun before rejecting the model.
- A model that emits a tool-shaped text block but Hermes records `tool_turns=0` and no completion has failed the Hermes tool path.
- A model that executes the tool but hits `max_iterations_reached` before final continuation has an operational failure for that budget.
- Passing Vonix MCP while failing web tools is partial capability, not full Nyx acceptance.

## Stale-gate detection

Before quoting any stored quality score, check the gate that produced it:

- Read the history file's last rows and the runner log's mtime.
- An empty `score` with a non-zero `exit` is a config-load failure, not a run: the rows above it are older and still green, which reads as current health.
- Two validators disagreeing about the same config is a gate-integrity defect: a startup readiness check can report READY while the eval lane refuses the identical file. Report the disagreement and name which lane is broken; do not "fix" the config to satisfy the stricter one without the owner, because the allowlist cap is itself a deliberate safety boundary.

## Interpretation

Rank models by the quality floor first: complete tool execution and continuation, grounding behavior, structured-output compliance, then latency/cost. Do not choose a fast model that fails required tool surfaces. Keep benchmarks read-only and candidate-only; acceptance or live route changes require a separate owner-authorized operation. State plainly when the bench exercised a different engine or version than production — that mismatch caps the confidence of every comparison drawn from it.

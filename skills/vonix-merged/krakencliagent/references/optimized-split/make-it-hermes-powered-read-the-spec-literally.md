# "Make it Hermes-powered" — read the spec literally

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

When the operator says **"Hermes-powered" / "run as Hermes itself" / "self memory management from Hermes"**, the answer is the **full `hermes -z` subprocess pattern** (see "Brain runs as Hermes itself" section above), NOT a host-side bridge that injects MEMORY.md entries into a raw-SDK prompt.

The half-measure (host reads/writes MEMORY.md around an SDK call) was rejected this session as exactly that — a half-measure. Operator's literal ask was for the brain to BE a Hermes agent, with native `memory`, `session_search`, `skills`, `web_search` at decision time. Anything less is "an LLM in a script that has a memory file" — different category.

**Decision rubric for ambiguous "Hermes-powered" requests:**

| Operator phrasing | What they mean | Right shape |
|---|---|---|
| "Hermes-powered self memory" | Brain reads/writes its own MEMORY.md | Bridge pattern OK (host-side read+write around SDK call) |
| "run as Hermes itself" / "actual Hermes agent" / "self memory management FROM Hermes" | Brain IS a Hermes agent invocation | `hermes -z` subprocess with `--skills` + toolset, profile via env |
| "make this an agent not just a script" | Same as above | Same |
| Unsure | Ask which level | Don't ship the half-measure and hope |

The strangler-fig instinct (preserve `OpusEngine.decide()`, just sidecar memory) is the right *engineering* call but the wrong *product* call when the operator wants the architectural step-change. **Match the operator's level of ambition — the smaller refactor is correct only if they explicitly opt into it.**

Implementation reference: `agent/hermes_brain.py` is the canonical adapter — strict-JSON prompt, multi-strategy parser (fenced ```json``` → balanced-brace scan → raw load), subprocess timeout cap, `--yolo --ignore-rules`, `HERMES_PROFILE` env propagation. Returns the same `(decision_input, usage)` tuple shape as `OpusEngine.decide()` so risk + execution + memory machinery is provider-blind. `BRAIN_PROVIDER=hermes|sdk` env flag at the call site is the hot-swap rollback.

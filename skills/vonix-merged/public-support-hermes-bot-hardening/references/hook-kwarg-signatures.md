# Hermes plugin hook kwargs — the signatures the gateway actually uses

**Silent no-op class of bug**: plugin hooks that accept the wrong kwarg name are called successfully by the gateway, bind their positional/default value to the wrong parameter, and return `None`. Every reply passes the scrubber untouched. Verified on VeltSupport 2026-07-07 — for hours, every model reply skipped the output scrubber because the hook accepted `response=` and the gateway calls with `response_text=`.

Verify these against `/usr/local/lib/hermes-agent/agent/turn_finalizer.py` and `agent/tool_executor.py` before writing the handler — docs don't specify these consistently.

## Actual invocation signatures (verified in source, Hermes 0.18.0)

### `transform_llm_output` — `agent/turn_finalizer.py:346`

```python
_invoke_hook(
    "transform_llm_output",
    response_text=final_response,   # ← NOT response=
    session_id=agent.session_id or "",
    model=agent.model,
    platform=getattr(agent, "platform", None) or "",
)
```

**Correct handler signature:**
```python
def _on_transform_llm_output(
    response_text: str = "",
    response: str = "",       # keep for forward/backward compat
    session_id: str = "",
    model: Any = None,
    platform: Any = None,
    **_: Any,
) -> Optional[str]:
    text = response_text or response
    ...
```

### `pre_tool_call` — `agent/tool_executor.py:344-373`

```python
get_pre_tool_call_block_message(
    tool_name=...,
    args=...,
    session_id=...,
    task_id=...,           # optional
    tool_call_id=...,      # optional
    turn_id=...,           # optional
    api_request_id=...,    # optional
)
```

**Correct handler signature:** `def _on_pre_tool_call(tool_name="", args=None, session_id="", **_)`

### `pre_gateway_dispatch` — `gateway/run.py:8687`

```python
_invoke_hook(
    "pre_gateway_dispatch",
    event=event,           # MessageEvent
    gateway=self,
    session_store=self.session_store,
)
```

**Correct handler signature:** `def _on_pre_gateway_dispatch(event=None, gateway=None, session_store=None, **_)`

Return `{"action": "skip", "reason": "..."}` to drop, `{"action": "rewrite", "text": "..."}` to substitute, or `None` to allow.

### `pre_llm_call` — fires once per turn before the tool-calling loop

Return `{"context": str}` and it will be prepended to the user message that turn. Useful for per-turn identity reinforcement in long threads that survive the session reset.

## Regression guard pattern (always include in `_verify.py`)

The guard has two parts. Skipping either lets the silent-no-op bug ship:

```python
import inspect

# Part 1: signature check — does the hook accept the gateway's kwarg?
sig = inspect.signature(hook)
params = list(sig.parameters.keys())
assert (
    "response_text" in params
    or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
), f"hook signature does not accept 'response_text': {params!r}"

# Part 2: behavioral check — call it with the ACTUAL kwarg the gateway uses
result = hook(response_text="known-forbidden-string")
assert isinstance(result, str) and result, "hook did not replace a known-leak string"
```

Applying only Part 1 catches the signature bug at deploy time. Adding Part 2 catches the case where the hook exists but a copy-paste in the function body still references the wrong variable name.

## Diagnostic: "the scrubber didn't run"

When you see a leak that should have been caught:

1. Grep `gateway.log` near the send timestamp for `REPLACING LLM output`. If MISSING, hook did not fire.
2. Grep `logs/output-guard.log` (or wherever the plugin logs its refusals). Also missing = hook did not fire.
3. Reproduce the exact leak string against the hook using the gateway's kwarg name (`response_text=` for `transform_llm_output`, not `response=`). If it now blocks, you had a signature mismatch. If it still passes, the forbidden term is missing from the blocklist.

Never test hooks with `hook(response=...)`. That's how the bug happens — it passes the manual test and fails in production.

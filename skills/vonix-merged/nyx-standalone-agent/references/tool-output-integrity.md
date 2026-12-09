# Tool output integrity: never slice serialized JSON

**The failure mode:** a tool result is bounded with `text[:N]`. If the text is
JSON, the cut lands mid-structure, the model receives unparseable output, and it
tells the player its searches found **"no readable results"**. That reads exactly
like a knowledge gap, so it gets misdiagnosed as missing content for as long as
nobody reads the raw tool payload.

**Measured, not hypothetical.** `vonix_wiki_search("linggango luck")` returned
**exactly 8000 bytes** ending in `..."total":` and raised:

```
JSONDecodeError: Expecting value: line 1 column 8001 (char 8000)
```

The SAME call with the cap lifted was **8005 bytes and parsed cleanly with 10
results**. Two characters over the limit destroyed the entire payload.

## It can exist in more than one layer

Two independent slices did this at once, so fixing one changed nothing visible:

1. `nyx/mcp.py::build_runner` — `text[:max_bytes]` (8000 **bytes**)
2. `nyx/pipeline.py::_tool_loop` — `out[:max_chars]`
   (`agent.max_tool_result_chars`, 2500 **chars**)

When a bound looks wrong, grep for EVERY slice on the tool path before
concluding you fixed it:

```bash
grep -rn 'max_bytes\|max_chars\|max_tool_result' nyx/ | grep -v test
```

## The rule

Never slice a serialized structure. **Drop whole result ROWS and disclose it:**

```python
def bound_json(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return text[:max_chars]   # not JSON: nothing structural to lose
    ...                            # keep whole `data.results` rows that fit
```

Keep `data`, not `text`, truth: `nyx/style.py::bound_json` and
`nyx/mcp.py::_truncate_json_safely` both do this. Removing rows without telling
the model is its own bug — it then writes a confident answer from a partial set.

The envelope must carry:

- `truncated: true`
- `results_total` — the real count
- `results_returned`
- a `note` saying **"narrow the query for more"**, so the model refines its search
  instead of concluding nothing exists

Non-JSON input (a refusal line, a raw error) still takes a plain slice — there is
no structure to preserve and the old behaviour is harmless there.

## Test it with the real payload, plus a negative control

The regression test must assert the OLD behaviour was broken, or it proves
nothing. `tests/test_tool_output_integrity.py` does both:

```python
out = _truncate_json_safely(envelope(30, 400), 8000)
json.loads(out)                      # must parse
assert len(out) <= 8000
assert json.loads(out)["data"]["truncated"] is True

old = json.dumps(envelope(30, 400))[:8000]
try:
    json.loads(old); assert False, "expected the old slice to be invalid"
except json.JSONDecodeError:
    pass                             # proves the test is real
```

Also cover hostile shapes — bare list, dict with no `results`, huge scalar, empty
dict, oversized single row — because each takes a different branch and any one of
them falling through ships broken JSON to the model.

## Localising it in the wild

Compare the default runner against an uncapped one. Same tool, same args:

```python
runner     = mcp.build_runner(client)                      # capped
big_runner = mcp.build_runner(client, max_bytes=10_000_000)  # not capped
```

If the capped call fails `json.loads` at exactly the cap and the uncapped call
parses with results, the cap is the cause — with the byte count as evidence.

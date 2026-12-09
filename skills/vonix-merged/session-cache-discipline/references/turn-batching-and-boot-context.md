# Turn batching and single-call boot context

Why a task that "reads a few files" feels slow, and how to collapse it to one turn.

## The cost model

Every tool call is a new API round-trip that re-sends the **whole** conversation: system
prompt, tool schemas, skill payloads, and all prior turns. Disk reads are effectively free;
turns are not.

Measured on a warmed Discord session (deepseek-v4.1-flash, ~97% prompt-cache hit):

| Quantity | Value |
|---|---|
| Reading 4 small records from disk | 0.03 s, ~5.5K tokens of content |
| Provider latency per turn | ~7.3 s |
| Prompt re-sent per turn | ~36K input tokens |
| 4 separate reads vs 1 batched read | **~22 s and ~108K input tokens saved** |

The saving is turn latency and cache-write pressure, not a cold-prompt penalty — a 97%
cache hit still re-sends the prompt, it just bills the prefix cheaper. This is why other
platforms feel like they "load everything fast": they make one call.

## Measuring it on any session

The runtime logs one line per API call. Aggregate it rather than guessing:

```bash
grep -a "API call #" ~/.hermes/profiles/<profile>/logs/agent.log \
  | grep -a "<session_id>" \
  | grep -o "in=[0-9]* out=[0-9]*.*latency=[0-9.]*s cache=[0-9]*/[0-9]*"
```

`in=` growth between consecutive calls is the per-turn re-send; `latency=` is provider time;
`cache=` gives the hit ratio. Compare summed `latency=` against summed `tool … completed (Ns)`
to separate provider time from tool time — on typical sessions tool time is a small fraction.

`hermes prompt-size` gives the resident side: system prompt bytes, tool-schema bytes, and the
per-skill index cost. Use it before optimizing skills; use the API-call log before optimizing
turns.

## The framed-payload pattern

When a workflow mandates opening several named records every time (a boot/continuity
checklist), do not encode it as N reads. Ship one script that emits all of them in a single
framed payload:

- one `--- BEGIN <name> sha256:<16> <bytes>B ---` … `--- END <name> ---` block per record, so
the consumer can prove completeness and detect drift without a second call;
- `--list` mode emitting sizes and digests only, for cheap change detection;
- `--only <substr>` and `--extra` to widen or narrow without editing the script;
- **exit 1 when any mandated record is missing**, so a partial load cannot be mistaken for a
  complete one;
- deterministic output (identical digest across two runs), so it can be diffed against a prior
  boot instead of being re-read.

Load only that script's path in the always-on guidance, never the record bodies.
An instance of this pattern lives at
`~/.hermes/profiles/oro/work/coordination/system/boot-context.py` with its operating notes in
the `hermes-operator-stack` skill under `references/single-call-boot-context.md`.

## Pitfalls

- **Batching reads but serializing on dependencies that do not exist.** Independent artifacts
go in ONE assistant turn; only serialize when a later call genuinely needs an earlier result.
- **Reporting byte reduction as the win.** Static byte savings are a proxy; the user-visible
  cost is turns and provider latency. Measure both or state which one you measured.
- **Validating a multi-record loader on a passing run only.** Prove the fail-closed path (run it
  from a directory where a record is absent and confirm exit 1) before trusting the complete
  path.

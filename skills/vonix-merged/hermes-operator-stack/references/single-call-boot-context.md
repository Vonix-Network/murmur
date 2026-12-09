# Single-call Oro boot context

Load the four mandated coordination records in **one** tool call instead of four
sequential per-file reads. The records are small; the cost is not reading them,
it is the extra agent turns.

## Measured cost of the four-read loop (Oro)

The turn-cost model, the log lines to measure it on any session, and the general
framed-payload script pattern live in `session-cache-discipline` under
`references/turn-batching-and-boot-context.md`. Headline numbers for this case:

- Disk read of all four: **0.03 s**, ~21.5 KB total (~5.5K tokens).
- Each extra tool turn re-sends the whole prompt: ~7 s provider latency and
  ~36K input tokens per turn on a warmed session.
- Four separate reads vs one batched read: **~22 s and ~108K input tokens**, on a
  session already at ~97% prompt-cache hit — the saving is turn latency and
  cache-write pressure, not a cold-prompt penalty.

## Use

```bash
cd /home/vibegonex/.hermes/profiles/oro/work/coordination/system
./boot-context.py --list          # sizes + digests + stale-path audit, no bodies
./boot-context.py                 # all four records, framed BEGIN/END + digest
./boot-context.py --only .yaml    # the three registries, skip HANDOFF.md
./boot-context.py --extra         # + specialist registry, older handoffs, route discipline
```

Exits **1** if any mandated record is missing, so a partial boot cannot be
mistaken for a complete one. Output is deterministic (identical digest across
runs) and safe to diff against a prior boot.

## Stale cited-path audit

Records reconstructed on a previous host keep `/home/pargon/...` and
`/root/.hermes/...` pointers that parse fine and send the reader to directories
that do not exist. `--list` counts them per file; full mode adds
`STALE_CITED_PATHS=<n>` to each BEGIN header.

The detector must test the **prefix root itself** (`Path('/home/pargon').exists()`),
not a walk up to the nearest existing ancestor: `/home/pargon` walks up to `/home`,
so every stale path silently passes and the audit reports zero. Any
"does this path exist" check must stop at the root it actually depends on.
Validate an audit by forcing the failure case (run it where a record is absent and
confirm it reports and exits non-zero) before trusting a passing run.

A stale path is a finding to report, never a rewrite to perform. These are
material continuity records; relocating their contents is a separate
owner-authorized candidate with its own pin and review.

<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 1: probe the agent live BEFORE writing anything

Find the agent's real retrieval path and call it. Do not infer quality from the fact
that a wiki or table exists. Two stores usually exist:

- a **markdown wiki** loaded at startup into the model's context (needs a restart to refresh);
- a **database** reached through an internal tool/MCP layer (queried live, no restart).

Write a small signed/authenticated probe that calls the real tool endpoints and prints
`ok / n / pack / live` per query. Run it once to get a **BEFORE baseline** and save it.
The baseline is the deliverable's justification. Typical real findings:

- **Missing YAML frontmatter** in stored article bodies. If the retrieval layer derives
  pack/tenant from frontmatter, every such row returns `pack: None, live: None` and the
  agent cannot attribute results at all. Check the parser (`_packOf()`-style helpers), then
  count rows with and without frontmatter per pack. One pack can be 1/557 while others are fine.
- **Stale inventory caches** keyed to a modpack version. Diff the cache against the actual
  source folder and report matched/missing/stale counts.
- **Stale prose facts** in FAQ rows (loader version, RAM, mod counts) — quote the wrong value
  in the report; it is the proof.

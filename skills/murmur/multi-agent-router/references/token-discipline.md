<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Token discipline

- Load the compact delegation skill first.
- Load only the selected provider reference and any risk/routing skill actually required.
- Prefer one warm/resumed worker over many cold micro-calls on the same repo and pin.
- Keep stable repo context in `AGENTS.md`/`CLAUDE.md`; put changing task details in `.workflow/` briefs.
- Summarize large outputs rather than replaying them into the main context.

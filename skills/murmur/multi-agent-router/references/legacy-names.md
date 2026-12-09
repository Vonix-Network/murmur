<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Legacy names

`delegation-prompt-engineering`, `delegating-to-cli-coding-agents`, and provider skills remain discoverable for compatibility. They point to this layer; ordinary dispatch should load this umbrella plus one selected reference instead of loading the historical full runbook.

### Claude Code reference

Load this only when invoking Claude Code. The common worker contract remains in `agent-delegation`; risk and model choice remain in the canonical skills.

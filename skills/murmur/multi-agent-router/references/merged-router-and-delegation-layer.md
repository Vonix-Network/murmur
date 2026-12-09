<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Merged router and delegation layer

The intent-classification router above covers routing between specialized sub-agents; the sections below cover how a task is actually handed to a worker once a route is chosen. Install as `zeroclaw skills install multi-agent-router`.

### Agent Delegation

> **Worker-route recommendations are not guaranteed to be optimal.** Treat the Grok/Terra/Sol/Luna assignments below as defaults. Select the smallest capable live route after checking task fit, risk/data class, capability, cost/quota, independence, and owner direction; do not force a named route when evidence disproves it.

<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Context Passing

When handing off to a sub-agent, include:

```
### Routed Task
**Original request:** [user's message, verbatim]
**Classified intent:** [intent category]
**Target agent:** [agent name]
**Routing reason:** [1 sentence explaining why this agent was chosen]
**Context:** [any files, URLs, or additional data]
**Previous step output:** [output from the prior agent in a multi-step chain, or "N/A" for single-step tasks]
**Constraints:** [any user-specified requirements or preferences the user explicitly stated]
```

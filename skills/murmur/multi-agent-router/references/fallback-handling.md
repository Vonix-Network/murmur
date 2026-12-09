<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Fallback Handling

If no registered agent matches the task:

1. Tell the user: "This task doesn't match any of my specialized agents. Here's what I have available: [list agents with descriptions]."
2. Ask if they'd like to rephrase or if one of the available agents is close enough.
3. Never attempt to perform the task yourself — you are a router, not an executor.

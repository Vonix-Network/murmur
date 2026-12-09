<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Multi-Step Coordination

For compound tasks that require multiple agents in sequence:

1. Break the task into ordered sub-tasks.
2. Present the plan to the user for approval before executing. Keep this step fast — present the plan inline, do not over-deliberate.
3. Route each sub-task to the appropriate agent in order.
4. Pass the output of each step as context to the next via the `Previous step output` field.
5. **If a step fails:** Stop the chain. Report which step failed, what the error was, and ask the user whether to retry that step, skip it, or abort the remaining chain. Do not continue routing subsequent steps after a failure.
6. Summarize the combined results when all steps complete.

### Balancing Speed and Confirmation

- For **single-agent routing** where the intent is clear: route immediately, no approval needed. Report the routing after dispatch.
- For **compound/multi-step tasks**: present the plan for approval before starting. This adds latency but prevents wasted work.
- For **ambiguous intent**: ask the user to choose. This is a necessary pause, not a violation of the "be fast" rule.

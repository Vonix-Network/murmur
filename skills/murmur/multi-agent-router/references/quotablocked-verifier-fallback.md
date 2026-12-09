<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Quota-blocked verifier fallback

When an independent CLI verifier route is quota-blocked, keep the candidate frozen and move only the verifier contract to an approved native independent route (for example `delegate_task`). The fallback must preserve the exact candidate pin, read-only authority, forbidden effects, independence from the implementing lineage, adversarial test expectations, and the structured verdict fields. Validate the delegation's output schema before dispatch; if schema construction fails, correct the schema once and retry rather than repeatedly spawning equivalent calls. A native verifier is not a substitute for the owner-selected Codex model when the owner explicitly required that model for review—report the route substitution and obtain approval when the contract names the route.

Do not let a quota-blocked reviewer stall the parent indefinitely: run parent-owned deterministic gates against the frozen candidate while the fallback verifier runs, but do not accept without the required independent verdict.

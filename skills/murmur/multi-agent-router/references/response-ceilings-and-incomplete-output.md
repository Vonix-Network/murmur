<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Response ceilings and incomplete output

- Inspect outbound `max_tokens`, `max_completion_tokens` and reasoning controls before attributing truncation to the provider. Record both requested settings and actual finish/stop reason and usage.
- Treat `length`/`max_tokens`, empty content or reasoning-only content as incomplete, even with HTTP200 and substantial billed output. Preserve the failure metadata; never promote an empty report to a review. Do not expose internal reasoning as a substitute final answer.
- When the owner requests the full original assignment without a client budget, omit optional output limits and leave reasoning settings unchanged. Native Anthropic Messages requires `max_tokens`; use the currently verified model ceiling when consistent with owner authority and disclose the protocol requirement. Do not hard-code a past model's maximum or suggest that provider limits disappeared.
- Do not quietly switch to a shorter brief, fewer images, smaller source scope or low-reasoning mode to make a retry finish. Preserve the original scope unless the owner approves a changed task; record a successor scope when narrowing is genuinely appropriate.

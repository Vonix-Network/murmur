# Brain prompt minimalism (operator directive)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

The brain's `fresh_ctx` ships only what's needed for the decision. Rules:

1. Need to decide buy/sell/hold/size? Ship it. Otherwise drop it.
2. Already in another shape elsewhere in the payload? Pick ONE channel.
3. Audit/debug IDs (`request_id`, tracing UUIDs) → cron logs, NEVER the prompt.

`_catalysts` is the canonical synthesis dispatcher (news+macro+onchain pre-condensed). `_news_fallback` only fires when `_catalysts` is absent or empty — never both. Measured impact when catalysts present: ~62% smaller fresh_ctx, ~826 tokens saved per tick.

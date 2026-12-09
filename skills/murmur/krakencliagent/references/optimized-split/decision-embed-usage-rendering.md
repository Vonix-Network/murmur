# Decision-embed usage rendering

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

`notify_decision()` accepts `usage=` in BOTH shapes:
- Anthropic-native: `{input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens}`
- Planner-normalized: `{tokens_in, tokens_out, cache_read, cache_create, usd_spent}`

USD computed on-the-fly from `LLM_PRICE_*` envs when not supplied. Any future `notify_*` accepting `usage=` MUST handle both shapes.

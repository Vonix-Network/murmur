# MCP rate-limit identity for public Hermes bots

## Failure mode (VeltSupport)

Venary MCP rate-limits by `req.body.discord_user_id`, else by request IP.
Public Hermes gateway sits on loopback, so **missing discord_user_id → every
user shares one IP bucket**. Smoke tests and parallel Discord users burn
the shared hour limit; real players then see `rate_limited` on every
`vonix_*` call and fall through to ticket deflection / empty answers.

Hermes gateway `session_id` values look like `20260709_065856_eb48ba0b`
(no Discord snowflake). Sniffing only the session_id string finds nothing.

## Fix (vonix-minecraft plugin)

Resolve identity in order:

1. kwargs: `user_id` / `discord_user_id` / `sender_id` (if framework passes them)
2. snowflake segments in `session_id` (`:`-split, 17–20 digit)
3. read-only `state.db` lookup: `SELECT user_id FROM sessions WHERE id = ?`
4. fallback: `session:<session_id>` pseudo-key so each Discord conversation
   gets its own bucket even without a snowflake

Always attach the resolved id on every MCP POST body as `discord_user_id`.

## CRITICAL call-site pitfall (verified 2026-07-09)

```python
# BROKEN — TypeError: got multiple values for argument 'session_id'
# when Hermes tool registry passes session_id inside **kwargs
duid = _sniff_discord_user_id(kwargs.get("session_id"), **kwargs)

# CORRECT — session_id is already in kwargs; pass kwargs once
def _sniff_discord_user_id(session_id=None, **kwargs):
    if session_id is None:
        session_id = kwargs.get("session_id")
    ...

duid = _sniff_discord_user_id(**kwargs)
```

Symptom in production: every `vonix_*` tool dies instantly with
`[TOOL_ERROR] Tool execution failed: TypeError: _sniff_discord_user_id() got
multiple values for argument 'session_id'`. Bot falls through to browser
research (and may hit Playwright JS OOM) or empty answers.

Regression guard (add to `bin/_verify.py` or a tiny plugin smoke):

```python
# must NOT raise TypeError
_sniff_discord_user_id(**{"session_id": "onlysession"})
_sniff_discord_user_id(**{"session_id": "s", "user_id": "123456789012345678"})
handler = _make_handler("vonix_wiki_search")  # with _call mocked
handler({"q": "x"}, session_id="onlysession")
```

## Operator knobs

- `velt_mcp_config.rate_limit_per_user_per_hour` — support bots often need
  300–500 (tool-heavy multi-call turns), not 30.
- Restart Venary after changing the limit (limiters are built once at boot).

## Verify

```text
# After a multi-tool Discord turn, audit should show distinct keys, not all "ip:..."
# tool calls for user A must not rate-limit user B
# agent.log must NOT contain: multiple values for argument 'session_id'
```

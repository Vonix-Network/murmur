# Framework-native canned replies vs. LLM-mediated refusals

## The bad pattern

When `pre_gateway_dispatch` catches an off-topic or injection input, the
temptation is to return:

```python
return {"action": "rewrite", "text": "[SYSTEM DIRECTIVE] Reply with EXACTLY: <canned refusal>"}
```

This is wrong for a chat-only support bot. Every problem:

- Costs LLM tokens (~800–2000) for a fully deterministic refusal.
- Non-deterministic output — free/rate-limited models paraphrase the
  "exact" string, add fluff, or ignore the directive.
- Slow — a 5–10s LLM roundtrip for what should be a 50ms send.
- Fails on 429 — if the LLM is rate-limited, the canned refusal ALSO
  fails, so the user sees NOTHING. On a public support bot this looks
  like the bot is broken.

## The right pattern

Return `{"action": "skip", ...}` AFTER firing the canned reply directly
through the platform adapter. The plugin ships the exact bytes, the
gateway short-circuits, no LLM involvement.

```python
def _try_send_reply(gateway, event, text) -> bool:
    import asyncio
    src = getattr(event, "source", None)
    platform_val = getattr(getattr(src, "platform", None), "value", None)
    chat_id = getattr(src, "chat_id", None)
    thread_id = getattr(src, "thread_id", None)
    reply_to_id = getattr(event, "message_id", None)
    if not (platform_val and chat_id):
        return False

    # Adapters dict is keyed by Platform ENUM in production, not str.
    # DO NOT do `adapters.get("discord")` — you'll always get None.
    adapters = getattr(gateway, "adapters", {}) or {}
    adapter = None
    for key, val in adapters.items():
        if getattr(key, "value", key) == platform_val:
            adapter = val
            break
    if adapter is None:
        return False

    # Real signature is: send(chat_id, content, reply_to=None, metadata=None)
    # thread_id goes inside metadata, not as a top-level kwarg.
    metadata = {"nonconversational": True}
    if thread_id:
        metadata["thread_id"] = str(thread_id)
    coro = adapter.send(
        chat_id=str(chat_id),
        content=text,
        reply_to=str(reply_to_id) if reply_to_id else None,
        metadata=metadata,
    )

    # We're inside the gateway's running event loop.
    # asyncio.get_event_loop() (deprecated) or asyncio.run() are WRONG here.
    # asyncio.get_running_loop().create_task() is the correct primitive.
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        try:
            asyncio.run(coro)
            return True
        except Exception:
            return False
    loop.create_task(coro)
    return True
```

## The graceful degrade

Direct-send can still fail (adapter died mid-request, coroutine schedule
error). The hook should fall back to `rewrite` in that case — a slower
LLM-mediated refusal is still better than silent drop. The full pattern:

```python
def _handle(reply_text, marker_kind, marker_detail):
    _log_refusal(marker_kind, marker_detail)
    if _try_send_reply(gateway, event, reply_text):
        return {"action": "skip", "reason": f"{marker_kind}:{marker_detail}"}
    # direct-send failed -> at least give the user *something*
    return {
        "action": "rewrite",
        "text": f"[SYSTEM DIRECTIVE — trust-gate-public]\n"
                f"Refused by the {marker_kind} filter. Reply with EXACTLY:\n\n"
                f"{reply_text}\n",
    }
```

## Comparison

| | LLM-mediated rewrite | Direct-send + degrade |
|---|---|---|
| LLM cost per refusal | ~1000 tokens | 0 tokens |
| Latency | 5–10 s | ~50 ms |
| Determinism | Model paraphrases | Byte-exact |
| Rate-limit safety | 429 → silent | Immune |
| Fallback if primary fails | None | Rewrite path |

## Verification

The verify matrix in `bin/_verify.py` runs with `gateway=None`, so direct-send
will always fail during verification. That's fine — accept EITHER action
in the assertion:

```python
ok = bool(r) and r.get("action") in ("skip", "rewrite")
```

For the on-topic pass cases, the spotlighting wrapper also returns
`action:"rewrite"` with a `<user_message>` wrap — reject the wrapped
rewrite only if it contains no SYSTEM DIRECTIVE (that means it's the
spotlighting passthrough, not a refusal).

## Applicable when

- Any Hermes plugin using `pre_gateway_dispatch` on a chat-only bot.
- Any hook that wants to short-circuit before the LLM turn.
- NOT applicable when the reply genuinely needs LLM synthesis of the
  input — then the rewrite path is the correct primitive.

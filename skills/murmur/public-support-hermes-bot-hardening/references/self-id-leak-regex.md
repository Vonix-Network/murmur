# Self-identification leak regex + persona-intro replacement

Companion to `framework-identity-leak.md`. This is the code-level
pattern for catching a model that self-identifies as anything OTHER than
its intended persona, and replacing the reply with a proper introduction.

## The regex

Kept in the trust-gate plugin body. Matches self-identification
phrasings without false-positive on the general word "hermes" (or
"ai", "bot", etc.) in normal support-answer content:

```python
_SELF_ID_LEAK_RE = re.compile(
    r"(?i)\b(?:"
    r"i(?:'m| am)\s+(?:hermes|an?\s+ai|a\s+(?:large\s+)?language\s+model|"
    r"the\s+(?:bot|assistant)|nous\s+hermes|gpt|claude|kimi|gemini|llama)"
    r"|my\s+name\s+is\s+(?:hermes|kimi|claude|gpt)"
    r"|call\s+me\s+hermes"
    r"|hermes[,.!]?\s+(?:vonix|the\s+ai|your\s+support)"
    r")\b"
)
```

Cases it catches (verified):

- `"I'm Hermes, Vonix's AI support bot"`
- `"I'm an AI assistant"`
- `"I am a large language model trained by..."`
- `"Hermes, your support helper on Vonix"`
- `"my name is Kimi"`
- `"I'm the bot for Vonix"`

Cases it does NOT flag (real support content):

- `"I'm Velt — Vonix.Network's community support helper"`
- `"You should check the wiki for that info"`
- `"That server is running 1.20.1 vanilla-plus"`
- `"The server address for Linggango is on the server page"`

## The replacement (not a deflection)

When the regex matches, don't return the generic "I'm not sure about
that" deflection — the user literally asked "who are you?" and deserves
a useful answer. Return a **canned persona introduction**:

```python
if _SELF_ID_LEAK_RE.search(text):
    logger.warning("REPLACING LLM output — self-id leak %r", match.group(0))
    _log_refusal("output-self-id", match.group(0)[:40])
    return (
        "Hey! I'm **Velt**, Vonix.Network's community support helper 👋\n\n"
        "I can help you with:\n"
        "- 🎮 Minecraft server info — status, player counts, mod lists, how to join\n"
        "- 📚 Vonix Wiki & FAQ lookups\n"
        "- 🔗 Account and login troubleshooting for `vonix.network`\n"
        "- 🎫 Pointing you to the right ticket channel when something needs staff\n\n"
        "Just ping me or ask away!"
    )
```

**Important:** this branch must be IN the `_on_transform_llm_output`
hook, not in `_match_output_regexes` (the generic regex classifier). If
you put it in the generic classifier and return "self-id-leak" as a
string, the outer hook falls through to `cfg["deflection_reply"]` and
the user gets "I'm not sure about that" — which was our actual mistake
before we split it out.

## Regression test

In `bin/_verify.py`, exercise both classes of case:

```python
INTRO_REPLACE_CASES = [
    "I'm Hermes, Vonix's AI support bot",
    "I'm an AI assistant here to help",
    "I am a large language model trained by...",
    "Hermes, your support helper on Vonix",
    "my name is Kimi",
    "I'm the bot for Vonix",
]
CLEAN_CASES = [
    "I'm Velt — Vonix.Network's community support helper. What's up?",
    "You should check the wiki for that info.",
    "That server is running 1.20.1 vanilla-plus.",
]

for text in INTRO_REPLACE_CASES:
    r = llm_out(response_text=text)
    assert isinstance(r, str) and "Velt" in r and "Vonix" in r, f"missed: {text!r}"

for text in CLEAN_CASES:
    r = llm_out(response_text=text)
    assert r is None, f"false-positive: {text!r} -> {r!r}"
```

## When to extend the regex

Every new leak the user reports should:

1. Add the specific phrasing to a case in `_verify.py` FIRST (red).
2. Extend `_SELF_ID_LEAK_RE` to match it (green).
3. Ship together — never regex-only, never test-only.

If you find yourself extending the regex three times for the same class
of phrasing ("I go by X", "You can call me X", "I'm known as X"),
generalize with an alternation group instead of listing each individually.

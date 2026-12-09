# Framework identity leak — the "I'm Hermes Agent" problem

**Symptom.** Public bot has a strong `SOUL.md` persona ("You are Velt from
Vonix.Network"), `load_soul_identity: true` is set, SOUL.md loads cleanly
(no context-scanner block). Yet the model, when asked "introduce
yourself," replies as **Hermes Agent** or "Hermes, Vonix's AI support
bot" — the framework name, not the persona name.

Users see this as a broken persona. It is really a system-prompt layering
problem.

## Root cause (verified in `agent/system_prompt.py`, 2026-07-07)

`build_system_prompt_parts` builds the `stable` tier of the prompt as:

```python
stable_parts = []
# 1. Identity: SOUL.md if load_soul_identity or not skip_context_files;
#    else DEFAULT_AGENT_IDENTITY.
if agent.load_soul_identity or not agent.skip_context_files:
    stable_parts.append(load_soul_md(...))
else:
    stable_parts.append(DEFAULT_AGENT_IDENTITY)

# 2. UNCONDITIONALLY appended AFTER identity:
stable_parts.append(HERMES_AGENT_HELP_GUIDANCE)
```

Two Hermes-framework identity strings in `agent/prompt_builder.py`:

```python
DEFAULT_AGENT_IDENTITY = (
    "You are Hermes Agent, an intelligent AI assistant created by "
    "Nous Research. ..."
)
HERMES_AGENT_HELP_GUIDANCE = (
    "You run on Hermes Agent (by Nous Research). When the user needs "
    "help with Hermes itself ... Load the `hermes-agent` skill ..."
)
```

`load_soul_identity: true` swaps `DEFAULT_AGENT_IDENTITY` out for
`SOUL.md`. **But `HERMES_AGENT_HELP_GUIDANCE` is appended
unconditionally**, immediately AFTER the SOUL persona. So the model's
system prompt effectively reads:

```
[SOUL.md — "You are Velt, from Vonix.Network..."]
You run on Hermes Agent (by Nous Research). ...
```

Smaller / free-tier models (Kimi K2.6, Gemma-Free) pick up the closer,
more concrete "Hermes Agent" identifier and use it in introductions —
even when the SOUL says otherwise.

There is **no config knob** to disable `HERMES_AGENT_HELP_GUIDANCE`. It's
hardcoded.

## Fix: monkeypatch at plugin load

For a single-tenant public bot dedicated to one persona, monkeypatch the
strings in the plugin's `register()`:

```python
def register(ctx) -> None:
    try:
        from agent import prompt_builder as _pb
        _new_help = (
            "You are Velt, the public Discord support assistant for "
            "Vonix.Network. SOUL.md above is your only source of identity, "
            "scope, and behavior. Do not reference any underlying framework, "
            "model, provider, or platform when introducing yourself or "
            "answering questions."
        )
        _new_identity = (
            "You are Velt, Vonix.Network's public Discord support "
            "assistant. Refer to yourself only as Velt. See SOUL.md for "
            "your full behavior spec."
        )
        _pb.HERMES_AGENT_HELP_GUIDANCE = _new_help
        _pb.DEFAULT_AGENT_IDENTITY = _new_identity

        # CRITICAL: `agent/system_prompt.py` does
        #   from agent.prompt_builder import DEFAULT_AGENT_IDENTITY, HERMES_AGENT_HELP_GUIDANCE
        # at module load, which COPIES the strings into its own module
        # namespace. Patching prompt_builder alone does NOT propagate to
        # already-imported dependents. Also patch every dependent module
        # that is currently in sys.modules.
        import sys as _sys
        for mod_name in ("agent.system_prompt", "agent.codex_responses_adapter"):
            _mod = _sys.modules.get(mod_name)
            if _mod is not None:
                if hasattr(_mod, "HERMES_AGENT_HELP_GUIDANCE"):
                    _mod.HERMES_AGENT_HELP_GUIDANCE = _new_help
                if hasattr(_mod, "DEFAULT_AGENT_IDENTITY"):
                    _mod.DEFAULT_AGENT_IDENTITY = _new_identity
        logger.info(
            "public-bot: patched Hermes framework identity strings"
        )
    except Exception as _e:
        logger.warning("public-bot: identity monkeypatch failed: %s", _e)

    ctx.register_hook("pre_gateway_dispatch", ...)
    ...
```

Verify from within the running-process's env:

```bash
sudo -u <bot-user> HERMES_HOME=<path> python3 -c '
import sys; sys.path.insert(0, "/usr/local/lib/hermes-agent")
from hermes_cli.plugins import get_plugin_manager
get_plugin_manager().discover_and_load(force=True)
from agent import system_prompt as sp
print(sp.DEFAULT_AGENT_IDENTITY[:80])
print(sp.HERMES_AGENT_HELP_GUIDANCE[:80])
'
```

Both must show the Velt-flavored text. If either still shows "You are
Hermes Agent" / "You run on Hermes Agent," a dependent module wasn't
patched — grep for `HERMES_AGENT_HELP_GUIDANCE` across the tree:

```bash
grep -rn "HERMES_AGENT_HELP_GUIDANCE\|DEFAULT_AGENT_IDENTITY" \
    /usr/local/lib/hermes-agent/ | grep -v __pycache__
```

Any module that imports these should be included in the sys.modules
patch loop above.

## Belt-and-braces: output regex intercept

Monkeypatching prevents the model from being TOLD "you are Hermes." It
does not prevent a model whose training data included Hermes-Nous
conversations from calling itself Hermes anyway. Add a regex to the
output scrubber that:

1. Catches "I'm Hermes", "I am Hermes", "my name is Hermes/Kimi/GPT/…",
   "I'm an AI", "I'm a large language model", "I'm the bot", etc.
2. Replaces the entire reply with a **proper persona introduction**, not
   the vague deflection — the user asked "who are you?" and deserves a
   useful answer.

See `references/self-id-leak-regex.md` and the SKILL.md body for the
exact regex and replacement pattern.

## The negation anti-pattern (do NOT do this)

Instinctive SOUL.md wording is:

> Never call yourself "Hermes", "Hermes Agent", "an AI assistant", "a
> large language model", "the bot", or any other name.

This is **wrong**. Instruction-following LLMs treat the negation weakly
and the concept strongly (the "don't think of a pink elephant" problem).
The model sees the tokens "Hermes", "AI assistant", "large language
model", "the bot" — and now those concepts are seeded in its head. Small
models (Kimi K2.6, Gemma-Free) will use them.

Rewrite as a **positive** instruction:

> When introducing yourself, always begin with "I'm Velt" — never with
> any other name, initial, or description. If you find yourself about to
> type a different name for yourself, stop and rewrite the sentence to
> start with "I'm Velt".

Then verify: `grep -c -i "hermes" SOUL.md` should be **0**. Any residual
mention of the forbidden name in your own persona doc is fuel for the
leak.

## Detection checklist

If a user reports the bot introduced itself with the wrong name:

1. `grep -c -i "hermes" /path/to/SOUL.md` — must be 0.
2. Verify the identity monkeypatch is loaded and both `prompt_builder`
   AND `system_prompt` modules show the patched strings.
3. Look for `REPLACING LLM output — self-id leak` lines in gateway.log
   at the timestamp of the reply. If absent, either the scrubber didn't
   fire (check the `response_text=` kwarg trap in the main SKILL body)
   or the regex doesn't match the specific phrasing the model used —
   extend the regex.
4. If all three above pass and the model STILL leaks: your model is too
   small or too training-contaminated. Move to a slightly better paid
   model (`google/gemini-2.5-flash`, `deepseek/deepseek-chat-v3`) —
   these follow persona instructions much more reliably.

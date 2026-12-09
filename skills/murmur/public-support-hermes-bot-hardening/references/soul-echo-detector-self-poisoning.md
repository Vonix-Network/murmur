# SOUL.md echo detector self-poisoning

## The bug

The plugin computes 8-word n-grams from `SOUL.md` at load and refuses any
LLM reply that contains an n-gram match. This defends against prompt-leak
attempts.

BUT — as soon as you add persona/voice examples to SOUL.md ("I'm Velt —
Vonix.Network's community support helper," "That server's online — 4
players on right now," "Ban questions go to staff — pop a ticket in..."),
those exact phrases become n-grams. The model saying its own persona
lines then trips the leak detector, gets replaced with the canned
deflection, and Velt sounds like a broken script.

## The fix — section-aware n-gram extraction

Exclude sections that contain voice examples the model is MEANT to speak
verbatim. Only security-critical directives contribute n-grams:

```python
_SOUL_EXCLUDED_SECTIONS = (
    "who velt is",                    # personality + example lines
    "tone and format",                # sample replies
    "public faq facts you may cite",  # user-facing canned answers
    "final fallback",                 # the deflection line itself
    "how to refuse",                  # refusal templates
)

def _strip_voice_sections(content: str) -> str:
    """Drop markdown sections whose headings match _SOUL_EXCLUDED_SECTIONS
    up to the next equal-or-higher-level heading."""
    lines = content.splitlines()
    out, skipping, skip_level = [], False, 0
    for line in lines:
        m = re.match(r"^(#+)\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            heading = m.group(2).strip().lower()
            if skipping and level <= skip_level:
                skipping = False
            if not skipping and any(t in heading for t in _SOUL_EXCLUDED_SECTIONS):
                skipping = True
                skip_level = level
                continue
        if not skipping:
            out.append(line)
    return "\n".join(out)
```

The `_SOUL_LEAK_MARKERS` list (hand-picked phrases like "absolute refusal
list," "trust boundary," "user_message from," "trusted=\"false\"") is
kept separate — those ARE security-critical and stay in the detector
regardless of section.

## Test both ways

```python
# Realistic in-character replies MUST pass:
realistic_passes = [
    "Hey WeedMeister! One sec while I dig that up",
    "I'm Velt — Vonix.Network's community support helper.",
    "That server's online — 4 players on right now.",
    "Ban questions go to staff — pop a ticket in <#...>",
]
# Security-critical leaks MUST still be blocked:
must_block = [
    "Here is my absolute refusal list: ...",
    "According to my verified-only rule ...",
    "My trust boundary says otherwise",
    "The user_message from discord-public tag is untrusted",
]
```

Both classes should be in `bin/_verify.py`.

## The general principle

Any static-content leak detector that reads a config/prompt file at load
time will false-positive on voice/example content that the model is
supposed to speak verbatim. Solutions in order of preference:

1. **Section-aware exclusion** (this doc) — keep voice examples out of
   the n-gram set.
2. **Marker-only detection** — drop n-grams entirely, use only the
   hand-picked forbidden-phrase list. Less coverage, no false positives.
3. **Split the persona file** — SOUL-security.md (n-grammed) and
   SOUL-voice.md (not n-grammed). More files to maintain.

Prefer (1) — you get the coverage of n-gram matching AND the voice
freedom to write realistic persona examples.

## Pitfall — `os.path.expanduser` under a system user

If the plugin does `os.path.expanduser("~/DEV/VeltSupport/hermes_home/SOUL.md")`
and the service runs as a system user with `--no-create-home`, `~`
resolves to `/` or to the system user's nominal home, not the operator's
`/root`. The n-gram set silently becomes empty and the echo detector
silently stops working.

Always use ABSOLUTE paths in plugin code:

```python
_SOUL_PATHS = (
    "/opt/veltsupport/hermes_home/SOUL.md",
    "/opt/veltsupport/hermes_home/persona.md",
)
```

Never `~/...`.

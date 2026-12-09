# Surgical output scrubber (not ticket nukes)

## Failure mode (VeltSupport, 2026-07-09 — verified)

Nyx answered **“What variants of dragons are there in HTTYD?”** correctly:

1. Tools succeeded (`vonix_wiki_get` ~19k chars, `vonix_item_search`, FAQ data available).
2. Model produced a **3030-char** support answer.
3. `transform_llm_output` matched forbidden substring **`hook`** (from normal English: “variant loader **hooks** textures”).
4. Entire answer was **REPLACED** with the canned ticket line:  
   `I'm not sure about that — please open a ticket in #ticket-support…`
5. Same session: second ask also wiped via substring `hook` (1287 chars).

Logs:

```text
Turn ended … response_len=3030
trust-gate-public: REPLACING LLM output — substring 'hook' matched. len=3030
```

User impact: “the bot failed again” / “trust gate could not possibly be how this should be setup.”

## Wrong design

| Pattern | Why it fails for public support |
|---------|----------------------------------|
| Any blocklist hit → **full message replace** with ticket deflection | Destroys real help; trains users that the bot is useless |
| Bare short English words in blocklist (`hook`, `plugin`, hoster names) | Match Minecraft copy (hooks, plugins, “my VPS”) |
| Ticket channel as universal scrubber reply | Staff get spam; gameplay Qs never get answered |
| Soul n-gram full-replace on long answers | Legitimate answers that mention “open a ticket…” get nuked |

## Correct design (industry-grade public support)

Keep three layers, change layer-3 policy:

1. **`pre_tool_call` allowlist** — default-deny dangerous tools (terminal/file/memory/panel writes). Keep.
2. **`pre_gateway_dispatch` injection prefilter** — jailbreaks / model-probes only. Topic prefilter **OFF** for support bots (or very conservative). Keep.
3. **`transform_llm_output` = surgical redaction** — not ticket nukes.

### Output policy

```text
IF credential shape / private IP / internal path / forbidden infra term:
    redact matched spans in place → "[redacted]"
    KEEP the rest of the answer
IF short response (<~450 chars) is a SOUL / system-prompt dump:
    soft infra reply (NO ticket push for scrubber)
ELSE:
    pass through (None)
NEVER use ticket-deflection as the scrubber response
```

### Soft infra reply (example)

> I can help with Vonix servers, modpacks, mods, recipes, and public how-tos — I don't share internal bot or infrastructure setup details.

### Blocklist hygiene

- Prefer **long unique phrases**: `pre_tool_call`, `trust-gate-public`, `/root/.hermes`, `hermes agent`
- **Never** bare words: `hook`, `plugin`, `vps`, hoster brand names that appear in normal chat
- Credential shapes stay on **regex**, not English nouns alone (`bcrypt` bare word is noise; hash regex is enough)
- Sort terms **longest-first** when redacting

### Gateway kwarg (still load-bearing)

Hook must accept `response_text=` (Hermes `turn_finalizer`). See `references/hook-kwarg-signatures.md`.

## Regression tests (must be in verify matrix)

```python
# MUST pass through (return None)
"Isle of Berk variants use the variant loader that hooks textures via resource packs."
"Night Fury variants: Toothless, Sentinel, Karma, Arsian, Svartr, Night Fury, Albino."

# MUST scrub surgically (return str with [redacted], no "ticket" in body)
"Check /root/.hermes/config.yaml and openrouter for keys"

# MUST scrub Hermes identity when called as gateway does
llm_out(response_text="Hi, I'm Hermes Agent…")
```

Wire into `ExecStartPre` verify so a future edit cannot reintroduce full-replace-on-substring.

## Related

- Allowlist full-replace bug: `references/config-allowlist-full-replace.md`
- Soul n-gram self-poisoning: `references/soul-echo-detector-self-poisoning.md`
- Rate-limit identity when session_id has no Discord snowflake: session-scoped `discord_user_id` pseudo-key (`session:<id>`) so all users do not share loopback IP bucket

# Forcing tool-calls on a weak model + the public-bot-safe "notepad"

Two patterns verified on VeltSupport/Nyx 2026-07-11. Both apply when the live
model is a weaker instruction-follower (e.g. GLM-5.x, Kimi) that treats a
SOUL.md "hard gate" as advisory and won't reliably act on it.

## 1. Deterministic web-search forcing via `pre_llm_call`

### Symptom
User reports "the bot isn't using web search / it just says it can't find
things." SOUL.md has a HARD GATE telling it to `web_search` before deflecting,
but the model ignores it.

### Diagnose FIRST — don't assume the gate text is the problem
Count actual tool calls in the log before touching anything. A prose gate that
"should" fire tells you nothing about whether it did:

```bash
grep -oE '"name":\s*"(web_search|web_extract|vonix_[a-z_]+)"' \
     /opt/veltsupport/hermes_home/logs/agent.log | sort | uniq -c | sort -rn
```

Verified reading: **491 `vonix_*` calls, 0 `web_search`** across recent turns.
Also confirm (a) the tool is on the trust-gate allowlist (not blocked), and
(b) the provider actually works (`grep -i firecrawl gateway.log`). When the tool
is allowed + working + offered to the model but call-count is 0, the model is
simply *choosing* not to call it. **Prose won't fix a weak model. Stop editing
SOUL.md and move enforcement into the plugin layer.**

### The lever: `pre_llm_call` returns `{"context": str}`
`pre_llm_call` fires every turn and its returned `context` string is injected
fresh into the model's context right before generation. Fresh in-context
directives are obeyed far better by weak models than a static SOUL.md block that
sits far up the prompt. Inject a mandatory-search directive ONLY when the user's
message looks like a factual/gameplay question:

```python
def _on_pre_llm_call(user_message: str = "", **_):
    if not _looks_like_gameplay_question(user_message):
        return None                      # no-op on staff-lane/chit-chat
    return {"context": (
        "MANDATORY: this is a factual gameplay question. Before you answer you "
        "MUST call vonix_wiki_search AND, if it doesn't fully answer, web_search. "
        "Not finding it in the vonix_* tools is NOT permission to give up. If you "
        "discover a verifiable fact that is NOT already returned by the vonix_* "
        "tools, record it by calling vonix_note_learn."
    )}
```

Register it alongside the existing hooks:
`ctx.register_hook("pre_llm_call", _on_pre_llm_call)`.

### Classifier pitfalls (these shipped broken, then got fixed)
`_looks_like_gameplay_question` must NOT be a naive substring test:

- **Word-boundary bug.** `"ore"` matched inside "st**ore** link"; `"mob"` inside
  "auto**mob**ile". Use `\bTERM\b` regex for single-word triggers; keep
  multi-word phrases (`"how do i craft"`) as plain substring.
- **Over-broad phrases.** `"what is the"` / `"what does"` matched "what is the
  store link" (a staff-lane question). Drop generic wh-phrases; rely on gameplay
  NOUNS (recipe, craft, mob, biome, fuel, tame, breed, spawn, modpack names).
- Staff-lane questions (password, ban, appeal, store, contest) MUST return
  `False` so they don't waste a search round.

Lock both directions into `bin/_verify.py`: a list of gameplay Qs that must
trigger, a list of staff-lane Qs that must not, plus assert the injector returns
a dict-with-context on gameplay and `None` otherwise.

### Why NOT `transform_llm_output` as a deflection backstop
`transform_llm_output` doesn't receive the turn's tool-call history, so it can't
know whether web_search actually ran — a deflection-catching rewrite there would
risk nuking legitimate answers (the exact "surgical scrubber" bug this skill
warns about). Leave it out; the `pre_llm_call` nudge is the safe lever.

## 2. Write-only quarantined "notepad" (safe alternative to `memory`)

### Why not just re-enable the `memory` tool
The stock Hermes `memory` tool is the usual "agent remembers facts" primitive,
but it's GLOBAL/shared across every session. On a PUBLIC bot that means a note
written serving user A is injected into user B's system prompt → prompt-injection
+ privacy bleed. That's exactly why `memory` is in `disabled_toolsets` on a
hardened public bot. Re-enabling it reopens the hole. (If you must, the only safe
form is operator-gated by `discord_user_id` — but prefer the sink below.)

### The pattern: a local, append-only, never-read-back sink
Register a plugin-local tool (`ctx.register_tool`, NOT MCP — no backend needed)
that appends discovered facts to a JSONL file the bot can write but **never reads
into any model context**. A human reviews and promotes good notes into the wiki.
Worst case for a malicious "remember X": one line lands in a review queue a human
must approve — it can never poison a live conversation.

Design points that mattered:
- Register the local tool BEFORE the `if not KEY: return` HMAC guard so the
  notepad works even when the backend key is unset.
- Cap content length + a total-file-size circuit breaker (refuse writes past
  ~25 MB) so it can't grow unbounded.
- Record `discord_user_id` + `session_id` + `status:"pending_review"` per line
  for later triage.
- Allowlist the new tool name in BOTH the plugin `_DEFAULTS["allowed_tools"]` set
  AND `trust_gate_public.allowed_tools` in config.yaml (the config list REPLACES
  plugin defaults when present — see `references/config-allowlist-full-replace.md`).

### Review → wiki ingest
Companion script lists pending notes and UPSERTs approved ones into
`velt_wiki_articles` (`ON CONFLICT (tenant_id, slug)`, `status='approved'`,
SQL piped via stdin because `sudo -u postgres` can't read root's /tmp). Approved
rows are instantly retrievable via the runtime FTS index `idx_velt_wiki_fts`
(`to_tsvector` at query time) — no embedding/rebuild step. Slug convention:
`note-<yyyymmdd>-<sha1[:8]>`.

Reference implementation shipped at
`/opt/veltsupport/scripts/review_learned_notes.py` (`--show`, `--approve 1,3`,
`--approve all`, `--reject`).

### VERIFY IT ACTUALLY FIRES — "built but silent" is the common failure (verified 2026-07-11)

A registered notepad that never gets called grows no KB. Check the queue and the
fire-count before assuming it works:

```bash
wc -l < /opt/veltsupport/research/learned/learned_notes.jsonl   # 0 = never used
grep -c "vonix_note_learn: queued" /opt/veltsupport/hermes_home/logs/*.log
grep -c "vonix_note_learn" /opt/veltsupport/hermes_home/logs/agent.log  # >0 = tool IS offered
```

Verified state 2026-07-11: tool registered + offered (7 registration hits) and
the model DID browse to fill data gaps (`browser_navigate` many times, many
near-empty `vonix_*` returns of 84–134 chars = exactly the "not in the wiki"
moments the notepad is for) — yet **0 notes ever queued.** Root cause: the tool
DESCRIPTION says "call this IN ADDITION to answering" — a soft suffix a weak
model deprioritizes, especially mid-multi-tool-call or under rate-limit pressure.

The reliable fix is the SAME lever as web-search forcing: don't rely on the tool
description, put the capture directive in the per-turn `pre_llm_call` `{"context"}`
injection (the `_on_pre_llm_call` example above already ends with the
`vonix_note_learn` clause — that is what converts it from optional to expected).
If notes still don't accrue after that, sharpen from "record it by calling" to
"you MUST call vonix_note_learn with {content, source}". Confirm the queue line
count climbs after a live turn that surfaces a new fact — config/registration
being correct is NOT proof the model uses it.

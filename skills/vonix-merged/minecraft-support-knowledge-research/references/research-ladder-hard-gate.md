# Research-ladder hard gate — making Nyx actually web-search before deflecting

Session: 2026-07-11. Operator: "Make sure it try web searches before say it cant get
a answer it doesnt appear it has been trying any research."

## What was actually wrong (verified, not guessed)

The instinct was to add KB coverage / spin up a research fleet. **Wrong first move.** The
real bug was behavioral: the bot never called `web_search` at all.

Diagnostic that pinned it:
```bash
cd /opt/veltsupport/hermes_home/logs
grep -ciE "web_search|web_extract" agent.log        # => 0  (NEVER, lifetime)
tail -2000 agent.log | grep -oiE "web_search|web_extract|vonix_[a-z_]+" | sort | uniq -c | sort -rn
#   40 vonix_wiki_search
#   25 vonix_faq_search
#   17 vonix_item_search ... (~150 vonix_* calls total)
#    0 web_search   <-- the smoking gun
```

Ruled out the non-causes:
- `web` toolset enabled + `web_search`/`web_extract` in `trust_gate_public.allowed_tools` ✓ (allowed)
- `enable_topic_prefilter: False` ✓ (not short-circuiting before the agent runs)
- Plugin load-time self-test in `gateway.log` prints `PASS allow web_search` / `PASS allow web_extract` ✓ (tool works, benign queries pass, malicious blocked)

So: tool available, allowed, working — model just never chose it. It exhausted `vonix_*`
and deflected to a ticket.

## Root cause

SOUL.md had a thorough, correct-looking "Research ladder (follow strictly)" that said
"use public web as the fallback." That's **advisory prose**. Models skip advisory
fallbacks — "I already have local tools, I'll answer/deflect from those." Writing MORE
advisory instructions would not have fixed it.

## The fix — advisory → hard gate

Inserted a blockquote gate at the top of the ladder (before step 1):

```markdown
> ⛔ HARD GATE — MANDATORY WEB SEARCH BEFORE ANY "I CAN'T FIND IT".
> For ANY gameplay / mod / modpack / item / block / recipe / biome / structure / mob /
> mechanics / lore question, you are FORBIDDEN from saying "I couldn't find", "I don't
> have that", "I'm not sure", "not in my knowledge", or pointing to a ticket as an
> *information* fallback UNLESS you have already called `web_search` (and, where a page
> URL results, `web_extract`) in THIS SAME TURN and it also came up empty. An empty or
> shallow `vonix_*` result is NOT permission to give up — it is the trigger to call
> `web_search` immediately. ... The ONLY deflections allowed without a web_search are:
> account/staff actions, bans/appeals, moderation, infra/bot-setup secrets, and unsafe
> requests (these are staff-lane, not information gaps).
>
> Self-check before every deflection: "Did I call web_search this turn?" If NO and the
> question is about gameplay/mods/mechanics → call web_search NOW instead of deflecting.
```

And guarded `<final_fallback>` with the same precondition (the model reaches for the
ticket line directly, so the ladder gate alone isn't enough — the fallback block must
also carry the "must have web_searched first" rule).

## Ownership + verify

- Edited as root → `chown veltsupport:veltsupport /opt/veltsupport/hermes_home/SOUL.md`
- `systemctl restart veltsupport.service` (log files rotate here — grab counts first)
- `systemctl is-active` → active; `grep -c "HARD GATE" SOUL.md` → 1; plugin self-test
  re-ran clean in fresh gateway.log.

## The only real proof is behavioral

Structural checks (file has the text, service is up) do NOT prove the model now behaves.
The proof is the lifetime web_search count climbing off 0 on a live query:
```bash
tail -f /opt/veltsupport/hermes_home/logs/agent.log | grep --line-buffered -iE "web_search|web_extract"
```
Provide a test battery engineered to MISS local data so it must escalate, e.g.:
1. "Crafting recipe for a Blaze Burner in Create + what fuel?"
2. "How do I tame and breed a Deadly Nadder in the HTTYD pack?"
3. "Spawn biome for Ars Nouveau's Sourceberry bush?"
4. "In Stone Block 4, how do I get my first lava for the sieve?"
5. "What does Cataclysm's Ignitor do and how do I craft it?"

If any still deflects with no search line, tighten the gate further (the bot cannot be
messaged directly by the agent — the operator drives the Discord test).

## Lesson

For any "the bot isn't doing X" complaint on a Hermes-agent-backed bot: **check the tool
CALL COUNT in the logs before editing the prompt.** If the tool is allowed+working but
called 0×, the prompt instruction is advisory and needs to become a hard gate
(prohibition + per-turn self-check), not more advisory prose. Applies to any
mandatory-tool-before-action pattern, not just web_search.

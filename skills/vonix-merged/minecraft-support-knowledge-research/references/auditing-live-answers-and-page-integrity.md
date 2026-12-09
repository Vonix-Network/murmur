# Auditing live answers, and keeping generated pages honest

Two jobs that look like one. **Auditing** is: a player (or the owner) reports an answer
and you must decide whether the corpus, the generator or the model is at fault.
**Page integrity** is: your generator produced 2,000 pages, and nothing so far proves
any of them still carries the fact it was built from.

Both are answered with the same discipline — verify each claim against the source, and
count omissions rather than eyeballing a sample.

## You often cannot read the chat surface

Discord channel history is not reachable from the agent. Do not ask the user to paste
the messages and do not guess at what was said. The engine already records it:

```bash
tail -5 /var/log/nyx/turns.jsonl | python3 -c "
import sys, json
for l in sys.stdin:
    d = json.loads(l)
    print(d['ts'], '| tools:', d.get('tools'))
    print('  Q:', (d.get('question') or '')[:150])
    print('  A:', (d.get('reply_head') or '')[:400])
"
```

`reply_head` holds the first 700 characters of every reply, and `question` the ask.
That is enough to judge tone, structure and whether a specific number appeared. It is
**not** the full reply — say so when it matters, rather than implying you read the
whole message.

Two adjacent facts the same line gives you, which decide the diagnosis before you read
a word of the answer:

- `tools` and `rounds` — a Tensura question answered with 6 rounds and 10 calls is a
  retrieval failure; the same question answered with 0 calls is a prefetch success.
- `prompt_tokens` / `cached_tokens` — p90 in the tens of thousands means the turn was a
  retry storm, not a knowledge gap.

## Verify every claim in the reply against the corpus

An answer can be wrong in three distinct ways and they need different fixes:

| symptom | real cause | fix |
|---|---|---|
| "I couldn't confirm X" where X is in the DB | the page for X lacks the fact | page/generator |
| correct facts, wrong pack named | model invention, or a persona example | prompt/persona |
| correct but unfollowable (names the step, not the gate) | generator dropped the gate field | generator |

Pull the source row and compare field by field. A quest gate, for example, is not the
quest's title or subtitle:

```sql
-- the gate lives in the task rows, not the title
select quest_title, role, item_id, count
  from velt_mc_quests
 where pack_slug='<pack>' and quest_title ilike '%<subject>%';
```

Then check the richer extraction (the JSONL behind the pages) which keeps the task's
`type` and its non-empty fields. If the reply's claim is absent from **both**, the corpus
lacks it. If it is present in the JSONL but absent from the page, the generator is at
fault — that is the common case and it is invisible from the answer alone.

## A type dispatch that enumerates known types silently drops the rest

This is the highest-yield generator bug in this class of work. A renderer written as
`if task.ability … elif task.race … elif task.item …` handles every shape the author
had seen and **renders nothing** for the ones they had not. Measured: a quest corpus
where 63 of 88 pages lost their unlock condition because the gate arrived as a
mod-specific task type carrying the requirement in a `status` field — the bot then told
players the trigger "isn't recorded" when it was recorded, just unrendered.

Rule: **dispatch generically, render the raw shape when the type is unknown.**

```python
if t.get("type", "").startswith("<mod>_"):        # a family you know exists
    st = t.get("status")
    if st:
        gates.append(f"- requires the **{words(st).title()}** {kind} state "
                     f"(gate `{t['type']}`, status `{st}`)")
    continue
# …known shapes…
else:
    # never silently drop: name the check and its payload
    gates.append(f"- requires a {t['type']} check")
```

Include the raw `type` and `status` in the page text: they are the strings a player or a
mod author will quote back, and they make the claim falsifiable.

## Never truncate a generated page with a character slice

`body[:CAP]` cuts mid-token. Measured: a gate line came back as
`requires the **Demon Lord Seed** awakening state (in-game \`t` — the requirement
destroyed by a slice, and nothing flagged it.

Assemble by **section priority** instead, so the section that carries the answer can
never be the one that is cut:

1. the answer/gate block
2. rewards or prerequisites
3. chapter / id / provenance
4. lead prose
5. the alias line

If the result still overflows, drop items 5 then 4 — never 1. A short page with its
answer present beats a longer page whose answer was sliced off.

## An alias line is built from NAMES, never prose

Feeding a subtitle (a full sentence) into the alias generator produced a ~300-character
`Also called:` line that consumed the entire page budget and pushed the gates off the
end. Alias sources are identifiers: title, chapter, class name, id. Cap the count
(≈5) and cap each entry's length, then assert the alias block is a small fraction of
the page.

## Count the omissions; do not sample

"The files exist" is not "the facts are present". After regenerating, assert the
property directly over the whole set:

```python
# every page built from a gated source must contain that gate
for q in quests_with_status_gates:
    body = read(page_for(q))
    assert q["status"].lower() in body.lower(), q["quest_id"]
```

Measured: this check went 63 missing → 0 after the fix, and the earlier
"looks fine in a sample" reading had been wrong for two thirds of the pages. Any gate you
add to a generator deserves a counter that proves it landed everywhere.

## A worked example inside a persona template leaks its literals

When a reply names the wrong pack for correct facts, suspect the prompt before the
corpus. A negative-answer template whose *example* reads "no recipe for Void Tome is
confirmed in **<pack>**" will, intermittently, be copied with that pack's name attached
to an answer about a different pack — the model treats the template's literal as
house style. Confirm the corpus is innocent first (grep the wiki tree for the pack name;
zero hits means the leak is in the prompt), then make template examples pack-neutral
(`the current pack`, `<pack>`). Re-run the same question several times before declaring
it fixed: this leak is intermittent, so one clean answer is not evidence.

The persona file is `/opt/nyx/docs/SOUL.md`; prompt-shape doctrine belongs in the
`nyx-management` skill, not here.

## Owner-stated runtime state beats a stale registry field

A hand-typed `mc_servers.version` drifts from reality. When the owner states the running
build ("it's 1.1.3b, we updated it manually"), **update the registry to match** and note
provenance — do not keep re-deriving the registry value and presenting it as the
authority against them. Then reconcile the corpus against the stated build and say which
side is newer per artifact, rather than asserting the whole KB is behind because a
suffix differs.

## Report shape for this class of audit

Lead with the verdict (is it right or not), then per-answer: what it said, what the
source says, which of the three causes it was. Separate **what I broke and fixed** from
**what is still open**, and give the open items as concrete gaps with numbers (N rows not
on any page, N queries that still miss) rather than a reassurance.

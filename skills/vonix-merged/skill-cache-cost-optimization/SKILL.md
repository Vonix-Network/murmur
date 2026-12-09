---
name: skill-cache-cost-optimization
description: Cut Anthropic cache-write/cache-read cost in Hermes skills by moving bulk to references/, trimming frontmatter descriptions, stabilizing the context prefix. Use for expensive sessions, skill token audits, or large-skill authoring.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/skill-cache-cost-optimization sha256:291fedb99c9f7d02; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Skill Cache-Cost Optimization

## Why this matters — measured, not theoretical

Historical Hermes sample (`/root/.hermes/state.db`, face lineage `claude-opus-4-7`, 34,785 API calls; not a current price sheet):

| Component | Cost | Share |
|---|---|---|
| Cache **read** | $1,733 | 45.2% |
| Cache **write** | $940 | **24.5%** |
| Fresh input | $663 | 17.3% |
| Output | $495 | 12.9% |

**Cache write is $6.25/MTok on Opus — 12.5× the $0.50 read price.** Per call: ~99,627 tokens
replayed, ~4,321 tokens rewritten.

The consequence that drives everything below: **a token sitting in a frequently rebuilt
system-prompt layer can be repriced at the route's cache-write rate.** Do not assume that a
full `SKILL.md` body is always resident: Hermes' fresh system prompt contains the skill index,
while full bodies are loaded through `skill_view` on demand. Situational bulk in a hot
conversation or frequently rebuilt prompt is still an expensive place to store text.

## The two budgets — do not confuse them

| Budget | What's in it | When it costs |
|---|---|---|
| **Index** | Skill names and truncated descriptions | Fresh system-prompt build; exact cost is route/provider-specific |
| **On-load** | A SKILL.md body | Only when that skill is loaded |
| **On-demand** | `references/*.md` | Only when explicitly fetched |

Historical baseline: 165 skills → **~29.6k chars (~7.4k tok) of raw descriptions**,
while 643 reference files held ~4.8M chars (~1.2M tok). Do not call the raw description
total "always resident" without checking the current renderer; this Hermes build truncates
index descriptions to 60 characters and may include additional category/skill entries.

References are not free when fetched: they consume context and may be billed as input. They
are cheap *storage* because they are not automatically injected; fetch them only when the
task needs the detail.

## Procedure

### 1. Measure before cutting

```python
import glob,re,yaml
rows=[]
for p in glob.glob('/root/.hermes/skills/**/SKILL.md',recursive=True):
    t=open(p,encoding='utf-8',errors='ignore').read()
    m=re.match(r'^---\n(.*?)\n---',t,re.S)
    d=''
    if m:
        try: d=(yaml.safe_load(m.group(1)) or {}).get('description','') or ''
        except Exception: pass
    rows.append((len(t),len(d),p))
rows.sort(reverse=True)
print("body total:",sum(r[0] for r in rows), "desc total:",sum(r[1] for r in rows))
for b,d,p in rows[:15]: print(f"{b:>7} body {d:>4} desc  {p.split('/skills/')[1]}")
```

### 2. Split a fat SKILL.md by section cost

Enumerate sections with their byte cost, then classify each as **law** (stays) or
**lookup** (moves):

```python
import re
t=open(SKILL).read()
secs=[(m.start(),m.group(1),m.group(2).strip()) for m in re.finditer(r'^(#{2,3})\s+(.+)$',t,re.M)]
for i,(pos,lvl,title) in enumerate(secs):
    end=secs[i+1][0] if i+1<len(secs) else len(t)
    print(f"{end-pos:>7} {(end-pos)//4:>6}tok  {lvl} {title[:60]}")
```

**Stays in SKILL.md:** laws, trigger conditions, routing decisions, hard prohibitions,
the risk table, anything needed to decide *whether to act*.

**Moves to `references/`:** exact command syntax, worked examples, inventories, dated
benchmark figures, per-domain maps, provider tables, long troubleshooting narratives —
anything needed only *after* you've decided to act.

### 3. Always leave a reference index

Extraction without a pointer is data loss. Add a table mapping need → exact
`skill_view()` call, so the content stays discoverable:

```markdown
## On-demand references — load only when the task needs them

| Need | Load |
|---|---|
| <situational need> | `skill_view('<skill>', 'references/<file>.md')` |
```

### 4. Trim oversized descriptions — carefully

Descriptions are the **discovery signal**. Hermes currently truncates each description in
the system-prompt skill index to 60 characters, while frontmatter validation permits a
larger description. Optimize the first 57 characters: put the trigger and decisive domain
noun first. Additional description text may still help `skills_list`, but does not become a
long always-resident system-prompt line.

Keep: domain nouns, technology names, and every "use when…" trigger keyword.
Cut: implementation detail, function names, file lists, step-by-step summaries.

A description is a **router**, not a manifest. If it reads like a changelog of what the
skill does internally, it belongs in the body.

### 5. Verify — content preservation, not just size

```python
# every marker present before must survive somewhere (body OR references)
allnew = new_body + '\n'.join(open(f).read() for f in reference_files)
for m in MARKERS:
    assert orig.count(m)==0 or allnew.count(m)>0, f"LOST: {m}"
```

Then confirm the loader still sees the skills:

```bash
hermes skills list 2>&1 | grep -c enabled          # count unchanged
hermes skills list 2>&1 | grep '<skill-name>'      # each edited skill present + enabled
```

Finally load one edited skill with `skill_view()` and confirm the body and
`linked_files` come back intact.

## Prefix stability — the other half of the lever

Cache reads are 45% of spend, and they are driven by **prefix invalidation**, not volume:

- **Appending** to the end of context reuses the cached prefix — cheap.
- **Editing anything early** in context invalidates everything after it — forces a full rewrite.

Practical consequences:

- Front-load stable material (constitution, laws, skill bodies). Append volatile material.
- A loaded skill body is returned by `skill_view` in the conversation; it is not part of the
  fresh-session `<available_skills>` index. Loading a skill mid-session adds tool-result
  history and may affect later cache prefixes, but it does not mutate the already-built
  system prompt unless Hermes rebuilds the prompt.
- At session start, load the relevant class-level skills needed for the initial task. Keep a session-local loaded-skill ledger and reuse those bodies on later turns: **do not call `skill_view` again for unchanged content on every request.** If a later task needs a genuinely new skill, load it once then; if a loaded skill was pruned by compaction or changed on disk, reload that specific skill. This preserves required skill use without repeatedly expanding tool-result history. `--skills` remains an explicit session choice, not an automatic consequence of installation.
- Long sessions on a premium face are the expensive shape. Tight session boundaries beat
  face downgrades: measured, −40% context ≈ −33% cost, −60% ≈ −50%, with zero capability loss.

## Pitfalls

- **Do not infer prompt cost from `hermes skills list` alone.** Use
  `hermes prompt-size --json` for the live system-prompt/index breakdown, and inspect
  `skills_breakdown` when available. It reports candidate body sizes for analysis; those
  bodies are not automatically injected.
- **`write_file` refuses sensitive system paths** (`/etc/**`). Stage elsewhere and `install`.
- **`yaml.safe_dump` will requote a description** containing `:` or `'`. That is valid YAML —
  verify by re-parsing rather than by eyeballing the quotes.
- **Do not delete backups before content verification passes.** Verify markers first.
- **Never optimize by deleting content outright.** Move it to `references/`. A skill that lost
  its pitfalls section is a liability, and the token saving is not worth a repeated failure.
- Cost columns in `state.db` are often `unknown` — compute from real token counts × published
  pricing, and say so.

## Verification checklist

- [ ] Measured before/after: system-prompt/index bytes, body chars, description chars, and
      target-tokenizer estimates where available
- [ ] Every extracted section reachable via a documented `skill_view()` path
- [ ] Reference index table present in the trimmed SKILL.md
- [ ] Content-preservation marker check passed (zero lost markers)
- [ ] `hermes skills list` enabled count unchanged; each edited skill present
- [ ] At least one edited skill loaded via `skill_view()` and body + linked_files intact
- [ ] Backups removed only after the above passed

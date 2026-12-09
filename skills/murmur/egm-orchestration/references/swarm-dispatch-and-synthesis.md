# Dispatching and consolidating a goldfish swarm

The workable mechanics behind Phase 3's review stages. SKILL.md states the rules;
this file is the recipe.

## 1. Stage the review directory first

```
<project>/egm-review-r<N>/
  TARGET.md            # frozen copy of the doc under review
  COVERAGE.json        # FeatureRange / DetailedRange split + section→line map
  reports/             # one file per lens
  synthesize.py
  consolidated_review_report.md   (generated)
  SYNTHESIS.json                  (generated)
```

Copy the doc; do not review it in place. The tree stays editable while the review
is reading a frozen snapshot, so an edit mid-review cannot silently change what
the lenses saw.

Record the split by scanning for the `## Detailed Implementation Plan` heading
(accept `Implementation Plan`, `Work Breakdown`, `Implementation Steps`):

```python
heads = [(i+1, l) for i, l in enumerate(lines) if l.startswith('## ')]
split = next(i for i, l in heads if 'Detailed Implementation Plan' in l)
# FeatureRange = 1..split-1 ; DetailedRange = split..len(lines)
```

Write the section list to `COVERAGE.json` so a later re-normalisation has the map.

## 2. Dispatch flat, one call

One `delegate_task` invocation carrying all six lens tasks. Do not nest a
synthesizer child that spawns the reviewers: a two-level fan-out loses per-child
status and makes a partial failure look like a successful merge.

Each child's context is **persona + absolute doc path + absolute source root +
output contract**. Nothing else. No conversation history, no drafting rationale,
no prior review reports, no "here is what I was trying to do".

```text
You are a fresh reviewer with NO prior conversation history. You are <role>.

READ THIS FILE FIRST and review it in full:
<abs>/TARGET.md

You may also read source in the live tree to verify claims:
<abs>/<tree>/

YOUR LENS — <lens name>: <3-8 bullets naming what to attack>

OUTPUT CONTRACT — write findings as plain natural language to:
<abs>/reports/<lens>_report.md

Format: each finding must have
- Severity: 🔴 Blocker | 🟡 Major | 🟢 Nit
- Affected scope: line numbers or section heading
- Discrepancy description
- Rationale & recommendation

Then return a SHORT summary (under 200 words) with the count of
blockers/majors/nits. Do not paste the whole report into your reply.
Findings go in the file.
Be strictly read-only: do not modify the doc or any source file.
```

Why each clause earns its place:

| Clause | Failure it prevents |
|---|---|
| "NO prior conversation history" | The child inherits drafting rationale and stops being a goldfish |
| "write findings to <abs path>" | Report arrives as chat text and is lost when the child's summary is truncated |
| "return a SHORT summary" | The child pastes 200 lines into its reply, which is then all the parent sees |
| "Be strictly read-only" | A reviewer "fixes" a nit and the review target moves under the other five |
| "count of blockers/majors/nits" | You can detect an empty or unparseable report without reading it |

**Deliver the contract by file pointer when the payload is long.** The template
above is the *contract*; it does not have to travel inline. A multi-task call
whose inline contexts carry prose breaks the tasks JSON (`Expecting ','
delimiter`), and the `default` backend rejects a separate `context` field.
Working shape: write the full prompt to `lens-<name>.md` next to `TARGET.md`,
then dispatch a short `goal`:

```text
Execute your lens prompt file <abs>/lens-<name>.md and return a short summary with blocker/major/nit counts.
```

The lens file carries the persona, the doc path, the output contract, and the
report path. Verify the route with a trivial completion probe before the real
swarm — but a probe whose goal names a lens file EXECUTES that lens and writes
the real report path, so probe goals must be pure completions and `reports/`
must be cleared after any probe that wrote there.

The six lenses, and what each is actually for:

| File | Lens | Attack surface |
|---|---|---|
| `zoom_out_report.md` | Contrarian / YAGNI | Does it reinvent something already in the tree? Must code-search before accepting a proposal to build. |
| `critic_report.md` | Hostile design critic | Unbacked assumptions, unmitigated risk, cost, alternatives quality. |
| `comprehension_report.md` | Naive reader | Paraphrase first; a section that cannot be paraphrased is a Blocker. |
| `implementation_readiness_report.md` | Pragmatic tech lead | Zero-decision rule; are the file paths real and marked Create/Modify? |
| `codebase_details_report.md` | Pedantic auditor | Verify every numeric and file:line claim against the source. |
| `style_report.md` | Copy editor | Terminology consistency, heading hierarchy, fluff. Never technical correctness. |

Split the citation-verification lens away from the others deliberately: making one
lens own "check every number" produces findings no other lens catches, because the
others are reading for meaning rather than arithmetic.

## 3. Synthesize with a script

`synthesize.py` reads `reports/*.md` and emits the consolidated report plus
`SYNTHESIS.json`. Three properties matter more than the parsing detail:

1. **Missing or zero-byte report ⇒ `not run`.** Never absent-from-the-table, and
   never "zero findings". A lens that did not run must be visible.
2. **Exit non-zero while any lens is `not run`.** The caller cannot accidentally
   treat a 3-of-6 merge as a finished round. This is the convergence rule enforced
   mechanically rather than by vigilance.
3. **Unparseable content is kept, not dropped.** Fall back to filing the block as
   one finding with an unknown shape. A silently discarded finding is worse than
   one filed under the wrong severity.

Tolerate the two shapes lenses actually emit — `### Title — Severity: X` heading
blocks and `- Severity:` bullet blocks — and normalise on both the word and the
emoji (`Blocker` / `🔴`).

Parser rules that cost a full rewrite when missed: a `- Severity:` bullet
attaches to the *pending* heading (it is a field of that finding, never a new
block); **any** markdown heading starts a new finding block, so headings inside
body text must not be appended as lines; `flush()` must use the parsed severity
field, never re-derive it from body text; normalise severity to lowercase at
append time, because counts compare normalised values (`'Blocker'` vs
`'blocker'` makes every count read zero); and skip structural headings (report
title, `Counts`, `Review limits`, `Coverage notes`, `What this proposes`,
`Findings`) — they are metadata, not findings.

Severity ordering for the report: Blocker → Major → Nit, then by reviewer so a
single lens's findings stay together.

## 4. Read the blockers, not the count

The count is a progress signal. What the owner needs is which blockers are real:

- **A blocker on state ownership** (an accumulator with no owner or no durability)
  usually means the document describes a mechanism but not where it lives. Real.
- **A blocker on recursion or privilege** (a child that may request the delegating
  tool; a phone-home payload; an unbounded fan-out) is almost always real even when
  the doc "intended" a subset rule — intent is not a mechanism.
- **A blocker on data provenance** (numbers shipped as authoritative with no source
  or staleness policy) is real when the plan's own success criteria depend on them.

Report blockers by name and mechanism, and say which ones the drafting lane had
already listed as open items — an open item promoted to blocker is a scoping error,
not a discovery, and the owner should hear the difference.

## 6. Two families, two rounds

The same six lenses run through a second model family is the highest-value
upgrade to a single round, and it is cheap: the briefs already exist.

```
<project>/.egm/
  lens-<name>.md          # the brief, written once
  reports/                # family A
  reports-grok/           # family B — separate directory, never shared
  synthesize.py           # reads both, emits SYNTHESIS.json
```

**Separate directories are not tidiness.** The brief names its own report path;
reusing it makes the second round silently overwrite the first, and the merge
then reports one family's findings as both families agreeing.

**Rewrite the path per round, and prove the rewrite landed.** A sed over the
brief is the whole mechanism, so verify it before dispatch:

```sh
sed "s|$EGM/reports/|$EGM/reports-grok/|g" lens-x.md > grok-lens-x.md
grep -c 'reports-grok' grok-lens-x.md      # expect >= 1, else the sed matched nothing
```

**Brief filenames drift from report filenames.** `lens-zoom-out.md` writes
`zoom_out.md`; `lens-readiness.md` writes `implementation_readiness.md`. Hold the
pairs in an explicit array rather than deriving one from the other — a derived
name silently matches no file and the round reports zero lenses dispatched.

**Every lens is a fresh one-shot session.** No `--resume`, no `--continue`: a
resumed session carries the earlier conversation and stops being a goldfish.
Launch all six in one shell script with `&` per lens and a single `wait`; each
writes its own `.log` and `.exit`.

### Reading the merge

| Pattern | Meaning |
|---|---|
| Both families raise a blocker on a lens | Defect. Act. |
| One family only | Coverage gap, not consensus — label it, never average it. |
| Families contradict on the same scope | One is wrong about the tree; check with file:line before accepting either. |
| One lens `not run` in one family, complete in the other | Keep the round, print the gap loudly. |

### The severity-scale trap

Families do not share a vocabulary. One emits `Blocker/Major/Nit`; the other may
emit `High/Medium/Low`. A parser keyed on the first set reads the second as **zero
findings on every lens** — a false clean round, the exact failure the merge script
exists to prevent. Map both scales explicitly (`High→Blocker`, `Medium→Major`,
`Low→Nit`) and never infer severity from heading depth or font.

Counts across families are not comparable even after mapping: one round scoring
22 blockers to the other's 5 is usually depth-of-coverage plus scale, not a
disagreement about the product. **Report the consensus column and the divergences,
not the totals.**

### Single-coverage exception to "refuse a partial round"

The rule is that a partial round refuses to merge. Extend it with exactly one
carve-out: a lens missing from ONE family while the OTHER family completed it is a
coverage fact, not a hole in the evidence. Record it under `single_covered`, print
it above the counts, and continue. A lens missing from **both** still refuses.
Without the carve-out, one wedged child blocks a complete 11-of-12 review for no
epistemic reason; without the carve-out's *printing*, a one-family blocker gets
read as consensus.

Only the Elephant can resolve, because resolution needs evidence the reviewer could
not read. Categorise each finding exactly once (CONTEST / ESCALATE / PROPOSE FIX /
DECLINE), citing a file+symbol or a decision in the doc. "This was intentional" is
not evidence. Never contest a comprehension gap; never change a severity — contest
it instead.

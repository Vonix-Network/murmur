# Measuring retrieval quality: partial read, search, tokens

When a support bot holds the right facts and still answers 'I couldn't confirm', do not
guess at the cause and do not reach for a rewrite. Three properties decide whether a
correct corpus produces a correct answer, and they are independently measurable:

1. **Partial read** — how much of a page can come *back*
2. **Search** — whether the right page ranks first
3. **Token consumption** — what a turn costs to reach the answer

Measure all three before changing anything. In the measured case the intuition was wrong:
size limits were the *smallest* problem, and ranking was dominant.

## Baselines measured on a 3,774-page / 6.9 MB corpus

Keep these as a reference point; re-measure rather than quoting them, but expect this shape.

### Partial read

| metric | value |
|---|---|
| page chars p50 / p90 / p99 / max | 820 / 4,075 / 15,095 / 175,094 |
| pages above the excerpt window (1,800) | 964 — 25.5% cannot be returned whole |
| pages above the scan window (8,000) | 65 — **1.07 MB of 6.91 MB (15.4%) is unsearchable** |
| pages above the read cap (10,000) | 52 — 0.96 MB unreadable |
| prefetch injection | 500 chars / 3 pages = **~30 tokens per page** |

### Search

Over a matrix of realistic player phrasings scored against the known right page:

```
empty results    : 0/12
right page missed: 8/12
```

**Zero empties, eight wrong.** The engine always returns something; it returns the
wrong thing. Any test that only asserts 'results were returned' passes while the bot
refuses to answer.

### Tokens

Measured from ~1,761 real turns. The distribution is **bimodal**, so means mislead —
report p50 AND p90.

| turn class | n | prompt p90 | tool calls (mean) | elapsed p50 |
|---|---|---|---|---|
| no tool calls | 1,302 | 0 | 0.0 | 0.0 s |
| wiki lane used | 278 | 62,160 | 11.1 | 9.2 s |
| DB lane used | 180 | 76,152 | 12.9 | 15.4 s |

Per-unit costs on this corpus (**5.52 chars/token**, measured — do not assume 4):

| item | tokens |
|---|---|
| persona / system prompt (fixed, every turn) | ~5,245 |
| one 1,800-char excerpt | ~326 |
| prefetch injection (500 chars) | ~90 |
| one full page read (10,000 chars) | ~1,811 |
| an 8-read tool loop | ~14,488 added |

The fixed cost is the persona, not retrieval. The variable cost is **rounds**: every
round re-sends the transcript, so a turn's cost is roughly `calls × rounds`, and an
11-call turn costs two orders of magnitude more than the ~90-token prefetch.

## After-state: what a fixed corpus measures

Use this as the target shape, not as a number to quote. Same five questions, after
replacing 25 mega-docs with 1,979 pages of ≤813 chars:

| metric | before | after |
|---|---|---|
| correct answers (5 real questions) | **0/5** | **5/5** |
| tool calls | 8–10 | **0** |
| rounds | 3+ | **1** |
| prompt tokens | p90 62,160 | **~10,000** |
| cached | — | **95%** |
| elapsed | 9.2 s p50 | **0.4–1.4 s** |

Two diagnostics worth reading off this table: `tool_count=0` with `rounds=1` means the
**prefetch path** answered (the cheap path working as designed), and a high cached-token
share confirms the prompt prefix is stable. If a 'fixed' corpus still shows 8+ tool calls
per question, the fix did not reach the prefetch — the facts are not in the opening
sentences or the pages are still too long to excerpt whole.

Also re-run one question from an **unrelated pack** after any corpus change. Adding pages
can displace existing answers through the DF gate and length normalisation, which a
Tensura-only test would never show.

## Why search misses: competition, not absence

When the top hit is wrong, verify the mechanism before calling it a bug — check that the
chosen page really does contain the query terms:

```
"healing rain magicule cost" -> tensura-evolution-trnightmare (52,869 chars) has: magicule, cost
"magic ore shard"            -> mod-stoneblock-4-rftoolsbase (1,769 chars) has: ore, shard
```

It does. So the failure is two design properties working together:

- **A long page repeating a keyword outranks a short page that is *about* the subject.**
  BM25 length normalisation dampens this; it does not remove it. A 52 KB page that says
  `magicule` forty times beats the 1 KB page whose entire content is the answer.
- **The rarest-term anchor is brittle.** One rare word selects the candidate set, so it
  must actually appear. A page whose heading spells a name `RimeFangDrake` never matches
  the query token `rimefang` — it is excluded before scoring, not outscored.

Authoring consequences (`references/retrieval-shaped-corpus-authoring.md`): one entity
per page, heading in the player's words, and an `Also called:` alias line.

## Audit procedure

Run this in order; each step is cheap and each can exonerate a suspect.

1. **Size the corpus and its cut points.** Collect page sizes; compute the percentage
   above the excerpt, scan and read limits, and the bytes unreachable to search. Use
   percentiles plus max — a single 175 KB page hides inside a benign-looking mean.
2. **Build a scored query matrix.** 10–15 realistic player phrasings, each with the known
   correct page. Record empty-result count AND wrong-top-5 count separately. Include
   phrasings that use only the player's words (no identifiers) — those are the ones that
   fail.
3. **Read the real turn log.** Group turns by which lane ran; report p50 and p90 prompt
   tokens, mean tool calls, median elapsed. A p50 near zero next to a p90 in the tens of
   thousands means retry storms, not steady load.
4. **Separate the fixed cost from the variable cost.** Persona size is fixed per turn;
   tool rounds are the lever. Optimise rounds first.
5. **Only then change the corpus.** Fix ranking/aliases before chunking — measured, the
   size limits were the smallest contributor.

## Benchmark-instrument pitfalls

- **Score by what the model actually receives, not by which file won.** Scoring a corpus
  comparison against a *target filename* makes a one-file mega-doc score 0% for a reason
  that has nothing to do with retrieval quality — it has no per-entity file to hit. Score
  on whether the expected **value appears in the returned excerpt** (or first ~166 chars
  of it, for the prefetch path), which is measurable identically for any corpus shape and
  is what the answer actually depends on.
- **Never benchmark a database through a process spawn.** Measuring Postgres by forking
  `psql` per query read **186 ms average**; the same queries through a persistent client
  read **3.77 ms**, with `EXPLAIN ANALYZE` showing 1.74 ms of server time. The other
  184 ms was process startup. That single mistake reverses the conclusion about which
  architecture is faster. Use a persistent driver, or read server time from
  `EXPLAIN (ANALYZE)` and report transport separately.
- **A drift count needs normalisation before it is a finding.** '3,774 files vs 3,766
  rows' looks like 8 pages of drift; normalised on leaf slug, all 3,766 matched and the
  8 were index/meta pages that legitimately have no article row. Normalise on the stable
  key, print the actual mismatches, and only then call it drift.
- **Confirm the port belongs to the process you just started.** A probe unit failing
  `Address already in use` while `ss -ltn` shows the port LISTENING is a leftover from an
  earlier probe, not a config error. Kill it, confirm the port is free, restart.
- **A partial corpus makes answers worse, not neutral.** With only a few pages indexed,
  uncovered topics get 'the data doesn't record that' — the bot denies data the full
  corpus holds. Measure the full batch or measure nothing.

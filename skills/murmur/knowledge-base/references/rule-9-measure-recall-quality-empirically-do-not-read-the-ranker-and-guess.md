<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 9: measure recall quality empirically; do not read the ranker and guess

A corpus can be complete and current and still answer badly. Before recommending additions,
prove how ranking behaves. Load the agent's **own recall class** read-only against the live
corpus and compute document frequency per term:

- **Rarity-blindness is the most common defect.** Additive keyword-overlap scoring with no
  IDF/BM25 (`score = 10 * |overlap| + title_bonus`) gives a term in ~97% of the corpus the
  same weight as a term in 4 documents. Quantify it: print `df[term]` for a ubiquitous word
  and for the corpus's most discriminative proper noun, next to what true IDF would be.
- **The decisive test is a query whose answer is a rare term.** Ask `"where is <rare-noun> found"`
  and check whether the documents actually containing it rank. When they do not, that single
  result is the whole argument — lead the report with it.
- **Check specificity inversion:** a longer, more correct phrase can match *more* documents than
  a short vague one, because every added word is common. Compare `two-word` vs exact-phrase counts.
- **Check morphology:** if variants (`curse` / `cursed`) return different document sets, the
  ranker has no stemming.
- **Check the DB path separately.** It is usually a different ranker (e.g. an explicitly OR'd
  `tsquery` plus `ts_rank`). Postgres `ts_rank` is **term-frequency based with no IDF**, so it
  inherits the same blindness while being better at stemming. Fixing one path does not fix both.
- **Look for orphaned better infrastructure before proposing new work.** Check installed
  extensions and for tables nobody reads (`grep -rl <table> <app dirs>`); a half-built vector
  store is common and changes the recommendation from "build this" to "finish and wire this".

Run the bundled `recall_diag.py` (see [Source index](#source-index)) to produce the measurement;
point it at the agent's module path and corpus root. For the index-side fix — inverted
postings, real IDF, heading field weighting, frontmatter exclusion, stopword filtering,
rarest-term anchoring, UTF-8 excerpt bounds, and the latency numbers that separate "ranker is
slow" from "ranker is wrong" — see
[references/retrieval-index-engineering.md](#referencesretrieval-index-engineeringmd).

**Check the corpus before blaming the ranker.** When a query returns the wrong page, print
document frequency for its terms first. Terms that appear in *zero* documents mean the topic
has no content and the ranking is irrelevant — the opposite work from fixing the scorer.

**Check the TOOL ENDPOINTS before blaming the engine.** A bot has two retrieval surfaces and
they fail independently: the wiki/markdown recall and the item/recipe tool lane. Probe both
with a signed call and quote both answers. Measured: `vonix_wiki_search` returned 10 correct
pages for a term while `vonix_mod_info` returned `results: []` for the same term, because the
pack's rows were missing from the tool backend's inventory table and its allowlist — the
engine was reporting an honest miss and looked broken. Fixing the registry (inventory rows +
pack allowlist) closed the gap without touching the ranker.

**A quality score from one run is an anecdote.** Model tool-selection is nondeterministic, so
the same question can score CORRECT, MISS, CORRECT across three consecutive batches on an
unchanged binary. Repeat the question set (5x on the disputed items at minimum), give each run
a distinct caller identity so the per-user limiter does not masquerade as a wrong answer, and
report the distribution (`5/5`) rather than a single shot. Score against facts quoted from the
source; a keyword-presence scorer alone will pass a confident fabrication.

**A validator you never watched fail is decoration.** When the deliverable is judged against
a destination schema, enforce that schema mechanically (frontmatter keys, allowed `type` set,
tag taxonomy, filename convention, slug uniqueness, wikilink resolution, path rules, page
size) and then prove each check fires by running it against a deliberately mutated copy.
A first control run that "passes" all mutations means the harness is not reading the mutated
tree — fix the harness before trusting any green result.

For extracting a modpack/server-pack corpus specifically (where the human-readable text lives,
how to strip ids correctly, which "tasks" are not quests, and the CDN filename trap), see
[references/modpack-corpus-extraction.md](#referencesmodpack-corpus-extractionmd).

Run the bundled `link_graph_check.py <corpus-root>` before declaring any corpus ready. It reports
orphans, broken wikilinks, duplicate link labels, and pages over the split limit — the defect
classes that recur across review rounds because each individual file looks valid and only the
graph is wrong.

Ranking changes alter what a live public bot tells users — ship them as a candidate with
independent verification and owner authority, not as an in-place patch.

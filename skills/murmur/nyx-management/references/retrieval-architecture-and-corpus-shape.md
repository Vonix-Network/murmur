# Nyx retrieval architecture and KB corpus shape

What the engine actually does with the markdown corpus, the four places content is
cut, and the corpus shape that survives those cuts. Read this before building or
criticising any KB content, and before blaming the model for a bad answer.

Every constant here was read from source and then measured against the live corpus.

## The index (Rust `fastindex`, behind `WikiRecall`)

- **Built once at boot** from `NYX_WIKI_PATH`. Nothing reloads without a restart.
  The ready line `local corpus loaded pages=N` is the only signal that new files
  were seen.
- **`max_files` cap is 6000 and truncation is SILENT.** `collect()` walks
  recursively, sorted per directory, and simply stops. Past the cap the last
directories alphabetically never load, with no log line. Check the boot page count
  against `find <wiki> -name '*.md' -not -path '*/_meta/*' | wc -l` before and after
  any bulk install, or you will not know what was dropped.
- **Skip dirs**: `raw`, `_meta`, `.git`, `node_modules`, `target`. `_meta` is why the
  file count and the indexed count legitimately differ by one.
- **Frontmatter is stripped before indexing** — indexing it would make `pack`,
  `slug`, `updated`, `title` the highest-document-frequency terms in the corpus.
- **Title comes from the first `#` line, and the fallback is the filename only.**
  **The path is NEVER indexed.** An eloquent filename contributes nothing to ranking
  unless the same words appear in the H1. (Measured: mirrored-H1 vs not, 74.2% vs
  73.8% top-1 — noise. The H1 and the alias line do the work.)
- **Tokenizer**: split on any character that is not `[A-Za-z0-9_-]`, drop tokens
  shorter than 2, lowercase. Consequences:
  - `magiculeCost` is ONE token. `magicule` does not match it.
  - `RimeFangDrake` is ONE token; `rimefang` and `drake` do not match it.
  - Hyphens and underscores are PRESERVED, so `healing-rain` != `healingrain` !=
    `healing rain`.
  - **No stemming, no synonyms, no stopword list, no embeddings.** Pure lexical.
- **Heading boost 4x**: every title token and every line starting with `#` gets its
  term frequency multiplied by 4. Headings matter more than body text.
- BM25 `K1=1.2`, `B=0.75`. Ties break on path ascending (deterministic).
- **DF cutoff 60%**: a query term appearing in more than 60% of documents is
  DROPPED from the query, silently. A very common word cannot help or hurt.
- **Rarest-term anchor**: terms are sorted by document frequency and, when the
  rarest matches at least `limit` documents, ONLY documents containing that rarest
  term are scored at all. One rare shared word decides the entire candidate set.
  This is the brittle part: a misspelling or a camelCase/spaced mismatch in the
  rarest term can empty the result set while a relevant page sits in the corpus.

## The four cut points

| cut | value | effect |
|---|---|---|
| excerpt search window `SCAN` | first 8000 chars | text past 8000 can never be surfaced by search |
| excerpt return `W` | 1800 chars | the window the model receives per hit |
| `vonix_wiki_get` bound | `agent.max_tool_result_chars` (deployed 10000) | larger pages are truncated on a full read |
| **prefetch injection** | **500 chars across at most 3 pages** | ~166 chars (~30 tokens) per page |

The prefetch budget is the tightest and the least obvious. `evidence_message`
builds `CURATED_WIKI_CONTEXT` with a `let mut budget = 500usize` and `.take(3)`,
then prefixes it with "Answer only from these excerpts. If they do not contain the
answer, say you could not confirm it." On the no-tool-call path the model therefore
sees roughly **two sentences per page** and is instructed to refuse if the fact is
not there. A fact in a table further down the page is invisible on that path.

## What the measurements showed

On the mega-doc corpus (one 42-175 KB file per mechanic or mod):

- **8 of 12 realistic phrasings returned the wrong page as top-1.** Empty results
  were 0/12 — the failure was always competition, never absence. A 52 KB page
  repeating a keyword outranks a 1 KB page that is ABOUT the subject.
- A mega-doc is not a worse answer, it is an **unreachable** one: an 42,713-char
  file has 81% of itself past the 8000-char scan window, and only 27 of 120 entities
  had their heading inside the searchable prefix.
- Turn cost with tool loops: **11.1 tool calls mean, p90 62,160 prompt tokens** on
the wiki lane. Each full page read adds ~1,811 tokens, and every round re-sends the
whole transcript, so cost scales as calls x rounds.

## Corpus shape that survives those cuts

One page per **entity or question**, not per mechanic family or mod.

- **<= ~700 chars per page.** Fits inside `W=1800` and the read bound with nothing
  to truncate, so `wiki_get` is never needed for a simple question.
- **Word-split H1**, and the words a player actually types must be in it. This is
  the single load-bearing element, because headings are boosted 4x and the path is
  not indexed.
- **`*Also called: …*` line on line 2**, listing every typed form: spaced,
  unspaced, hyphenated, lowercased, and the original identifier. This is what takes
  exact and no-space queries to 100%.
- **The fact in the OPENING sentence**, because the prefetch sees ~166 chars. Tables
  are supporting detail only — they are the first thing truncated.
- **Variant cross-reference** on a base entity when a family has many members
  (e.g. a dozen subclasses of one mob). "Other variants in this family: …" turns an
  ambiguous question into a usable answer instead of one member silently winning.

Measured effect of that shape versus the mega-doc, same facts both sides:

| | mega-doc | tree-shaken |
|---|---|---|
| value in top-1 excerpt | **0%** | **74.2%** (90.2% top-5) |
| clean / no-space forms | 0% | **100%** |
| typo'd forms | 0% | ~50% |
| tokens per answer | 90 but nothing answered | **~94 with 0 tool calls** |

## Consolidation sweep when pages must be merged

If per-entity pages are impractical, chunking mega-docs into N-char pages is
measurable. Chunk on `##` headings and then SPLIT any single section still larger
than the target on line boundaries, repeating the heading — a 51,791-char table
cannot stay intact anyway.

| target | files | largest | pages over SCAN | value reachable |
|---|---|---|---|---|
| 1800 | 563 | 1948 | 0 | 8/8 |
| **4000** | **242** | **4135** | **0** | **8/8** |
| 8000 | 118 | 8113 | 18 | 8/8 |
| 9500 | 101 | 9633 | 82 | 7/8 |

4000 is the sweet spot: fewest files while every page stays fully scannable. Past
~9000 the unscannable tails start costing reachability.

## Partial coverage is worse than none

With only 3 pages indexed, questions outside those pages got a confident "the local
pack data doesn't record that" — the bot denying data it holds. **Land a corpus as
ONE batch**, and re-run the reachability probe afterwards. Incremental rollout
produces false negatives that read exactly like real absences.

## The MCP tool lane ranks differently from the in-process lane

`vonix_wiki_search` / `vonix_wiki_get` are a **second retrieval lane** reading a different
store: `velt_wiki_articles` in Postgres, not the markdown tree. Do not assume a fix to one
lane reaches the other, and do not conclude the table is unread because the prefetch path
ignores it. `wiki.js` calls the table "the source of truth for both the public wiki and Velt."

Two constants in that lane decide how pages must be written:

- **`_summary()` returns a hard 500-char slice** of the page body (after stripping
  frontmatter and the first H1). A list/search hit shows the model only that prefix, so a
  fact in a table further down is invisible on this lane exactly as it is on prefetch.
  **Put the answer in the first ~500 characters of every page.**
- **`ts_rank` is term-frequency based with no IDF.** A ubiquitous word scores the same as
  the subject's own name, so a query naming one pack can rank a *different* pack's page
  first. A pack-scoped question cannot rely on the ranker to stay in-pack; the corpus must
  make the right page win on term density, or the answer must be routed through a page the
  generic query already lands on.

Its fallback order matters when debugging a miss: ranked `AND` over the stored `tsv`, then a
bounded `OR` fill, then a `pg_trgm` substring pass. An empty result is therefore real
absence, not a ranking accident — but a wrong top hit is almost always ranking, not absence.

## Serving a corpus: file tree vs indexed database

Measured on the same 3,773-page corpus, both stores already populated:

| | file tree + in-memory BM25 | Postgres `tsvector` |
|---|---|---|
| query avg | **1.06 ms** | 3.77 ms (persistent client) |
| query p95 | **3.95 ms** | 13.1 ms |
| server exec only | - | 1.74 ms |
| boot cost | 14.4 s + ~55 MB RSS | 0 s (always warm) |
| ranking control | full (we own tokenizer + BM25) | `ts_rank` only |

**Do not measure Postgres through `psql` per query.** A first pass reported 186 ms
average; 1.74 ms was the database and the rest was forking a client per query. Use
one persistent client or the number is a transport artifact.

Keep the file tree as the retrieval surface. Use the database for what it is
uniquely good at: the page INDEX (`status`, `related_mc_server_id`, `updated_at`),
coverage queries, and drift assertions. Do not run two retrieval lanes — a wiki
table that is written but never read on the live path is worse than either.

## Coverage measurement pitfalls

- **Compare like with like.** A coverage check that normalised field names on one
  side and not the other reported "35% covered" when the real answer was 95%+. Before
  trusting a coverage number, verify the detector against one entry you have read by
  hand.
- **A row count is not coverage.** Count at the level the question is asked at
  (one entity -> one page), not at the level the data is stored at (one setting ->
  one row).
- **Effective values beat compiled defaults.** Where a pack ships config overrides,
  16.2% of comparable fields differed from the jar's compiled default. A page stating
  the default is WRONG for the server. Patch the override into the entity page rather
  than adding new files, and mark it as an override.
- **`psql -F'|'` breaks on values containing a pipe.** Use a control-character
  separator (`-F$'\x1f'`) when the column is free-form config text.

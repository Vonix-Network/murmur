# Writing corpus pages the agent can actually retrieve

A document that is correct, complete and beautifully categorised can still be
**unretrievable**. Retrieval is a token-matching problem, and an author who writes
identifiers (`HealingRain`, `magiculeCost`) produces a corpus whose text shares no
tokens with the questions players ask. This file is how to shape a corpus so the
answers come back.

## Which store is live — check before writing anything

There are two wiki stores and they are not interchangeable:

| store | read by | reachable by the model? |
|---|---|---|
| `$NYX_WIKI_PATH/**/*.md` (the markdown tree) | the running Rust engine (`WikiRecall` + `FastIndex`) | **yes** — serves `vonix_wiki_search` / `vonix_wiki_get` |
| `venary_prod.velt_wiki_articles` | `nyx-knowledge` SQL | only via the **Python** pipeline; NOT on the Rust dispatch list |

`KNOWLEDGE_TOOLS` in the Rust engine lists the Postgres-served tools (items,
recipes, where_find, quests, modpack_mods, faq). Wiki search and get are dispatched
to the local markdown lane, so **inserting rows into `velt_wiki_articles` does not
make an article retrievable** on the live engine. Before investing in a store,
grep the dispatch to confirm which one answers.

A corollary that costs an hour if missed: a document is not "in the knowledge base"
until it is **inside the indexed root**. Files sitting in a research directory index
to zero, and every probe will report a real absence.

## The engine's retrieval constants — every one changes how you write

Read these from the engine source rather than trusting this list, but expect them:

- **Loaded once at boot.** No reload without a restart; the readiness line
  `local corpus loaded pages=N` is the count to check.
- **File cap** (measured: 6,000). Exceeding it truncates **silently and
  deterministically** by sorted path, so the loss is stable and invisible. Count
  pages before generating a batch.
- **Frontmatter is stripped** before indexing. It is free — use it for metadata.
- **Tokenizer**: split on anything outside `[A-Za-z0-9_-]`, drop tokens shorter
  than 2. It does **not** split camelCase or snake_case.
- **BM25** (`K1` 1.2, `B` 0.75) with a **heading weight of 4×** — a term in the
  title or any `#` line counts four times the same term in prose. Put entity names
  in headings.
- **A term present in more than 60% of pages is DROPPED from the query** (the DF
  gate), silently. A page that repeats a corpus-wide word cannot be found by it.
- **The rarest query term picks the candidate set.** If that term matches at least
  `limit` documents, only documents containing it are scored at all — so one rare
  shared word decides the entire result set, and a question sharing only common
  words with a page returns empty even though the page is relevant.
- **Excerpt**: a fixed window (**1,800 chars**) chosen from only the first
  **8,000 chars** of the page.
- **Whole-page read** returns the entire body, bounded by the per-result cap
  (measured: 10,000 chars).
- **The per-turn prefetch budget: 500 chars across at most 3 pages.** See below —
  this is the tightest constraint in the system and it is not the excerpt window.

## The failure this causes, stated plainly

```
query tokens   : what is the magicule cost of healing rain
heading tokens : aspectualmagicconfig  healingrain
row tokens     : magiculecost  5000
overlap        : NONE
```

`Healing Rain` tokenises to `healing` + `rain`; the page says `HealingRain` → one
token `healingrain`. `magicule cost` → two tokens; the field is `magiculeCost` →
one. **Zero overlap on every content word**, so the page cannot be found however
accurate it is. Fix the writing, not the search.

## The cheapest path sees ~166 characters per page

Before the model is called, the engine runs a **prefetch** on question-like turns:
`search(text, 8)` → scope by pack → inject as `CURATED_WIKI_CONTEXT`, prefixed
*"Answer only from these excerpts. If they do not contain the answer, say you could
not confirm it."*

That injection is capped in code at **500 characters total**, over **at most 3
pages** — roughly 166 chars per page, taken from the front of each excerpt.

Measured directly: two pages carrying the same facts, one with them in the opening
sentence and one with them in a table further down.

```
A (fact in opening line): "5000" in first 500 chars? True
B (fact in a table):      "5000" in first 500 chars? False
```

Consequences for authoring:

- **State the headline fact in the first sentence**, before any table. A page whose
  facts live only in tables makes every question pay for a tool round trip.
- **Put the alias line early** (line 2), so a word-split alias survives the cut.
- **Tables are supporting detail**, because they are the first thing truncated.
- Prefetch success is invisible in the turn log: it is not a tool call and does not
  appear in `tools[]`. Judge it by answer latency and absence of lookups, not by
  the tool list.

A page can therefore be perfectly sized for the 1,800-char excerpt and still lose on
this path. Size for the read cap; write the opening for the prefetch.

## Authoring rules that make a page retrievable

1. **One page per question, not per mechanic.** A 200 KB categorised reference is
   unreadable at a 10,000-char read cap (a `wiki_get` hands the model ~5% of one
   chapter) and its long sections can push the value outside the excerpt window.
2. **Lead with the fact, then size the page.** The opening sentence carries the
   answer because the prefetch sees ~166 chars per page; the total size only needs
   to stay inside the excerpt window (≤1,800 chars) so the search result *is* the
   whole page and a follow-up read is unnecessary. When the resulting file count
   threatens the 6,000-file cap, ~4,000 chars is the measured sweet spot — see the
   sizing sweep below.

### Choosing the page size (measured sweep)

Tokenisation covers the WHOLE document, so a big page is still fully searchable —
consolidation does not cost search coverage. What page size controls is whether the
value comes **back**. Sweep over seven reference docs, measuring whether some
chunk's returned excerpt contains the expected answer value:

| target chars | files | largest page | pages over 8 KB scan | values reachable |
|---|---|---|---|---|
| 1,800 | 563 | 1,948 | 0 | 8/8 |
| **4,000** | **242** | **4,135** | **0** | **8/8** |
| 8,000 | 118 | 8,113 | 18 | 8/8 |
| 9,500 | 101 | 9,633 | 82 | 7/8 |

Pick ~4,000 chars when file count matters: every page stays inside both the scan
window and the read cap, and a few hundred pages fit alongside a multi-thousand-page
corpus. Push to 9,500 and pages acquire unscannable tails, which is where values start
falling outside any excerpt. Below ~1,800 you pay a large file count for no accuracy gain.

#### When the cap binds, pack DENSER pages — do not drop the data

A config corpus chunked at 700 chars used ~800 of a 1,800-char window, so it spent 2.2x the
files it needed and overflowed the cap. Repacking the SAME facts into ~1,700-char pages
(grouped by mod + config file, ~1,660 target) covered **all 17,239 values in 1,036 pages**
where the 700-char chunker produced 861 pages covering only the 1,304 *diverging* values.
More data, similar file count. Coverage per page is the lever, not page count.

Order of response when a batch will not fit the cap:

1. **Repack denser** (this section) — usually frees 2x.
2. **Drop the lowest-value corpus** and say which one and why.
3. Only then ask for a cap change, and bring the measured page counts for both options.

#### Measure the FINAL file size, not the body

A generator that caps `body` at 700 chars still ships pages of 1,830–2,230 bytes, because
frontmatter and the alias line are appended AFTER the cap and are part of what the engine
reads. Measured: two pages reported as "1,786 chars" were 1,830 bytes on disk and were the
only two files over the 1,800 window in an otherwise clean corpus.

Compute the budget as `WINDOW - len(frontmatter) - len(alias_block) - 2` and truncate the
body to THAT, then assert the assembled string is under the window (`assert len(text) <= 1800`
inside the writer, so a future edit cannot silently reintroduce the overflow). Truncate on a
line boundary and end with a continuation marker — a mid-token cut loses the one line carrying
the answer.

**Chunking trap:** heading-only chunking does not bound page size. One markdown table is
one indivisible block (measured: a 51,791-char table survived heading-splitting as a
26 KB page that exceeded both engine limits). Chunk on LINE boundaries whenever a single
section exceeds the target, repeating the heading in each fragment so it still names its
subject.
3. **Heading uses the words a player types**, not the class path:
   `# Healing Rain — magicule cost and cast time`, not
   `## AspectualMagicConfig › HealingRain`.
4. **Split identifiers into words in prose.** Write `magicule cost` next to
   `magiculeCost`. Both forms must appear, because only one of them matches a
   question and only the other matches the code.
5. **An explicit `Also called:` line** carrying every form players use —
   `healing rain, healing-rain, healingrain, heal rain`. This is the single
   cheapest guarantee that at least one query token matches.
6. **Spell units both ways**: `100 ticks (5 seconds)`. A player asks in seconds;
   the config stores ticks.
7. **One number per line, label adjacent to its value.** A 1,800-char window that
   starts mid-table must not separate a label from the number it belongs to.
8. **Keep the source class on the page.** It makes the value falsifiable and costs
   one line.

### Anchors: use them, but not in the retrieval tree

Stable `<a id="…"></a>` anchors are right for a **human/QA reference library** —
they let an answer cite the exact row. They are **wrong inside the indexed tree**:
anchor text tokenises into real content terms, inflates document length (which
lowers BM25 scores everywhere), and can dominate the index. Measured on one
1,041-entry document, anchors contributed ~5.5% of all tokens and the top index
terms became the document's own scaffolding (`task`, `requires`, `gates`) rather
than content.

Rule: anchors go in the reference docs that are **not** indexed; indexed pages
stay lean and use plain headings.

## The deployed shape: one entity per small page (tree-shake)

Mega-docs fail not because they are worse but because they are **unreachable**: an
excerpt only considers the first 8,000 chars, so a 42 KB reference leaves 81% of its
content unscannable. Measured on identical facts (120 entities, three corpora):

| corpus | files | size p50 | value in top-1 excerpt |
|---|---|---|---|
| one file per mechanic type | 1 | 42,713 | **0%** (only 27/120 headings inside the scan window) |
| one entity per file, ≤700 chars | 118 | 339 | **74%** (90% top-5) |

Deployed result on a real corpus: 25 mega-docs (max 175,094 chars) replaced by 1,979
pages (max 813) took the same five test questions from **0/5 to 5/5 correct**, every one
answered with **0 tool calls, 1 round, ~10,000 prompt tokens, 95% cached, 0.4–1.4 s**.
A turn that goes through tool calls instead measured 11 tool calls, p90 62,160 tokens,
9.2 s. Aim for **≤700 chars per page**: it satisfies the excerpt window, the scan window
and the read cap at once, so nothing can be truncated and a follow-up read is never needed.

### Filenames are not indexed — eloquent names buy almost nothing

The loader takes the title from the **first `#` line** and falls back to the filename
only when no heading exists. Paths never enter the index. Measured A/B: word-split H1
74.2% vs raw-name H1 73.8% — **0.4 points, noise**. So an "eloquent filename" instinct is
cosmetic: keep names readable for operators, but the ranking comes from the **word-split
H1 plus the alias line**, and both must be *generated*, not hand-written.

### Ambiguous families need a sibling line

A config package can ship a dozen subclasses of one stem (measured: 12 `Taratect`
variants). "taratect max health" then matches whichever member happens to win on length,
and the answer is silently one arbitrary member. Add a generated
`**Other variants in this family:** A, B, C` line to a base-entity page so the model can
name the family instead of asserting one member's number. Group siblings by the outer
config class (`FooConfig$Bar` → stem `FooConfig`).

### Do not whitelist field names — include any class with numbers

Including pages only for recognised field names (`magiculeCost`, `maxHealth`, …) silently
dropped whole mechanics: the Clash barrier (`damageBase`, `intervalSeconds`) and
`AreaMagiculeConfig` (`magicEngineRange`) produced **no page at all**, and the gap was
only visible because a probe query for that exact value failed. Rule: a class is worth a
page if it carries **≥2 numeric settings**, whatever they are called.

### Always emit an alias line, with a fallback chain

Pages generated from entities that *have no title* emitted no alias line (measured: 547 of
768 quest pages), so an exact query for their subtitle or chapter could not match. Fall
back `title → subtitle → chapter → id` and emit the line unconditionally.

### A later pass should PATCH pages, not add more

When the file cap has little headroom and a second pass discovers more facts, do not
create one page per leftover value — fold them into the page that already owns the subject.
Measured: a coverage pass needed 450 new pages against 272 spare files; converting it to an
append on existing owner pages added **zero** files and covered the same facts.

Appending is also the better answer on its own merits: a player asking "what is X set to"
should get one page carrying the effective value, not two pages that disagree.

Rules for the append:

- Keep the appended block short and assert the page still fits the excerpt window after it.
- Label it for what it is — `**Server values** (these override the compiled defaults)` — so
  the model can tell an effective value from a default.
- Back up each page before patching, and restore from that backup if a matching heuristic
  turns out to be wrong. A wrong heuristic that has already written is a restore-then-redo,
  not an append-on-top.

### Coverage is an ENTITY question, not a string-match

A detector that compares normalised field names against raw page text reports phantom gaps
(measured: 35% "covered" against a true 95.5%). Ask instead: **does a page exist for this
entity, and does it contain the entity's values?** One page per config class means coverage
is countable by slug; a field-level grep through rendered markup is not.

Also: **never parse DB rows with a `|` separator when values can contain a pipe** (a TOML
string literal broke a three-field split into four and crashed the reader). Use a control
character such as `\x1f` as the psql field separator.

## Installing a regenerated corpus

1. Count pages before and after; the file cap truncates silently.
2. Back up every page the batch **replaces** (`cp -p` into a timestamped dir) and record
   the path — that is the rollback.
3. Delete the replaced pages from the indexed tree; keep them in the backup, not in the
   tree. An unreadable mega-doc left alongside its small replacements still competes in
   ranking and still pollutes the index with anchor tokens.
4. Copy the new pages in, then re-count and assert no page exceeds the read cap.
5. **Restart BOTH services** (`nyx` and `nyx-control`) — the corpus loads at boot, and a
   control-plane-only restart leaves the Discord surface on the old index.
6. Confirm `local corpus loaded pages=N` matches the expected count, then re-run the probe
   questions and one question from an unrelated pack (no-regression check).

## Coverage must land in one batch

A partial corpus is worse than none for the topics it omits. With only a few
pages indexed, questions about the uncovered topics get answered with a confident
*"the local pack data doesn't record that"* — the bot denies data the wider corpus
holds. Generate and install a batch, then measure; do not ship sample pages and
call the design validated.

## Do not shadow a typed lane

Item, recipe and drop questions are already served from Postgres with typed
columns and exact ids. Authoring prose pages for the same questions pulls the
model off the dependable lane and onto text matching. Scope corpus pages to what
the table lane cannot answer: costs, cooldowns, thresholds, unlock gates, race
requirements.

## Verify with the real engine, not by reading code

1. Generate a small batch into a **scratch corpus directory**, never the live tree.
2. Boot a probe control plane on a spare loopback port with
   `NYX_WIKI_PATH=<scratch>` and a scratch turn log; leave the production service,
   its port and its log untouched.
3. Confirm the boot line reports the expected page count.
4. Ask the real questions and require a **top-1 hit** and a reply stated in the
   page's own terms.
5. Re-run the token-overlap check for several real phrasings per page; require at
   least one matching content token.
6. Assert every page is under the read cap and the excerpt window.
7. Tear the probe down and verify only the production ports remain.

### Probe pitfalls

- **A leftover probe holds its port, and the failure looks like a broken service.**
  The new unit exits `78/CONFIG` with `Address already in use` while `ss -ltn` still
  shows the port LISTENING — because the OLD process is what is listening. Kill it
  (`pkill -f 'control --addr 127.0.0.1:3197'`), confirm the port is free, then start
  the unit. Do not debug config or credentials from this symptom.
- **`systemd-run` returning is not readiness.** Poll `ss -ltn` for the port AND read
  `local corpus loaded pages=` in the unit's journal; boot takes ~20 s on a small host.
- **Reuse the same port for the same purpose and kill it on teardown.** A probe that
  survives the session confuses the next one, and the collision above is the cost.
- **Sign `/chat` with `NYX_CONTROL_KEY` from `/etc/nyx-control.env`** (HMAC over
  `METHOD\npath\nsha256(body)\nts`, millisecond timestamp). A raw key header is not read.

A design that has not been through steps 1–5 is a hypothesis. The measurement that
matters is the before/after answer for the same question, not the page count.

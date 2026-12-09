<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## references/retrieval-index-engineering.md

Engine-agnostic mechanics for making a knowledge corpus search well. Measured on a
3,792-page / 17 MB support corpus (modpack quest chapters + mod pages). Applies to a
Python service, a Rust port, or a Postgres FTS table — the algorithm is the work, not the
language.

### 0. Language is almost never the latency problem

Before porting anything for speed, measure the existing ranker against the real corpus.
A linear scan ported from Python to Rust reimplements the same O(docs × terms) walk with a
smaller constant: measured **3.2–7.5 ms/query in release Rust** on 3,640 pages, i.e. no
better than the code it replaced. Changing the index took the same query to
**76–171 µs** — a **36–56×** improvement that no amount of language choice would reach.

State this plainly to an owner who asks for "ns response": a search that touches memory
proportional to posting lists lands in **microseconds**. Nanoseconds are for the
deterministic pre-LLM path (unicode fold, scope classify, hygiene strip — genuinely
**< 5 µs**), not for corpus recall. Claiming ns for search is a fabrication.

Load cost is one-time and should be quoted separately: **~0.73 s** for 3,792 pages,
**54 MB** steady-state RSS for the whole process.

### 1. Inverted postings, not a per-document scan

```
term -> [(doc_id, tf)]        postings, built once at load
doc   -> {path, title, lower_body, len, norm}
```

A query touches only documents that contain its terms. `lower_body` and `norm` are stored
precomputed — see §4 and §6.

### 2. Score with real IDF (the defect that actually breaks answers)

Flat additive scoring — `score = 10 * |overlap| + 8 * title_hit` — makes a term in 60% of
the corpus weigh the same as one in 0.1%. Measured consequences on the real corpus:

| Query | What flat scoring returned | What is correct |
|---|---|---|
| `"how do i get to <place>"` | unrelated quest chapters, because `do`/`to`/`get` matched everywhere | the page about that place |
| `"... <item> coins shop"` | a mod page repeating "shop" 5× | the page explaining the shop system |

BM25 with a real idf fixes this and is ~20 lines:

```rust
idf = ln((N - df + 0.5) / (df + 0.5) + 1.0)
contrib = idf * (tf * (K1 + 1.0)) / (tf + K1 * (1.0 - B + B * (len / avg_len)))
// K1 = 1.2, B = 0.75 are fine defaults; do not tune without a measurement
```

**Lead the diagnostic with df numbers.** `df(common_word) = 1414 / 3792` next to
`df(rare_proper_noun) = 8 / 3792` is the whole argument in two lines, and it survives a
reviewer who does not trust your prose. A working probe:

```bash
# computes document frequency per term over the real corpus, offline
python3 - <<'EOF'
import re, pathlib, math
W = re.compile(r"[a-z0-9][a-z0-9_-]{1,}", re.I)
docs = [set(w.lower() for w in W.findall(p.read_text(errors="replace")))
        for p in pathlib.Path("<corpus>").rglob("*.md")]
for t in ("ubiquitous", "distinctive"):
    df = sum(1 for d in docs if t in d)
    print(t, df, len(docs), math.log((len(docs) - df + .5)/(df + .5) + 1))
EOF
```

### 3. Weight headings as a separate field

A page whose `##` heading names the thing must outrank a page that repeats a common word
in body text. Fold a boost into the term frequency at load rather than scoring twice:

```rust
// title + every `##` line, counted at HEAD_BOOST extra tf units
const HEAD_BOOST: u16 = 4;   // a single heading mention outweighs a few body repeats
```

Do not keep the heading frequencies as a second stored map after folding them in — that is
pure resident memory for no scoring benefit.

### 4. Strip YAML frontmatter before indexing

Frontmatter keys become the highest-df terms in the entire corpus and crowd out content in
every query. Measured: `pack` df 3779, `updated` 3776, `slug` 3774 of 3792 documents — the
six most-common terms in the index were all metadata keys. Remove a block only when it
opens on line 1 and closes on its own `---`; leave documents with no frontmatter intact.

### 5. Skip stopwords by df RATIO, gated on corpus size

A term in most documents contributes ~0 after BM25 but still forces scoring of every
posting. Filter it — but **ratios are meaningless on a tiny corpus**: below ~50 documents
every term looks like a stopword, and an absolute idf floor silently disables search
entirely (three fixture tests went red on exactly this). Gate the filter on `docs.len()`.

### 6. Precompute length normalisation

`K1 * (1 - B + B * len / avg_len)` is constant per document. Computing it inside the
posting loop costs a division per (term × document) touched.

### 7. Anchor on the rarest term, with a fallback

Scoring every posting of every term is what makes natural-language questions slow: one
four-word question scored ~1,900 documents for words that carried no signal. Restrict
scoring to the candidate set of the rarest query term.

Two rules make this safe:

- **Fall back when the anchor set is smaller than `limit`** (or empty). A too-selective
  anchor returns nothing for odd queries; scoring normally keeps them working.
- **Membership must be a stamp array, not `Vec::contains`.** The obvious implementation is
  O(n) per posting and makes the optimisation slower than the code it replaced. Use a
  reusable `Vec<u32>` of generation marks, exactly like the score buffer.

### 8. Bound the excerpt scan

The excerpt builder is usually the largest remaining per-hit cost — measured, top-1 cost
31 µs against top-5 at 175 µs on the same query, i.e. the scoring was cheap and the
per-hit excerpt walk dominated. Cap the scan (`const SCAN: usize = 8000`) and search the
opening prose only; an appendix 40 KB down does not need to be walked to place a window.

### 9. UTF-8 slicing will panic — and this corpus is full of em dashes

A window built with `&lower[i..i + W]` panics with `byte index N is not a char boundary`
on any page with a multi-byte character at the edge. This is not an edge case: em dashes,
accented names and typographic quotes are the norm in hand-written prose. Use
floor/ceil char-boundary helpers and keep a regression test whose fixture contains a
multi-byte character inside the window.

```rust
fn floor_boundary(s: &str, mut i: usize) -> usize {
    if i >= s.len() { return s.len(); }
    while i > 0 && !s.is_char_boundary(i) { i -= 1; }
    i
}
```

### 10. Lowercase once, at the boundary

A `tokenize(&str) -> Iterator<&str>` that deliberately does no allocation must be fed
already-lowercased text. The failure is silent and total: documents are indexed from raw
text (`# Title` → `Title`) while queries are lowercased (`title`), so **every capitalised
heading word in the corpus is unfindable**. Fold case once per document at load and once
per query; test by querying a lowercase word for a fixture heading you wrote capitalised.

### 11. Deterministic ties

Sort by `(score desc, path asc)`. Hash order makes the same query return different
orderings between runs, which looks like flakiness in a live bot's citations.

### 12. What the tests must prove

Five tests cover the model above; each maps to a way the implementation can be inert:

| Test | Property |
|---|---|
| rare term outranks common term | idf is actually applied |
| skip dirs not indexed | metadata/raw trees stay out |
| empty / punctuation query returns empty | no panic, no full-corpus dump |
| ties break on path | determinism |
| excerpt never slices mid-codepoint | the UTF-8 guard fires |

**A fixture keyed on `process::id()` alone is shared between parallel tests.** Tests in one
binary share the pid, so whichever finishes first deletes the temp directory out from under
the survivor, which then fails on a file it just created. Add a per-call counter:

```rust
static N: AtomicU64 = AtomicU64::new(0);
let n = N.fetch_add(1, Ordering::Relaxed);
let dir = temp_dir().join(format!("idx-{}-{}", process::id(), n));
```

### 13. Check the corpus before blaming the ranker

When a query returns the wrong page, compute df for its terms **first**. Measured: three
queries ranked "badly" against an index whose ranking was correct — the terms (`elythia`,
`thoraxis`) appeared in **zero** of 3,640 pages because that subject had no content yet.
The index was fine; the corpus was empty for that topic. Two lines of df output distinguish
"ranker broken" from "nothing to find", and they lead to opposite work.

### 14. Wiring it in is a separate, gated change

A new index module that nothing calls changes nothing. Replacing the live ranker alters
what a public bot tells players, so it ships as a candidate with independent review and
owner authority — not as a drive-by import swap. State readiness honestly until then: a
`check` command that reports the corpus count as 0 because `NYX_WIKI_PATH` is unset on a
dev host is the gate working, not a defect.

---

# Scripts

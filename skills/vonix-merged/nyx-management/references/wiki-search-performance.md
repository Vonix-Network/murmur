# Wiki search performance (measured ~25x)

Depth behind the SKILL.md rule "precision-first — rank only a bounded candidate set".

## Symptom

One-lookup turns felt slow: `vonix_wiki_search` took **107–2484 ms** while
`vonix_mod_search` / `item` / `recipe` were **6–47 ms**.

## Root cause was the QUERY SHAPE, not the backend or the network

- The search ran an **OR tsquery with `ts_rank` over the whole body of every matching
  row**. A common word ("create") matched **3,512 of 3,633 rows**, and each row
  rebuilt its tsvector to be ranked — **6,903 buffers, ~1.7 s**, with the planner
  choosing a Seq Scan because 97% of the table matched.
- A **stored `tsv` generated column did NOT help** — buffers went UP to 6,903. The
  cost is ranking thousands of rows, not obtaining their tsvectors. Do not reach for
  it first.

## Fix that worked — precision-first, rank only a bounded set

1. ranked `AND` tsquery (**85 buffers** vs 6,903; also more precise);
2. recall fill from a bounded candidate set (`LIMIT 400` inner) **that is still
   ranked** — an unranked fill ordered by recency silently returns
   recent-but-irrelevant rows (caught in review: "luck stat" returned the
   getting-started page instead of the luck page);
3. substring fallback, backed by a **pg_trgm** GIN index on `lower(title)` /
   `lower(body_markdown)` (that path was a Seq Scan at 30 ms).

Result: **7–24 ms per search**, 113 ms for 7 lookups, and *better* relevance than
before.

## Contract

Always re-check relevance after a speed change — this is a search-ranking edit, not
just an index tweak.

- `tests/measure_lookup.py` times the real client.
- `tests/check_wiki_quality.py` asserts the know-hard queries still return content.

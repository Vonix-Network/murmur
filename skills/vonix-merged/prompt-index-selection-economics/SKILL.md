---
name: prompt-index-selection-economics
description: Use when a prompt injects a large item index.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/prompt-index-selection-economics sha256:1eb196d3650dc8f9; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Prompt-index selection economics

## When to Use

Use when a turn's system prompt injects an index of selectable items — skills, tools, documents,
capabilities — and the model must choose which to load. Also use when someone reports that the
agent "has the capability but does not use it", or before optimising prompt size.

## Reach and selection are different problems, and fixing one can worsen the other

Making more items visible is a reach fix. It does not make the model choose better, and it can
make choice worse: a library that grew from 59 to 357 reachable items left **292 of 357 (82%)
appearing as a bare name with no description**, because the per-category row cap collapsed every
oversized category into a names-only line. The description is the only signal the model has to
judge relevance, so on those 292 it was choosing by name alone.

Measure both, separately:

```bash
# reach: what the loader admits — drive the real API, never a directory walk
cargo run --quiet -p <crate> --example roots_probe     # prints active/optional counts
# selection: how many entries reach the prompt WITH a description
python3 - <<'PY'
# group entries by category, count how many exceed the row cap
PY
```

A count of items is a reach claim. A count of items carrying a description is a selection claim.
Report them as two numbers or you will ship "357 skills available" while the model guesses.

## Rank against the turn, keep the byte budget constant

Category-ordered indexes describe whatever sorts first alphabetically, which is unrelated to the
turn. Rank instead, and hold the budget with a measured ceiling rather than an estimate:

1. Render the **query-free** block and take its byte length as the limit.
2. Score candidates against the turn's own text — case-insensitive token overlap on
   name/description/tags, with weights `name > tag > description`, deterministic tie-break by
   category then name. Pure function, no model call, no regex engine, no new dependency.
3. Promote one candidate at a time, keeping it only if the **rebuilt real block** still fits.
4. Leave the remainder as names-only lines.

The result is a block that never grows and usually shrinks slightly, while the items that matter
carry their descriptions. Measured on one live library: top-5 description coverage went from
**3/30 to 30/30** across sample queries, with every warm block at or under the cold ceiling.

**Never drop an item to save bytes.** A truncated index reads to the model as *that item does not
exist*, which is worse than a name without a description. Keep the dropped/refused count line and
name every withheld item.

## Plumb the query or do not rank

A block assembled before the turn runs has no ambient "current message". Thread the text as an
argument from the call sites that actually have it, and keep a query-free render as the fallback
so a caller that cannot supply text gets today's behaviour rather than a borrowed query from
another turn.

```bash
# every caller that builds the prompt must be enumerated, not just the HTTP path
grep -rn 'skills_block_for_registry\|run_chat\|runner_for_query' src/ | grep -v test
```

Ranking against nothing — a cached last message, an empty string labelled as the query — is worse
than not ranking, because the ordering looks intentional and is arbitrary.

## Gate the ranking against the query-free render

Two properties are gate-able without a model:

- **Coverage**: a query naming an item surfaces that item's description. Mutation-prove by
  replacing the ranking branch with the baseline block and watching the test fall back to
  `[names only]`.
- **Ceiling**: the ranked block never exceeds the query-free block, and no item disappears.
  Assert both across several queries in one test.

A ranking test that only checks ordering passes while every description is still missing.
Assert the thing the operator complained about.

## Pitfalls

- **Do not measure prompt size and call it token savings.** Bytes are not billed tokens, cache
  hits, or latency. Report the measured block bytes and say what they are.
- **Per-category caps interact with totals.** A cap chosen to keep one category readable becomes
  a global description budget when most categories exceed it. Compute coverage across the whole
  index, not per category.
- **A corpus-wide description-length rule is a selection fix, not a cosmetic one.** Over-long
  descriptions consume the budget that would have described three other items.
- **The exception case is real**: a library where *every* category exceeds the cap has no cheap
  rows to fund promotion. Give it an explicit bounded allowance and document that it is the
  fallback, rather than letting the ranked render silently equal the baseline.

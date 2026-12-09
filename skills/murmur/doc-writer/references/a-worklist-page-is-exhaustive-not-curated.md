<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## A work-list page is exhaustive, not curated

When a reader asks *what is in the next release*, the answer is the complete set. A
shortlist is not a summary of that set — it reads as the set.

- **List 100% of what you know**, including items that are large, embarrassing, or
  unlikely to land. Group them (destructive / correctness / output / missing
  features / architecture) so 60 items stay navigable, but do not drop any to keep
  the page short.
- **Include absent capabilities, not just defects.** A gap against a reference
  implementation ("that tool sends results as client packets; we render to chat and
  have no such path") is roadmap content. Enumerate them — they are invisible to a
  bug-only list and are usually the largest category.
- **State plainly that not all of it will land.** Completeness of the list is not a
  commitment to a release. Say so, or the page becomes a promise.
- **Give each item a workaround if one exists.** "Always pass `r:#global` until this
  is fixed" turns a defect into something an operator can live with this week.

### One detail page, not a summary card plus a detail page

When the same list appears in two places it drifts. Put the full list on its own
page and have the summary surface **link** to it with a count that is computed from
the same data — never hand-maintained. A card claiming "6 planned" beside a page
listing 63 is a documentation defect that erodes trust in every other number.

Corollary: if the owner asks for something to live "in the docs, as its own page",
move it rather than duplicating it, and remove the old copy in the same change.

### Scan-first, not read-through

A long work list written as prose is technically complete and practically unreadable.
The owner's complaint on a 63-item page was not that it was missing things — it was
that it was exhausting to read.

Convert it to tables keyed on the question the reader is asking:

| Instead of | Write |
|---|---|
| A paragraph per fixed item explaining what it used to do | `\| Command \| Was \| Now \|` — three columns, one row per command |
| Prose describing a behaviour change | `\| Was \| Now \|` |
| A feature list | A table grouped by what the operator touches (containers / entities / blocks / music) |
| A wall of open items | One table with an **"effect on you"** column |

Put a **counts table at the top** (fixed / open / commits / anything else that moves)
so the reader gets the state in two seconds and can stop reading if that is all they
needed.

### Separate "we tried and failed" from "nobody was assigned it"

An "open items" list that mixes these two is a lie in both directions: it implies the
team attempted work that was never scoped, and it hides work that genuinely came back
short.

Before publishing an open list, check each item against the actual mandate:

```bash
grep -l '<item>' <the-lane-or-task-document>   # was it ever in scope?
```

Then label them differently — **attempted, incomplete** versus **not yet started**.
When the owner asks "why is there still so much open", the honest answer is often
"most of it was never assigned", and that is a finding about the plan, not about the
work. Publishing the merged list invites the question and then cannot answer it.

Same discipline for the reverse error: an item that moved because a different lane
picked it up must leave the open list in the same edit. A stale open row reads as a
failure that did not happen.

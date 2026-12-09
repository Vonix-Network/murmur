<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 2b: one disposition, N consumers — never re-test a decision at each emit site

Whether a record earns a page, a table row, or nothing is a **single decision** that several
consumers must agree on: the page emitter, the pack/section index, the appendix or summary
page, and every cross-reference list. Writing the test separately at each site produces
objects that are **generated but referenced nowhere** — the hardest class of defect to see,
because every individual file is valid and only the graph is broken.

This cost three consecutive review rounds on one corpus, each time as a fresh instance:

| Round | Symptom | Why it recurred |
|---|---|---|
| 1 | 48 pages with zero inbound links | index filtered on one predicate, emitter on another |
| 2 | 2 pages written but listed nowhere | the *fix* was applied to the table builder only, leaving the emitter on the old rule |
| 3 | 3 mods in an accounting gap (`141` claimed, `138` reconciled) | the manifest still used the legacy filter after the emit path moved |

```python
# compute ONCE, then every consumer reads the map
disposition = {}
for mid in subjects:
    if internal(mid):          disposition[mid] = "omit"
    elif has_real_signal(mid): disposition[mid] = "page"
    else:                      disposition[mid] = "table"

# page emitter, index, appendix, chapter lists -> all keyed off disposition[mid]
```

- **Patching one consumer is the bug.** When a review reports a record that is generated but
  unreachable, grep for every place the same predicate is expressed before editing one of
  them. If you cannot point at the single function that decides, that absence IS the defect.
- **Make the manifest reconcile arithmetically.** Emit `standalone + table + omitted` next to
  the claimed total and require them to be equal. A manifest that states `distinct_ids: 141`
  while its own subsets sum to 138 is a countable lie that a reviewer will find.
- **A library can carry real content.** An "internal" namespace is not automatically silent:
  a scripting loader shipped items that five quest objectives required by id, so omitting it
  before checking signal dropped it from the chapters that needed it. Test signal first,
  then fall back to the internal list — not the reverse.

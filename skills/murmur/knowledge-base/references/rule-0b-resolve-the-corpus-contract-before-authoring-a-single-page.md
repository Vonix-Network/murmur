<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 0b: resolve the CORPUS CONTRACT before authoring a single page

"Build a wiki" / "the pack needs docs" is not a request for a new markdown tree. It is a
request for content in **the knowledge layer that already exists**, to that layer's own rules.
Before writing any page, resolve three things and quote them back in your plan:

```bash
# 1. Where is the corpus, and does it state its own schema?
ssh <host> 'ls /opt/<agent>/wiki; cat /opt/<agent>/wiki/SCHEMA.md'   # read it, do not skim
# 2. What is the retrieval store, and is it the same thing as the tree?
grep -rn '<articles_table>' /opt/<agent>/ /root/*.py | head
# 3. Does the subject already exist as a row you must attribute to?
psql -tAc "select id,name from mc_servers where name ilike '%<pack>%'"
```

- **An artifact that does not match the corpus schema is not the deliverable.** A generic
  markdown page with no frontmatter, wrong directory, and off-taxonomy tags will never be
  retrieved, and presenting it as "the wiki" is a factual error the owner will catch. Read
  `SCHEMA.md` (or the equivalent) and the existing `index.md`/`log.md` first, then build to it
  exactly: filename convention, required frontmatter keys, the allowed `type` set, the tag
  taxonomy, wikilink minimums, per-type directory layout.
- **The tree and the search index are two separate writes.** Content present in the markdown
  tree but absent from the retrieval table returns zero hits; the reverse is invisible to
  humans. Plan for both, and installers that do only one are the reason a "complete" corpus
  answers nothing.
- **Target the subject's existing row.** If the pack/server already has an id, every page and
  row must carry it (`related_mc_server_id` and friends). Unattributed content is
  unfindable even when it exists. Never insert a duplicate subject row to avoid joining to
  the real one.
- **A new pack/tag namespace is a schema edit, not a side effect.** When the taxonomy is
  closed, registering the new pack tag inside `SCHEMA.md` is part of the change set and
  belongs in the plan and the review, not in a silent append.
- **Version pins come from the live row, not from the archive you downloaded.** If the corpus
  attributes content to a server row carrying `1.1.4`, a page quoting `1.1.3` is a stale claim
  even when 1.1.3 is what you happen to have unpacked. Diff your source against the row and
  say which one you used.
- **Only then** fall back to Rule 2 extraction. If no corpus exists and you are genuinely
  inventing one, say so explicitly and get that decision acknowledged before generating pages.

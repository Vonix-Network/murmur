<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Existing prose is a claim, not a source

When rewriting or extending docs for a project that already has them, the old
text is the **least** reliable input you have. It was written from an earlier
state, and every claim in it is unattributed. Treat a rewrite as an audit: extract
each fact class from its authoritative artifact and let the prose disagree.

Extract in this order, and route each to the file that actually decides it:

| Fact class | Authoritative artifact | Prose gets it wrong by |
|---|---|---|
| Commands, aliases, argument shapes | The command registration / dispatcher tree | Documenting options that were removed or never shipped |
| Permission nodes | The node registry enum, not the permission doc | Inventing nodes that appear nowhere in code |
| Filter/query tokens | The parser's prefix switch and alias maps | Claiming a prefix or flag the parser rejects |
| Action types and ids | The action-type enum, carrying stable db ids | Reordering or renaming; ids are schema, not labels |
| Config keys, defaults, ranges | The config record + its validator | Copying an older default; missing validation constraints |
| Reload vs restart behaviour | The reload method's own diff logic | Assuming a key is hot-swappable because the others are |
| Schema version, tables, columns | The schema class / migration list | Stale version number and columns |
| Artifact names and counts | The release's actual asset list, not a README table | A count that drifted when a cell was added |
| Runtime file paths | The code that resolves them | `.log` vs `.log.jsonl`, wrong subdirectory |

**Grep the registry for every node/flag/token you intend to document before
writing it**, and delete any you cannot find. A permission node invented to fill
a sensible-looking table is indistinguishable from a real one on the page and
costs an operator an afternoon of `/lp` debugging. When a documented feature is
absent from source, say so in the report — do not silently drop it, because the
old docs are still being read by someone.

A stable identifier is not documentation trivia: action-type ids, schema
versions, and permission strings are wire/schema contract. Cross-check them
against the enum or migration list, never against prose.

<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Citation de-duplication

Maintain one global reference registry keyed by stable IDs. Documents/sections/blocks cite IDs, not repeated URL objects. Resolve references in first-seen order for each document:

```ts
const ids = collectReferenceIds(doc); // document -> sections -> blocks
const refs = resolveReferences(ids, WIKI_REFERENCES);
```

The reader should show numbered inline citations and one source entry per unique ID. Keep source paths/URLs and a concise note in the registry. Never put credential values in reference metadata.

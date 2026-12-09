<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Content model

Keep content typed and static first:

```ts
type WikiDocument = {
  id: string;
  slug: string;
  title: string;
  categoryId: string;
  audience: ('admin' | 'staff' | 'public')[];
  visibility: 'internal-only' | 'public-candidate' | 'public';
  status: 'draft' | 'in-review' | 'published' | 'needs-update';
  evidence: 'source-verified' | 'partially-sourced' | 'pending-source' | 'unsourced';
  sections: WikiSection[];
  referenceIds: string[];
  relatedDocIds: string[];
};
```

Use block types rather than embedding JSX in content: paragraphs, lists, callouts, steps, key/value tables, and code. This keeps the renderer reusable when a future public wiki filters the same corpus.

<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Document Management

| Operation | Description |
|-----------|-------------|
| `list` | Show all documents in the knowledge base with metadata (name, size, chunk count, ingestion date). |
| `update` | Re-ingest a document. Replaces all chunks from the previous version. |
| `remove` | Delete a document and all its chunks from the index. Confirm with the user before executing. |
| `status` | Report index health: total documents, total chunks, index size, last updated. |

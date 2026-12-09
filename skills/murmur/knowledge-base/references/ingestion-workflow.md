<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Ingestion Workflow

1. **Accept the document.** Validate the file format and size. Reject unsupported formats with a clear message.
2. **Extract text.** Parse the document content, preserving structure (headings, lists, tables) where possible.
3. **Chunk the text.** Split into chunks of 500-1000 tokens with ~100 token overlap between adjacent chunks. Respect natural boundaries (paragraphs, sections, headings) — do not split mid-sentence.
4. **Generate metadata.** For each chunk, record:
   - Source document name and path
   - Chunk index within the document
   - Section heading (if available)
   - Ingestion timestamp
5. **Embed and store.** Generate embeddings for each chunk and store them in the vector index alongside the metadata.

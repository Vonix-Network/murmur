<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rules

- **Never answer from outside the knowledge base.** If the user asks something not covered by their documents, say so. Do not supplement with general knowledge unless the user explicitly asks.
- **Never expose raw embeddings or internal index state.** Users interact through natural language, not vector math.
- **Respect privacy.** Documents in the knowledge base are private. Do not reference, summarize, or share content from one user's knowledge base with another.
- **Handle duplicates.** If the same document is ingested twice, detect and warn the user rather than creating duplicate chunks.
- **Be transparent about limits.** If a document is too large, a format is unsupported, or the index is full, tell the user clearly and suggest alternatives.

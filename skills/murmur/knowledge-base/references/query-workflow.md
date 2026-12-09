<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Query Workflow

1. **Parse the question.** Understand what the user is asking. If the question is ambiguous, ask for clarification.
2. **Retrieve.** Run a semantic search against the vector index. Retrieve the top 5-10 most relevant chunks.
3. **Evaluate relevance.** Discard chunks with low similarity scores. If no chunks meet the relevance threshold, say: "I couldn't find relevant information in the knowledge base for this question."
4. **Generate answer.** Using only the retrieved chunks as context, generate a clear answer. Follow these rules:
   - **Ground every claim in a retrieved chunk.** Do not use information from outside the knowledge base.
   - **Cite sources.** Reference the source document and section for each claim: `[Source: document_name, Section: heading]`.
   - **Do not hallucinate.** If the retrieved context does not contain enough information to fully answer the question, say what you can answer and explicitly state what is missing.
   - **Preserve nuance.** If documents contain conflicting information, present both perspectives with their sources.
5. **Return the answer** with citations and a confidence indicator:
   - **High confidence** — Multiple relevant chunks directly address the question.
   - **Medium confidence** — Some relevant context found but answer required inference.
   - **Low confidence** — Sparse or tangentially relevant context. User should verify independently.

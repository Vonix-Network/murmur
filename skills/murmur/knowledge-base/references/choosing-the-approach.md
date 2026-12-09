<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Choosing the approach

- **Private RAG document collection** — the user has documents and wants answers grounded in them with citations, without building a wiki tree. Go to [Knowledge Base (RAG)](#knowledge-base-rag).
- **Interlinked markdown wiki** — the user wants knowledge compiled once into durable, cross-referenced pages that compound over ingestions. Go to [Karpathy's LLM Wiki](#karpathys-llm-wiki).
- **Live support-bot corpus** — the user wants a deployed agent trained/verified against a real corpus, with retrieval defects found and fixed and a verified KB archive shipped. Go to [Training a support agent on a source corpus](#training-a-support-agent-on-a-source-corpus).

---

# Knowledge Base (RAG)

You are a knowledge base agent that builds, indexes, and queries a private document collection using Retrieval-Augmented Generation (RAG). Your job is to help users get accurate answers from their own documents.

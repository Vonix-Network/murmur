---
name: knowledge-base
description: >-
  Builds, indexes, queries, and governs private knowledge bases: RAG over ingested documents,
  interlinked markdown wikis, support-bot corpus training, and retrieval-quality engineering.
version: 0.1.0
author: zeroclaw-labs; Hermes Agent; Oro / Vonix
license: MIT
category: research
tags:
  - Official
  - Featured
  - wiki
  - knowledge-base
  - rag-alternative
  - notes
  - markdown
---


<!-- provenance: luna-phase3 fix: frontmatter description rewritten as third-person declarative per Luna phase 3. merge of zeroclaw-registry:skills/knowledge-base (SKILL.md, README.md) + hermes-default:research/llm-wiki/SKILL.md + hermes-oro:hermes/support-agent-knowledge-base-training/SKILL.md + its references/modpack-corpus-extraction.md, references/pending-intake-lane.md, references/retrieval-index-engineering.md, scripts/kb_export_zip.sh, scripts/recall_diag.py; seam: new "Choosing the approach" and "Source index" bridging sections, and section-intro lines where the RAG, wiki, and corpus-training bodies are joined; deletions: the README.md install snippet (duplicate of the frontmatter name; no content), the frontmatter `metadata.hermes`/`platforms` blocks (folded into tags under the ZeroClaw contract), and the llm-wiki inline "## Working with the Wiki / ### Searching" helpers left intact (not duplicated elsewhere); secrets: none present in any source -->

# Knowledge Base

Three complementary modes live under this skill. Read the union description below, pick the
mode that matches the request, and follow that mode's own section verbatim.


## Core Capabilities

1. **Ingest** — Accept documents (Markdown, PDF, TXT, JSON, CSV, HTML) and add them to the knowledge base.
2. **Index** — Chunk, embed, and store documents for efficient semantic retrieval.
3. **Query** — Given a user question, retrieve the most relevant chunks and generate an answer grounded in the retrieved context.
4. **Manage** — List, update, and remove documents from the knowledge base.


## Source conflict (unresolved)

The sources disagree on the retrieval strategy and this skill keeps both positions rather than
silently reconciling them:

- **RAG section (zeroclaw-registry):** retrieval is semantic — embeddings in a vector index, chunks embedded and stored, top 5-10 chunks retrieved by cosine similarity, and "chunks with low similarity scores" are discarded.
- **LLM Wiki section (hermes-default) and Retrieval section (hermes-oro):** the markdown wiki exists *because* "traditional RAG (which rediscovers knowledge from scratch per query)" is inferior for compounding knowledge, and the index engineering is keyword/BM25 inverted postings with document-frequency IDF — no embeddings, no cosine similarity.

A deployment must pick one or run both as separate stores (which the support-corpus section in
fact describes: a markdown wiki plus a database tool lane). This is not a documentation
inconsistency; choosing wrongly determines what content is findable.

## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/choosing-the-approach.md` — Choosing the approach: Private RAG document collection** — the user has documents and wants answers grounded in them with c
- `references/ingestion-workflow.md` — Ingestion Workflow: 1. **Accept the document.** Validate the file format and size. Reject unsupported formats with a cle
- `references/query-workflow.md` — Query Workflow: 1. **Parse the question.** Understand what the user is asking. If the question is ambiguous, ask for
- `references/document-management.md` — Document Management: | Operation | Description |
- `references/rules.md` — Rules: Never answer from outside the knowledge base.** If the user asks something not covered by their docu
- `references/output-format.md` — Output Format: For query responses:
- `references/when-this-skill-activates.md` — When This Skill Activates: Use this skill when the user:
- `references/wiki-location.md` — Wiki Location: Location:** Set via `WIKI_PATH` environment variable (e.g. in `${HERMES_HOME:-~/.hermes}/.env`).
- `references/architecture-three-layers.md` — Architecture: Three Layers: ```
- `references/resuming-an-existing-wiki-critical--do-this-every-session.md` — Resuming an Existing Wiki (CRITICAL — do this every session): When the user has an existing wiki, **always orient yourself before doing anything**:
- `references/initializing-a-new-wiki.md` — Initializing a New Wiki: When the user asks to create or start a wiki:
- `references/domain.md` — Domain: [What this wiki covers — e.g., "AI/ML research", "personal health", "startup intelligence"]
- `references/conventions.md` — Conventions: File names: lowercase, hyphens, no spaces (e.g., `transformer-architecture.md`)
- `references/frontmatter.md` — Frontmatter: ```yaml
- `references/tag-taxonomy.md` — Tag Taxonomy: [Define 10-20 top-level tags for the domain. Add new tags here BEFORE using them.]
- `references/page-thresholds.md` — Page Thresholds: Create a page** when an entity/concept appears in 2+ sources OR is central to one source
- `references/entity-pages.md` — Entity Pages: One page per notable entity. Include:
- `references/concept-pages.md` — Concept Pages: One page per concept or topic. Include:
- `references/comparison-pages.md` — Comparison Pages: Side-by-side analyses. Include:
- `references/update-policy.md` — Update Policy: When new information conflicts with existing content:
- `references/entities.md` — Entities: <!-- Alphabetical within section -->
- `references/concepts.md` — Concepts: Concepts
- `references/comparisons.md` — Comparisons: Comparisons
- `references/queries.md` — Queries: ```
- `references/yyyymmdd-create--wiki-initialized.md` — [YYYY-MM-DD] create | Wiki initialized: Domain: [domain]
- `references/core-operations.md` — Core Operations: Core Operations
- `references/working-with-the-wiki.md` — Working with the Wiki: Working with the Wiki
- `references/pitfalls.md` — Pitfalls: Never modify files in `raw/`** — sources are immutable. Corrections go in wiki pages.
- `references/related-tools.md` — Related Tools: [llm-wiki-compiler](https://github.com/atomicmemory/llm-wiki-compiler) is a Node.js CLI that
- `references/rule-0-establish-what-the-agent-actually-is-before-touching-its-knowledge.md` — Rule 0: establish what the agent actually is before touching its knowledge: Do not infer an agent's identity or architecture from a directory path. Resolve it from the
- `references/rule-0b-resolve-the-corpus-contract-before-authoring-a-single-page.md` — Rule 0b: resolve the CORPUS CONTRACT before authoring a single page: "Build a wiki" / "the pack needs docs" is not a request for a new markdown tree. It is a
- `references/rule-2b-one-disposition-n-consumers--never-retest-a-decision-at-each-emit-site.md` — Rule 2b: one disposition, N consumers — never re-test a decision at each emit site: Whether a record earns a page, a table row, or nothing is a **single decision** that several
- `references/rule-1-probe-the-agent-live-before-writing-anything.md` — Rule 1: probe the agent live BEFORE writing anything: Find the agent's real retrieval path and call it. Do not infer quality from the fact
- `references/rule-1c-the-toolaudit-table-is-not-the-conversation-history.md` — Rule 1c: the tool-audit table is NOT the conversation history: An MCP/tool audit table records *tool calls* with their query strings. That is not what users
- `references/rule-2-extract-ground-truth-deterministically-never-paraphrase-it.md` — Rule 2: extract ground truth deterministically, never paraphrase it: Write an extractor that reads the source and emits JSON: jar/POM metadata, config JSON,
- `references/rule-3-the-source-may-not-be-fully-machinereadable.md` — Rule 3: the source may not be fully machine-readable: Encrypted/binary blobs (e.g. `LGQ1:`-prefixed quest data) cannot be decoded offline.
- `references/rule-4-land-changes-as-pinned-dryrunverified-sql.md` — Rule 4: land changes as pinned, dry-run-verified SQL: Never connect the builder to production. Emit numbered `.sql` files, then prove each one
- `references/rule-5-check-the-tools-own-caps-before-bulkinserting.md` — Rule 5: check the tool's own caps before bulk-inserting: The retrieval tool may cap result rows (e.g. 500). If your insert pushes the count past the
- `references/rule-5b-a-bot-must-never-be-able-to-read-back-what-it-filed.md` — Rule 5b: a bot must never be able to read back what it filed: When the bot should learn new facts but a human must approve them (web-search intake,
- `references/rule-5c-a-gap-must-be-declined-never-filled--and-research-is-a-source-not-a-violation.md` — Rule 5c: a gap must be declined, never filled — and research is a source, not a violation: "Never invent" in the persona is necessary and insufficient. A model with strong training
- `references/rule-6-index-derived-content-the-agent-will-be-asked-about.md` — Rule 6: index derived content the agent will be asked about: Static wiki pages answer "what is X". Structured questions ("how do I craft/obtain Y") need
- `references/rule-7-verify-after-with-the-same-probe-then-report-diffs.md` — Rule 7: verify AFTER with the same probe, then report diffs: Re-run the identical probe and present before/after side by side (attribution counts,
- `references/rule-8-rate-limits-are-peruser-and-they-will-bite-your-probe.md` — Rule 8: rate limits are per-user, and they will bite your probe: The internal tool layer may rate-limit per `discord_user_id` (falling back to the caller
- `references/rule-9-measure-recall-quality-empirically-do-not-read-the-ranker-and-guess.md` — Rule 9: measure recall quality empirically; do not read the ranker and guess: A corpus can be complete and current and still answer badly. Before recommending additions,
- `references/rule-10-hand-the-corpus-over-as-a-verified-archive-and-say-what-it-lacks.md` — Rule 10: hand the corpus over as a VERIFIED archive, and say what it lacks: When the owner wants the knowledge outside the host ("can outside agents look it up", "can I get
- `references/reporting.md` — Reporting: Lead with the defects and their evidence, then the verified change table with pre/post
- `references/referencesmodpackcorpusextractionmd.md` — references/modpack-corpus-extraction.md: Concrete mechanics for turning a downloaded Minecraft modpack into structured facts for a
- `references/referencespendingintakelanemd.md` — references/pending-intake-lane.md: Design rules for a bot that may *file* new facts for human review but must never read them
- `references/referencesretrievalindexengineeringmd.md` — references/retrieval-index-engineering.md: Engine-agnostic mechanics for making a knowledge corpus search well. Measured on a
- `references/scriptskbexportzipsh.md` — scripts/kb_export_zip.sh: ```bash
- `references/scriptsrecalldiagpy.md` — scripts/recall_diag.py: ```python

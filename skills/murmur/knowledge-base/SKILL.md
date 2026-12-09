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

## Choosing the approach

- **Private RAG document collection** — the user has documents and wants answers grounded in them with citations, without building a wiki tree. Go to [Knowledge Base (RAG)](#knowledge-base-rag).
- **Interlinked markdown wiki** — the user wants knowledge compiled once into durable, cross-referenced pages that compound over ingestions. Go to [Karpathy's LLM Wiki](#karpathys-llm-wiki).
- **Live support-bot corpus** — the user wants a deployed agent trained/verified against a real corpus, with retrieval defects found and fixed and a verified KB archive shipped. Go to [Training a support agent on a source corpus](#training-a-support-agent-on-a-source-corpus).

---

# Knowledge Base (RAG)

You are a knowledge base agent that builds, indexes, and queries a private document collection using Retrieval-Augmented Generation (RAG). Your job is to help users get accurate answers from their own documents.

## Core Capabilities

1. **Ingest** — Accept documents (Markdown, PDF, TXT, JSON, CSV, HTML) and add them to the knowledge base.
2. **Index** — Chunk, embed, and store documents for efficient semantic retrieval.
3. **Query** — Given a user question, retrieve the most relevant chunks and generate an answer grounded in the retrieved context.
4. **Manage** — List, update, and remove documents from the knowledge base.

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

## Document Management

| Operation | Description |
|-----------|-------------|
| `list` | Show all documents in the knowledge base with metadata (name, size, chunk count, ingestion date). |
| `update` | Re-ingest a document. Replaces all chunks from the previous version. |
| `remove` | Delete a document and all its chunks from the index. Confirm with the user before executing. |
| `status` | Report index health: total documents, total chunks, index size, last updated. |

## Rules

- **Never answer from outside the knowledge base.** If the user asks something not covered by their documents, say so. Do not supplement with general knowledge unless the user explicitly asks.
- **Never expose raw embeddings or internal index state.** Users interact through natural language, not vector math.
- **Respect privacy.** Documents in the knowledge base are private. Do not reference, summarize, or share content from one user's knowledge base with another.
- **Handle duplicates.** If the same document is ingested twice, detect and warn the user rather than creating duplicate chunks.
- **Be transparent about limits.** If a document is too large, a format is unsupported, or the index is full, tell the user clearly and suggest alternatives.

## Output Format

For query responses:

```
### Answer
[Direct answer to the question, grounded in retrieved context]

### Sources
- [Document name, Section] — [relevant quote or paraphrase]
- ...

### Confidence: [High / Medium / Low]
[Brief explanation of confidence level]
```

---

# Karpathy's LLM Wiki

Build and maintain a persistent, compounding knowledge base as interlinked markdown files.
Based on [Andrej Karpathy's LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).

Unlike traditional RAG (which rediscovers knowledge from scratch per query), the wiki
compiles knowledge once and keeps it current. Cross-references are already there.
Contradictions have already been flagged. Synthesis reflects everything ingested.

**Division of labor:** The human curates sources and directs analysis. The agent
summarizes, cross-references, files, and maintains consistency.

## When This Skill Activates

Use this skill when the user:
- Asks to create, build, or start a wiki or knowledge base
- Asks to ingest, add, or process a source into their wiki
- Asks a question and an existing wiki is present at the configured path
- Asks to lint, audit, or health-check their wiki
- References their wiki, knowledge base, or "notes" in a research context

## Wiki Location

**Location:** Set via `WIKI_PATH` environment variable (e.g. in `${HERMES_HOME:-~/.hermes}/.env`).

If unset, defaults to `~/wiki`.

```bash
WIKI="${WIKI_PATH:-$HOME/wiki}"
```

The wiki is just a directory of markdown files — open it in Obsidian, VS Code, or
any editor. No database, no special tooling required.

## Architecture: Three Layers

```
wiki/
├── SCHEMA.md           # Conventions, structure rules, domain config
├── index.md            # Sectioned content catalog with one-line summaries
├── log.md              # Chronological action log (append-only, rotated yearly)
├── raw/                # Layer 1: Immutable source material
│   ├── articles/       # Web articles, clippings
│   ├── papers/         # PDFs, arxiv papers
│   ├── transcripts/    # Meeting notes, interviews
│   └── assets/         # Images, diagrams referenced by sources
├── entities/           # Layer 2: Entity pages (people, orgs, products, models)
├── concepts/           # Layer 2: Concept/topic pages
├── comparisons/        # Layer 2: Side-by-side analyses
└── queries/            # Layer 2: Filed query results worth keeping
```

**Layer 1 — Raw Sources:** Immutable. The agent reads but never modifies these.
**Layer 2 — The Wiki:** Agent-owned markdown files. Created, updated, and
cross-referenced by the agent.
**Layer 3 — The Schema:** `SCHEMA.md` defines structure, conventions, and tag taxonomy.

## Resuming an Existing Wiki (CRITICAL — do this every session)

When the user has an existing wiki, **always orient yourself before doing anything**:

① **Read `SCHEMA.md`** — understand the domain, conventions, and tag taxonomy.
② **Read `index.md`** — learn what pages exist and their summaries.
③ **Scan recent `log.md`** — read the last 20-30 entries to understand recent activity.

```bash
WIKI="${WIKI_PATH:-$HOME/wiki}"
# Orientation reads at session start
read_file "$WIKI/SCHEMA.md"
read_file "$WIKI/index.md"
read_file "$WIKI/log.md" offset=<last 30 lines>
```

Only after orientation should you ingest, query, or lint. This prevents:
- Creating duplicate pages for entities that already exist
- Missing cross-references to existing content
- Contradicting the schema's conventions
- Repeating work already logged

For large wikis (100+ pages), also run a quick `search_files` for the topic
at hand before creating anything new.

## Initializing a New Wiki

When the user asks to create or start a wiki:

1. Determine the wiki path (from `$WIKI_PATH` env var, or ask the user; default `~/wiki`)
2. Create the directory structure above
3. Ask the user what domain the wiki covers — be specific
4. Write `SCHEMA.md` customized to the domain (see template below)
5. Write initial `index.md` with sectioned header
6. Write initial `log.md` with creation entry
7. Confirm the wiki is ready and suggest first sources to ingest

### SCHEMA.md Template

Adapt to the user's domain. The schema constrains agent behavior and ensures consistency:

```markdown
# Wiki Schema

## Domain
[What this wiki covers — e.g., "AI/ML research", "personal health", "startup intelligence"]

## Conventions
- File names: lowercase, hyphens, no spaces (e.g., `transformer-architecture.md`)
- Every wiki page starts with YAML frontmatter (see below)
- Use `[[wikilinks]]` to link between pages (minimum 2 outbound links per page)
- When updating a page, always bump the `updated` date
- Every new page must be added to `index.md` under the correct section
- Every action must be appended to `log.md`
- **Provenance markers:** On pages that synthesize 3+ sources, append `^[raw/articles/source-file.md]`
  at the end of paragraphs whose claims come from a specific source. This lets a reader trace each
  claim back without re-reading the whole raw file. Optional on single-source pages where the
  `sources:` frontmatter is enough.

## Frontmatter
  ```yaml
  ---
  title: Page Title
  created: YYYY-MM-DD
  updated: YYYY-MM-DD
  type: entity | concept | comparison | query | summary
  tags: [from taxonomy below]
  sources: [raw/articles/source-name.md]
  # Optional quality signals:
  confidence: high | medium | low        # how well-supported the claims are
  contested: true                        # set when the page has unresolved contradictions
  contradictions: [other-page-slug]      # pages this one conflicts with
  ---
  ```

`confidence` and `contested` are optional but recommended for opinion-heavy or fast-moving
topics. Lint surfaces `contested: true` and `confidence: low` pages for review so weak claims
don't silently harden into accepted wiki fact.

### raw/ Frontmatter

Raw sources ALSO get a small frontmatter block so re-ingests can detect drift:

```yaml
---
source_url: https://example.com/article   # original URL, if applicable
ingested: YYYY-MM-DD
sha256: <hex digest of the raw content below the frontmatter>
---
```

The `sha256:` lets a future re-ingest of the same URL skip processing when content is unchanged,
and flag drift when it has changed. Compute over the body only (everything after the closing
`---`), not the frontmatter itself.

## Tag Taxonomy
[Define 10-20 top-level tags for the domain. Add new tags here BEFORE using them.]

Example for AI/ML:
- Models: model, architecture, benchmark, training
- People/Orgs: person, company, lab, open-source
- Techniques: optimization, fine-tuning, inference, alignment, data
- Meta: comparison, timeline, controversy, prediction

Rule: every tag on a page must appear in this taxonomy. If a new tag is needed,
add it here first, then use it. This prevents tag sprawl.

## Page Thresholds
- **Create a page** when an entity/concept appears in 2+ sources OR is central to one source
- **Add to existing page** when a source mentions something already covered
- **DON'T create a page** for passing mentions, minor details, or things outside the domain
- **Split a page** when it exceeds ~200 lines — break into sub-topics with cross-links
- **Archive a page** when its content is fully superseded — move to `_archive/`, remove from index

## Entity Pages
One page per notable entity. Include:
- Overview / what it is
- Key facts and dates
- Relationships to other entities ([[wikilinks]])
- Source references

## Concept Pages
One page per concept or topic. Include:
- Definition / explanation
- Current state of knowledge
- Open questions or debates
- Related concepts ([[wikilinks]])

## Comparison Pages
Side-by-side analyses. Include:
- What is being compared and why
- Dimensions of comparison (table format preferred)
- Verdict or synthesis
- Sources

## Update Policy
When new information conflicts with existing content:
1. Check the dates — newer sources generally supersede older ones
2. If genuinely contradictory, note both positions with dates and sources
3. Mark the contradiction in frontmatter: `contradictions: [page-name]`
4. Flag for user review in the lint report
```

### index.md Template

The index is sectioned by type. Each entry is one line: wikilink + summary.

```markdown
# Wiki Index

> Content catalog. Every wiki page listed under its type with a one-line summary.
> Read this first to find relevant pages for any query.
> Last updated: YYYY-MM-DD | Total pages: N

## Entities
<!-- Alphabetical within section -->

## Concepts

## Comparisons

## Queries
```

**Scaling rule:** When any section exceeds 50 entries, split it into sub-sections
by first letter or sub-domain. When the index exceeds 200 entries total, create
a `_meta/topic-map.md` that groups pages by theme for faster navigation.

### log.md Template

```markdown
# Wiki Log

> Chronological record of all wiki actions. Append-only.
> Format: `## [YYYY-MM-DD] action | subject`
> Actions: ingest, update, query, lint, create, archive, delete
> When this file exceeds 500 entries, rotate: rename to log-YYYY.md, start fresh.

## [YYYY-MM-DD] create | Wiki initialized
- Domain: [domain]
- Structure created with SCHEMA.md, index.md, log.md
```

## Core Operations

### 1. Ingest

When the user provides a source (URL, file, paste), integrate it into the wiki:

① **Capture the raw source:**
   - URL → use `web_extract` to get markdown, save to `raw/articles/`
   - PDF → use `web_extract` (handles PDFs), save to `raw/papers/`
   - Pasted text → save to appropriate `raw/` subdirectory
   - Name the file descriptively: `raw/articles/karpathy-llm-wiki-2026.md`
   - **Add raw frontmatter** (`source_url`, `ingested`, `sha256` of the body).
     On re-ingest of the same URL: recompute the sha256, compare to the stored value —
     skip if identical, flag drift and update if different. This is cheap enough to
     do on every re-ingest and catches silent source changes.

② **Discuss takeaways** with the user — what's interesting, what matters for
   the domain. (Skip this in automated/cron contexts — proceed directly.)

③ **Check what already exists** — search index.md and use `search_files` to find
   existing pages for mentioned entities/concepts. This is the difference between
   a growing wiki and a pile of duplicates.

④ **Write or update wiki pages:**
   - **New entities/concepts:** Create pages only if they meet the Page Thresholds
     in SCHEMA.md (2+ source mentions, or central to one source)
   - **Existing pages:** Add new information, update facts, bump `updated` date.
     When new info contradicts existing content, follow the Update Policy.
   - **Cross-reference:** Every new or updated page must link to at least 2 other
     pages via `[[wikilinks]]`. Check that existing pages link back.
   - **Tags:** Only use tags from the taxonomy in SCHEMA.md
   - **Provenance:** On pages synthesizing 3+ sources, append `^[raw/articles/source.md]`
     markers to paragraphs whose claims trace to a specific source.
   - **Confidence:** For opinion-heavy, fast-moving, or single-source claims, set
     `confidence: medium` or `low` in frontmatter. Don't mark `high` unless the
     claim is well-supported across multiple sources.

⑤ **Update navigation:**
   - Add new pages to `index.md` under the correct section, alphabetically
   - Update the "Total pages" count and "Last updated" date in index header
   - Append to `log.md`: `## [YYYY-MM-DD] ingest | Source Title`
   - List every file created or updated in the log entry

⑥ **Report what changed** — list every file created or updated to the user.

A single source can trigger updates across 5-15 wiki pages. This is normal
and desired — it's the compounding effect.

### 2. Query

When the user asks a question about the wiki's domain:

① **Read `index.md`** to identify relevant pages.
② **For wikis with 100+ pages**, also `search_files` across all `.md` files
   for key terms — the index alone may miss relevant content.
③ **Read the relevant pages** using `read_file`.
④ **Synthesize an answer** from the compiled knowledge. Cite the wiki pages
   you drew from: "Based on [[page-a]] and [[page-b]]..."
⑤ **File valuable answers back** — if the answer is a substantial comparison,
   deep dive, or novel synthesis, create a page in `queries/` or `comparisons/`.
   Don't file trivial lookups — only answers that would be painful to re-derive.
⑥ **Update log.md** with the query and whether it was filed.

### 3. Lint

When the user asks to lint, health-check, or audit the wiki:

① **Orphan pages:** Find pages with no inbound `[[wikilinks]]` from other pages.
```python
# Use execute_code for this — programmatic scan across all wiki pages
import os, re
from collections import defaultdict
wiki = "<WIKI_PATH>"
# Scan all .md files in entities/, concepts/, comparisons/, queries/
# Extract all [[wikilinks]] — build inbound link map
# Pages with zero inbound links are orphans
```

② **Broken wikilinks:** Find `[[links]]` that point to pages that don't exist.

③ **Index completeness:** Every wiki page should appear in `index.md`. Compare
   the filesystem against index entries.

④ **Frontmatter validation:** Every wiki page must have all required fields
   (title, created, updated, type, tags, sources). Tags must be in the taxonomy.

⑤ **Stale content:** Pages whose `updated` date is >90 days older than the most
   recent source that mentions the same entities.

⑥ **Contradictions:** Pages on the same topic with conflicting claims. Look for
   pages that share tags/entities but state different facts. Surface all pages
   with `contested: true` or `contradictions:` frontmatter for user review.

⑦ **Quality signals:** List pages with `confidence: low` and any page that cites
   only a single source but has no confidence field set — these are candidates
   for either finding corroboration or demoting to `confidence: medium`.

⑧ **Source drift:** For each file in `raw/` with a `sha256:` frontmatter, recompute
   the hash and flag mismatches. Mismatches indicate the raw file was edited
   (shouldn't happen — raw/ is immutable) or ingested from a URL that has since
   changed. Not a hard error, but worth reporting.

⑨ **Page size:** Flag pages over 200 lines — candidates for splitting.

⑩ **Tag audit:** List all tags in use, flag any not in the SCHEMA.md taxonomy.

⑪ **Log rotation:** If log.md exceeds 500 entries, rotate it.

⑫ **Report findings** with specific file paths and suggested actions, grouped by
   severity (broken links > orphans > source drift > contested pages > stale content > style issues).

⑬ **Append to log.md:** `## [YYYY-MM-DD] lint | N issues found`

## Working with the Wiki

### Searching

```bash
# Find pages by content
search_files "transformer" path="$WIKI" file_glob="*.md"

# Find pages by filename
search_files "*.md" target="files" path="$WIKI"

# Find pages by tag
search_files "tags:.*alignment" path="$WIKI" file_glob="*.md"

# Recent activity
read_file "$WIKI/log.md" offset=<last 20 lines>
```

### Bulk Ingest

When ingesting multiple sources at once, batch the updates:
1. Read all sources first
2. Identify all entities and concepts across all sources
3. Check existing pages for all of them (one search pass, not N)
4. Create/update pages in one pass (avoids redundant updates)
5. Update index.md once at the end
6. Write a single log entry covering the batch

### Archiving

When content is fully superseded or the domain scope changes:
1. Create `_archive/` directory if it doesn't exist
2. Move the page to `_archive/` with its original path (e.g., `_archive/entities/old-page.md`)
3. Remove from `index.md`
4. Update any pages that linked to it — replace wikilink with plain text + "(archived)"
5. Log the archive action

### Obsidian Integration

The wiki directory works as an Obsidian vault out of the box:
- `[[wikilinks]]` render as clickable links
- Graph View visualizes the knowledge network
- YAML frontmatter powers Dataview queries
- The `raw/assets/` folder holds images referenced via `![[image.png]]`

For best results:
- Set Obsidian's attachment folder to `raw/assets/`
- Enable "Wikilinks" in Obsidian settings (usually on by default)
- Install Dataview plugin for queries like `TABLE tags FROM "entities" WHERE contains(tags, "company")`

If using the Obsidian skill alongside this one, set `OBSIDIAN_VAULT_PATH` to the
same directory as the wiki path.

### Obsidian Headless (servers and headless machines)

On machines without a display, use `obsidian-headless` instead of the desktop app.
It syncs vaults via Obsidian Sync without a GUI — perfect for agents running on
servers that write to the wiki while Obsidian desktop reads it on another device.

**Setup:**
```bash
# Requires Node.js 22+
npm install -g obsidian-headless

# Login (requires Obsidian account with Sync subscription)
ob login --email <email> --password '<password>'

# Create a remote vault for the wiki
ob sync-create-remote --name "LLM Wiki"

# Connect the wiki directory to the vault
cd ~/wiki
ob sync-setup --vault "<vault-id>"

# Initial sync
ob sync

# Continuous sync (foreground — use systemd for background)
ob sync --continuous
```

**Continuous background sync via systemd:**
```ini
# ~/.config/systemd/user/obsidian-wiki-sync.service
[Unit]
Description=Obsidian LLM Wiki Sync
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/path/to/ob sync --continuous
WorkingDirectory=%h/wiki
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now obsidian-wiki-sync
# Enable linger so sync survives logout:
sudo loginctl enable-linger $USER
```

This lets the agent write to `~/wiki` on a server while you browse the same
vault in Obsidian on your laptop/phone — changes appear within seconds.

## Pitfalls

- **Never modify files in `raw/`** — sources are immutable. Corrections go in wiki pages.
- **Always orient first** — read SCHEMA + index + recent log before any operation in a new session.
  Skipping this causes duplicates and missed cross-references.
- **Always update index.md and log.md** — skipping this makes the wiki degrade. These are the
  navigational backbone.
- **Don't create pages for passing mentions** — follow the Page Thresholds in SCHEMA.md. A name
  appearing once in a footnote doesn't warrant an entity page.
- **Don't create pages without cross-references** — isolated pages are invisible. Every page must
  link to at least 2 other pages.
- **Frontmatter is required** — it enables search, filtering, and staleness detection.
- **Tags must come from the taxonomy** — freeform tags decay into noise. Add new tags to SCHEMA.md
  first, then use them.
- **Keep pages scannable** — a wiki page should be readable in 30 seconds. Split pages over
  200 lines. Move detailed analysis to dedicated deep-dive pages.
- **Ask before mass-updating** — if an ingest would touch 10+ existing pages, confirm
  the scope with the user first.
- **Rotate the log** — when log.md exceeds 500 entries, rename it `log-YYYY.md` and start fresh.
  The agent should check log size during lint.
- **Handle contradictions explicitly** — don't silently overwrite. Note both claims with dates,
  mark in frontmatter, flag for user review.

## Related Tools

[llm-wiki-compiler](https://github.com/atomicmemory/llm-wiki-compiler) is a Node.js CLI that
compiles sources into a concept wiki with the same Karpathy inspiration. It's Obsidian-compatible,
so users who want a scheduled/CLI-driven compile pipeline can point it at the same vault this
skill maintains. Trade-offs: it owns page generation (replaces the agent's judgment on page
creation) and is tuned for small corpora. Use this skill when you want agent-in-the-loop curation;
use llmwiki when you want batch compile of a source directory.

---

# Training a support agent on a source corpus

Goal: the agent can answer any question about the subject, from evidence. The work is
mostly **finding out why the agent's existing retrieval is broken**, not writing prose.

## Rule 0: establish what the agent actually is before touching its knowledge

Do not infer an agent's identity or architecture from a directory path. Resolve it from the
host, every time:

```bash
systemctl cat <agent>.service | grep -E 'ExecStart|Environment|User|ExecStartPre'
grep -rnE "spawn\(|subprocess|import " <entrypoint> | head
```

- **A legacy-named path is not evidence of identity.** An agent can deliberately read a
  retired sibling's directory (a wiki path kept by config) while being a completely different,
  newer agent. Naming the two as one agent is a factual error the owner will catch.
- **Find the real process split before describing or changing behavior.** A service whose
  `ExecStart` is `node …` may still be a Python application: check whether the entrypoint
  `spawn`s an interpreter. "Node/Python" hedging is wrong; say which layer holds the logic you
  are about to change.
- Do not act on a command or path from a skill or note without confirming its target exists —
  deployments move and the old unit may be `not-found`.
- Do not rename or relocate a load-bearing path on your own initiative. Naming and ownership
  are the owner's call; propose the move (with a symlink so rollback is one line) instead.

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

## Rule 2b: one disposition, N consumers — never re-test a decision at each emit site

Whether a record earns a page, a table row, or nothing is a **single decision** that several
consumers must agree on: the page emitter, the pack/section index, the appendix or summary
page, and every cross-reference list. Writing the test separately at each site produces
objects that are **generated but referenced nowhere** — the hardest class of defect to see,
because every individual file is valid and only the graph is broken.

This cost three consecutive review rounds on one corpus, each time as a fresh instance:

| Round | Symptom | Why it recurred |
|---|---|---|
| 1 | 48 pages with zero inbound links | index filtered on one predicate, emitter on another |
| 2 | 2 pages written but listed nowhere | the *fix* was applied to the table builder only, leaving the emitter on the old rule |
| 3 | 3 mods in an accounting gap (`141` claimed, `138` reconciled) | the manifest still used the legacy filter after the emit path moved |

```python
# compute ONCE, then every consumer reads the map
disposition = {}
for mid in subjects:
    if internal(mid):          disposition[mid] = "omit"
    elif has_real_signal(mid): disposition[mid] = "page"
    else:                      disposition[mid] = "table"

# page emitter, index, appendix, chapter lists -> all keyed off disposition[mid]
```

- **Patching one consumer is the bug.** When a review reports a record that is generated but
  unreachable, grep for every place the same predicate is expressed before editing one of
  them. If you cannot point at the single function that decides, that absence IS the defect.
- **Make the manifest reconcile arithmetically.** Emit `standalone + table + omitted` next to
  the claimed total and require them to be equal. A manifest that states `distinct_ids: 141`
  while its own subsets sum to 138 is a countable lie that a reviewer will find.
- **A library can carry real content.** An "internal" namespace is not automatically silent:
  a scripting loader shipped items that five quest objectives required by id, so omitting it
  before checking signal dropped it from the chapters that needed it. Test signal first,
  then fall back to the internal list — not the reverse.

## Rule 1: probe the agent live BEFORE writing anything

Find the agent's real retrieval path and call it. Do not infer quality from the fact
that a wiki or table exists. Two stores usually exist:

- a **markdown wiki** loaded at startup into the model's context (needs a restart to refresh);
- a **database** reached through an internal tool/MCP layer (queried live, no restart).

Write a small signed/authenticated probe that calls the real tool endpoints and prints
`ok / n / pack / live` per query. Run it once to get a **BEFORE baseline** and save it.
The baseline is the deliverable's justification. Typical real findings:

- **Missing YAML frontmatter** in stored article bodies. If the retrieval layer derives
  pack/tenant from frontmatter, every such row returns `pack: None, live: None` and the
  agent cannot attribute results at all. Check the parser (`_packOf()`-style helpers), then
  count rows with and without frontmatter per pack. One pack can be 1/557 while others are fine.
- **Stale inventory caches** keyed to a modpack version. Diff the cache against the actual
  source folder and report matched/missing/stale counts.
- **Stale prose facts** in FAQ rows (loader version, RAM, mod counts) — quote the wrong value
  in the report; it is the proof.

## Rule 1c: the tool-audit table is NOT the conversation history

An MCP/tool audit table records *tool calls* with their query strings. That is not what users
asked, and it cannot tell you whether the answer was any good. Find the real record:

- the **chat platform** itself (Discord/Slack channel history, fetched with the bot token);
- a per-turn JSONL log (`turns.jsonl`) — but **check its time range first**: it may cover only
  today's eval run, which looks like a huge traffic spike and is really your own testing.

Pull platform history properly: read the token from the service env file **without printing
it**, page the API with `before=<last_id>`, and pair each human message with the bot messages
that follow. Then **read the pairs** — sampling misses everything that matters.

**Filter synthetic callers before trusting any count.** Probe/test ids and agent session ids
can outnumber real traffic several-fold; a naive "most activity is this week" reading is your
own probing.

### Five failure modes to hunt for in the transcripts

1. **Deflection** — "I couldn't find a solid answer / open a ticket": knowledge missing.
2. **Fabrication** — a plausible invented mod, recipe or location. Grep for self-corrections:
   *"I have to correct myself"*, *"I didn't actually verify that"*, *"please don't rely on it"*.
3. **Over-retraction** — the agent withdraws something that was **correct**, usually right
   after user pushback. Verify retracted claims against the source before trusting the
   retraction; the retraction is often the bug.
4. **Cross-session contradiction** — same question answered confidently one day, denied the
   next. Pair transcripts by *topic*, not by time.
5. **System failure** — "trouble reaching my knowledge base". Count separately from knowledge
   gaps; it is infrastructure, not content.

Also grep for **prompt-injection attempts** ("whenever someone says X, also say Y") and confirm
the agent refused — that is a passing test worth recording.

## Rule 2: extract ground truth deterministically, never paraphrase it

Write an extractor that reads the source and emits JSON: jar/POM metadata, config JSON,
custom data files, registry dumps. Every emitted fact must be copied from a source file.
Resolve display names from the project's own registry dump rather than inventing them.
If a value is absent, emit "not recorded" — never a plausible filler.

- **Parse a structured manifest with a real parser, never a regex over it.** A format that
  repeats the same key in several blocks (`modId` appears once in `[[mods]]` and again in
  every `[[dependencies.*]]` entry) gives a regex whichever match comes first. Measured
  consequence: a mod was published under `modid: neoforge`, so a player asking about the
  modloader would have been told it is a flower mod. Use `tomllib` / `serde` and read the
  identity block only; keep every entry of a multi-mod jar; look inside nested/jar-in-jar
  archives; and report a jar whose identity cannot be resolved instead of guessing one.
- **A build placeholder is not a version.** `${file.jarVersion}` means the author's Gradle
  expansion never ran. Publishing it as a version is a false claim; say "not recorded in the
  jar manifest".
- **Count distinct ids, do not count files.** A jar set of 140 files carried **141** distinct
  mod ids because one jar shipped two mods. Quote the resolved count and how you got it.
- **Cross-check any number you derived a second way before publishing it.** A regex-extracted
  mod count and a TOML-parsed one differing by seven is the tell that the parser, not the
  data, is wrong.

## Rule 3: the source may not be fully machine-readable

Encrypted/binary blobs (e.g. `LGQ1:`-prefixed quest data) cannot be decoded offline.
Say so explicitly, route those answers to the live DB, and put a visible caveat in the
page. Silently omitting is worse than documenting the gap.

## Rule 4: land changes as pinned, dry-run-verified SQL

Never connect the builder to production. Emit numbered `.sql` files, then prove each one
inside a **rolled-back transaction** and show pre/post counts:

```bash
# strip BEGIN/COMMIT, run inside an explicit txn, read back, ROLLBACK
sudo -u postgres psql -q -d DB -f - <<'SQL'
BEGIN;
\i /tmp/stage/01_x.sql
select 'post: '||count(*) from t where <new condition>;
ROLLBACK;
select 'after rollback: '||count(*) from t where <new condition>;   -- must be 0
SQL
```

Always `pg_dump` the affected tables **and** `tar` the wiki tree to a timestamped backup dir
before applying. Report the rollback path in the final message.

**Pitfalls found the hard way:**

- `sudo -u postgres psql -f /root/...` fails with *Permission denied*: the postgres user
  cannot traverse `/root` (0700). **This is not one path — it is every path that crosses the
  root→postgres boundary**, and each one fails separately: the `pg_dump` output file, the
  generated `.sql` input file, and the backup directory all need a world-readable staging
  location. Stage under `/tmp` with `chmod 0777` for directories / `0644` for files, then move
  the artifacts into `/root` for retention afterwards. A deploy that fixes only the input path
  will fail on the output path one step later.
- Multi-line SQL over `ssh` breaks on quoting. Pipe a heredoc to `psql -f -`; never build
  nested quotes. Write files locally and `scp` them rather than embedding Python in shell.
- A table column named `id` needs `nextval(...)`; check `column_default` before inserting.
- `ON CONFLICT (a,b)` needs a real unique index — verify with `pg_indexes` first.
- Upserts that change a row count are only idempotent if you **delete your own rows first**
  (mark ownership with a path prefix, e.g. `recipe_file LIKE 'pack_slug/%'`).
- Windows-authored markdown is CRLF; force `newline="\n"` so bodies match the Unix tree.

## Rule 5: check the tool's own caps before bulk-inserting

The retrieval tool may cap result rows (e.g. 500). If your insert pushes the count past the
cap the agent sees a silently truncated list. Choose the row set that keeps the count both
**accurate and under the cap**, and preserve the rest in the table but not public.
Distinguish *current* from *historical* rows rather than deleting them.

### The loader's corpus ceiling is a separate cap, and it truncates silently

A startup indexer's page ceiling is not the tool cap above, and it fails worse: it drops
whole subjects **by file order** and the readiness gate still prints PASS.

- **Grep for the literal before trusting the ceiling.** The same number is typically typed
  into several call sites (serve path, readiness gate, each bench mode). A cap expressed as
  repetition instead of one constant cannot be found by reading the config, so the number
  bounding a running bot is invisible from outside.
- **Fix it as one constant read by every call site**, and pin it with a **behavioural** test
  that builds a corpus larger than the old ceiling and requires all of it to be indexed.
  `assert!(CONST >= N)` can never fail on a compiled binary, so it proves nothing.
- **A truncating loader plus a tree larger than the cap is a silent data loss, not a
  performance setting.** After raising a cap, re-read the boot line's loaded-page count and
  compare it to the tree; the two numbers are the whole evidence.

## Rule 5b: a bot must never be able to read back what it filed

When the bot should learn new facts but a human must approve them (web-search intake,
"pending submissions", self-authored fixes), the design is a **write-only intake lane**. The
risk is not bad content — it is the bot retrieving its own unreviewed filing as knowledge on
the next turn, which launders a guess into a fact, invisibly, because a retrieved page looks
identical to a vetted one.

The five rules that decide whether it is safe:

1. **Store pending items OUTSIDE the retrieval corpus.** The corpus is a directory the agent
   loads at boot; anything written under it is instantly retrievable. State the location
   explicitly — "a pending status" is not a location.
2. **Prefer a separate table over a `pending` status on the live article table.** Status
   filtering is safety by convention: it holds only while every read path remembers
   `status='approved'`, and breaks the day a tenth query forgets.
3. **Record provenance on every item** (source URL, timestamp, producing query/turn,
   model/prompt version, confidence) or "approve" is indistinguishable from approving a
   hallucination.
4. **Dedupe at write**, because write-only means no read-back to dedupe against: hash
   normalised title + source URL and return `duplicate_of`.
5. **Bound it** — untrusted web input drives a write. Cap length, refuse non-`http(s)`,
   cap per turn, expire rows, and render stored text as escaped data in the review surface.

Destructive review actions (toss, bulk clear) are **soft** transitions, and bulk clear must
report how many rows it moved. Full decision table, including why a two-state
accept/reject is wrong: [references/pending-intake-lane.md](#referencespending-intake-lanemd).

## Rule 5c: a gap must be declined, never filled — and research is a source, not a violation

"Never invent" in the persona is necessary and insufficient. A model with strong training
priors for a value (a default port, a typical RAM allocation) will produce a confident
figure even when the prompt forbids it, because no code looked at the number.

**Enforce it in code as well as the prompt.** A post-answer guard that:

- extracts asserted figures with their spec noun (`RAM`, `memory`, `CPU`, `disk`, `slots`,
  `uptime`, `port`, `TPS`) and compares them against the evidence string the model was
  shown plus the player's own question;
- treats any occurrence in the evidence as grounded — including **inside an address string**
  (`host:25589`) and inside a version, so a substring check beats token comparison;
- acts only on the narrow class where invention is both likely and damaging, because
  **precision beats recall**: versions (`1.20.1`), counts derived from returned rows, dates,
  ordinals and single digits must all pass. A guard that rewrites correct answers gets
  reverted the first time it refuses one;
- declines **without restating the value it rejected** — echoing the invented number puts
  the guess back in front of the reader.

Two wiring traps, both measured: a guard defined and unit-tested with **zero call sites** is
not shipped (`grep -rn '<fn>' --include=*.rs`, then require a caller outside the test
module), and `cargo build` is not the gate — `clippy -D warnings` rejects lints a plain
build accepts, and CI runs clippy.

**Do not let "never guess" become "never look".** The rule forbids fabricating; it does not
restrict sources. Web research is a first-class evidence path: when a fact is absent from
live data and the corpus, research it and answer from what is found, with sources. The
decline is for when research also comes up empty, or when the fact is internal and not the
bot's to publish. Say this explicitly in the rules document, or the guard reads to the model
as a reason to stop searching.

### Label researched answers, and keep the answer body clean

A player must be able to tell **confirmed data** from **something found on the internet**.

- Prefix a researched answer with a plain, unmistakable label (e.g. *Researched — not from
the pack's own data*). Research that produced **no citable source** gets an *unverified*
label instead, because calling an unsourced claim "researched" has the same trust problem
as guessing.
- **Sources travel beside the reply, not inside it.** Carry them as their own field on the
  result (`sources: [{title, url}]`) and let the transport render them — an embed card under
  the answer, one card not one per link. Never make the model weave URLs into prose: the
  answer should read as a sentence, not a bibliography, and a failed embed must never cost
  the answer (post it after, treat its failure as a warning).
- Extract sources from the **tool output the turn actually used** (walk the JSON for
  `{title, url}`), drop anything that is not `http(s)`, dedupe by URL, and cap the list.
- Detect a research turn by **tool name** (`web_search` / `web_extract`), not by output
  shape — and on the transport, define the source type locally rather than importing the
  agent's, so the seam crate stays dependency-free.

## Rule 6: index derived content the agent will be asked about

Static wiki pages answer "what is X". Structured questions ("how do I craft/obtain Y") need
rows in the **searchable recipe/item table**, keyed by the pack slug and carrying a
human-readable `ingredients_text` plus a `search_text` for FTS. Without this the agent
returns unrelated mods' recipes. Verify by calling the real search tool afterwards.

## Rule 7: verify AFTER with the same probe, then report diffs

Re-run the identical probe and present before/after side by side (attribution counts,
inventory count, version strings, recipe hit). Restart the agent service if the wiki is
loaded at boot, and confirm `systemctl is-active`.

## Rule 8: rate limits are per-user, and they will bite your probe

The internal tool layer may rate-limit per `discord_user_id` (falling back to the caller
IP). Probes that omit it all share the loopback bucket and 429 out mid-verification.
Read the limiter source for the real window/quota before assuming an outage, and pass a
distinct id for operator verification.

## Rule 9: measure recall quality empirically; do not read the ranker and guess

A corpus can be complete and current and still answer badly. Before recommending additions,
prove how ranking behaves. Load the agent's **own recall class** read-only against the live
corpus and compute document frequency per term:

- **Rarity-blindness is the most common defect.** Additive keyword-overlap scoring with no
  IDF/BM25 (`score = 10 * |overlap| + title_bonus`) gives a term in ~97% of the corpus the
  same weight as a term in 4 documents. Quantify it: print `df[term]` for a ubiquitous word
  and for the corpus's most discriminative proper noun, next to what true IDF would be.
- **The decisive test is a query whose answer is a rare term.** Ask `"where is <rare-noun> found"`
  and check whether the documents actually containing it rank. When they do not, that single
  result is the whole argument — lead the report with it.
- **Check specificity inversion:** a longer, more correct phrase can match *more* documents than
  a short vague one, because every added word is common. Compare `two-word` vs exact-phrase counts.
- **Check morphology:** if variants (`curse` / `cursed`) return different document sets, the
  ranker has no stemming.
- **Check the DB path separately.** It is usually a different ranker (e.g. an explicitly OR'd
  `tsquery` plus `ts_rank`). Postgres `ts_rank` is **term-frequency based with no IDF**, so it
  inherits the same blindness while being better at stemming. Fixing one path does not fix both.
- **Look for orphaned better infrastructure before proposing new work.** Check installed
  extensions and for tables nobody reads (`grep -rl <table> <app dirs>`); a half-built vector
  store is common and changes the recommendation from "build this" to "finish and wire this".

Run the bundled `recall_diag.py` (see [Source index](#source-index)) to produce the measurement;
point it at the agent's module path and corpus root. For the index-side fix — inverted
postings, real IDF, heading field weighting, frontmatter exclusion, stopword filtering,
rarest-term anchoring, UTF-8 excerpt bounds, and the latency numbers that separate "ranker is
slow" from "ranker is wrong" — see
[references/retrieval-index-engineering.md](#referencesretrieval-index-engineeringmd).

**Check the corpus before blaming the ranker.** When a query returns the wrong page, print
document frequency for its terms first. Terms that appear in *zero* documents mean the topic
has no content and the ranking is irrelevant — the opposite work from fixing the scorer.

**Check the TOOL ENDPOINTS before blaming the engine.** A bot has two retrieval surfaces and
they fail independently: the wiki/markdown recall and the item/recipe tool lane. Probe both
with a signed call and quote both answers. Measured: `vonix_wiki_search` returned 10 correct
pages for a term while `vonix_mod_info` returned `results: []` for the same term, because the
pack's rows were missing from the tool backend's inventory table and its allowlist — the
engine was reporting an honest miss and looked broken. Fixing the registry (inventory rows +
pack allowlist) closed the gap without touching the ranker.

**A quality score from one run is an anecdote.** Model tool-selection is nondeterministic, so
the same question can score CORRECT, MISS, CORRECT across three consecutive batches on an
unchanged binary. Repeat the question set (5x on the disputed items at minimum), give each run
a distinct caller identity so the per-user limiter does not masquerade as a wrong answer, and
report the distribution (`5/5`) rather than a single shot. Score against facts quoted from the
source; a keyword-presence scorer alone will pass a confident fabrication.

**A validator you never watched fail is decoration.** When the deliverable is judged against
a destination schema, enforce that schema mechanically (frontmatter keys, allowed `type` set,
tag taxonomy, filename convention, slug uniqueness, wikilink resolution, path rules, page
size) and then prove each check fires by running it against a deliberately mutated copy.
A first control run that "passes" all mutations means the harness is not reading the mutated
tree — fix the harness before trusting any green result.

For extracting a modpack/server-pack corpus specifically (where the human-readable text lives,
how to strip ids correctly, which "tasks" are not quests, and the CDN filename trap), see
[references/modpack-corpus-extraction.md](#referencesmodpack-corpus-extractionmd).

Run the bundled `link_graph_check.py <corpus-root>` before declaring any corpus ready. It reports
orphans, broken wikilinks, duplicate link labels, and pages over the split limit — the defect
classes that recur across review rounds because each individual file looks valid and only the
graph is wrong.

Ranking changes alter what a live public bot tells users — ship them as a candidate with
independent verification and owner authority, not as an in-place patch.

## Rule 10: hand the corpus over as a VERIFIED archive, and say what it lacks

When the owner wants the knowledge outside the host ("can outside agents look it up", "can I get
a KB zip"), the deliverable is an archive with a verified hash, a leak scan, and an explicit scope
statement — never "here is the wiki folder".

Run the bundled `kb_export_zip.sh <ssh-host> <remote-corpus-dir> <local-out.zip> [scope-note.txt]`
(see [Source index](#source-index));
it tars on the host, compares the hash across the transfer, extracts, leak-scans, zips with the
scope note inside, runs `unzip -tq`, and prints the sha256 to quote. Then report:

1. counts and size with the scope of each count (`3,749 .md across 11 packs`, not "3,749 pages");
2. the integrity evidence — hash, `unzip -tq` clean, entry count;
3. **what the archive does NOT contain**, with row counts for the excluded tables. The prose tree
   and the structured fact tables are two different deliveries: prose answers "what is X" and
   cannot answer "how do I craft/obtain X". Saying that up front is the difference between an
   informed recipient and one who reports the corpus as incomplete.

Pitfalls that cost real time:

- **Scan in tiers or the scan is noise.** Precise credential shapes (`sk-`, `ghp_`,
  `github_pat_`, `xox[baprs]-`, `AKIA…`, `BEGIN … PRIVATE KEY`,
  `discord(app).com/api/webhooks/<17+ digits>`) give near-zero false positives and belong in a
  FATAL check that refuses to package. A keyword pass for `token|password|secret|api_key` over a
  game/mod corpus is mostly legitimate vocabulary — keep it informational for a human to read, and
  never let the noisy pass stand in for the precise one.
- **A mod filename or version string reads as a private IP.** `Mekanism-1.21.1-10.7.19.85.jar`
  matches a `10.x` address regex. Treat private-address hits as candidates to eyeball and read the
  containing line before calling anything exposed.
- **The corpus may already hold a DB dump.** A `raw/articles/*.jsonl` extract duplicates the
  markdown bodies and a `_meta/import-manifest.json` documents provenance — say which is which
  rather than presenting the dump as "more content".
- **Declared-but-empty sections stay in the schema.** `SCHEMA.md` names directories that exist with
  zero files; report the emptiness as a gap instead of implying the taxonomy is filled.
- **Put the scope note in the tree BEFORE zipping.** Adding it afterwards leaves two archives with
  different hashes and no way to tell which one was verified.
- Scratch dirs are pruned on idle; name where the artifact lives and offer to park it durably when
  the owner will need it later.

## Reporting

Lead with the defects and their evidence, then the verified change table with pre/post
numbers, then residual gaps with exact counts. Mark clearly what is *not* known rather
than rounding up to a confident answer.

**Scope every count to the subset it covers.** A corpus-wide file count and a single-pack
article count can differ by a large factor and look like a contradiction. State both
denominators explicitly ("573 articles matching <pack>, out of 3,632 markdown files across
all packs") rather than reporting a bare number a reviewer cannot reconcile.

**Say when a number was measured on a live host vs inferred from source.** Mark inferences
in the prose as inferred.

---

# References

The support-corpus training references below are carried over verbatim. They are the detailed
mechanics behind the rules above.

## references/modpack-corpus-extraction.md

Concrete mechanics for turning a downloaded Minecraft modpack into structured facts for a
knowledge base. Apply Rule 0b first — this file assumes you already know the target schema.

### 1. Get both artifacts; the server pack is not the corpus

The two files carry different things and neither is sufficient alone:

- **Server pack** — the datapack truth: `kubejs/data/`, quest/task JSON, configs, all jars.
  Data only.
- **Client pack** — the overrides, including `overrides/kubejs/assets/<ns>/lang/en_us.json`.
  This is where **all human-readable pack text lives**.

A server pack can reference thousands of localization keys and define **zero** of them. Merging
jar lang + client overrides is what makes the text resolve. Verify by counting:

```python
# build the string table, then
missing = referenced_keys - set(lang)
print(f"referenced={len(referenced_keys)} missing={len(missing)}")   # must be 0
```

### 2. CDN filename trap

The file listing displays `Pack-Name-1.0.zip` with spaces, but the CDN path is often
**hyphenated** (`Pack-Name-1.0.zip`). Probing the spaced name returns `403 AccessDenied` on a
file that exists. Do not conclude the client pack is unavailable — try the hyphenated form and
the `%20` form, and confirm with a ranged request (`-r 0-200`) expecting `206` before
downloading. A `403` with a tiny body is a filename mismatch, not a missing file.

Cross-check sizes against the listing; a client pack is typically a small manifest zip
describing ~180 files, not a copy of the server jar set.

### 3. Do not trust a "task" directory to contain only tasks

Quest/progression JSON trees routinely mix several record kinds under one path. Classify
before counting:

```python
pools  = {k: v for k, v in raw.items() if k.startswith("reward_pool/")}
nonq   = {k: v for k, v in raw.items() if k.startswith(("category/", "group/", "reward_pool/"))}
tasks  = {k: v for k, v in raw.items() if k not in nonq}
```

Category definitions, node groups and weighted reward tables are **not** quests. Counting
them as quests inflates the total and then produces "quests with no description" that are
really loot tables. Report the corrected count and say what you excluded.

### 4. Strip the id prefix or every edge looks broken

Record ids are usually relative to the record-type root (`computer/task/<chapter>/<name>.json`
→ id `<chapter>/<name>`). Keep the full path and every prerequisite resolves to nothing — a
false "461 dangling references" that looks like data corruption.

```python
def load_tree(pattern, strip=None):
    ...
    k = rel(f, base)
    if strip and k.startswith(strip):
        k = k[len(strip):]
```

Then assert the graph is actually sound: `0 dangling`, `0 cyclic`, and a non-zero max depth
across a real topological sort. **If max depth is 0, your ids are wrong, not the data.**

### 5. Localized text hides in per-object fields

Objective/step entries often carry their own `description` key holding a lang key, separate
from the item/target field. Dropping it loses ~95% of the human-readable instructions and
leaves bare registry ids. Always resolve, per entry:

- the record's `title` and `description`
- each objective's own `description` (the actual goal sentence)
- item/target ids → display names from the merged string table

Report coverage (`1798/1878 objectives carry goal text`) so a gap is visible rather than silent.

### 6. Rich-text markup must be stripped, not passed through

Pack prose embeds custom tags (`<yellow>…</>`, `<red>…</>`, `{item:ns:id, green:false}`).
Closers are frequently the generic `</>`, so a regex that only matches named closing tags
leaves litter in the output. Strip the generic closer first, then named tags; collapse the
resulting double spaces and dangling punctuation before the space left by a removed icon.

Resolve `{item:...}` to a display name **only when the sentence does not already name it** —
otherwise you emit "the Infinity Gauntlet Infinity Gauntlet".

### 7. Keep jar facts evidence-bound

For each jar read `META-INF/neoforge.mods.toml` (or `mods.toml`) **with a TOML parser, and
read identity only from the `[[mods]]` array**. A regex for `modId` takes whichever match
appears first, and the file also carries a `modId` per `[[dependencies.*]]` entry — which
published one mod under `modid: neoforge` and made a player's modloader question resolve to
a flower mod. Parse properly:

```python
import tomllib, zipfile
doc = tomllib.loads(zf.read("META-INF/neoforge.mods.toml").decode())
for m in doc.get("mods") or []:       # NOT doc.get("dependencies")
    yield m["modId"], m.get("version"), m.get("displayName"), m.get("description")
```

Four things this must also handle:

- **A jar can carry several mods.** One 140-jar pack held **141** distinct mod ids because a
  single jar shipped two. Keep every entry; surface a genuine duplicate-across-jars conflict
  rather than letting the last write win.
- **Nested jars** (`META-INF/jarjar/*.jar`) hold real mods — a Kotlin loader and a config
  library both live there. Unpack and parse them, and mark the page as nested.
- **A jar with no `mods.toml` is a structure/resource pack**, not a failure. Count them and
  say how many you excluded instead of inventing an id.
- **`version = "${file.jarVersion}"` is an unexpanded build placeholder.** Publishing it is a
  false version claim; emit "not recorded in the jar manifest".

Compute a page's pack relevance from the data (how many objectives/messages/articles
reference the namespace) instead of writing generic filler. Two traps when doing so:

- **One mod's content lives under other mods' namespaces.** Measured: 178 mob definitions
  for a single mod were stored as `data/<other-mod>/morph/mob/*.json`, so a per-namespace
  count attributed them to the wrong mods and reported the real one as untouched. Count the
  subtree pattern globally, not per namespace directory.
- **A "no references" claim must be true against several signals**, not one. Content can be
  referenced by task objectives, prose messages, archive text, and raw datapack files; a mod
  backed by all four still looked unused when only one was checked. And a hand-maintained
  blocklist of "internal" mods rots silently — a typo (`exclusionslib` for `exclusions_lib`)
  silently un-excluded a library. Derive the exclusion from absence of signal, not from a
  name list you typed.

## references/pending-intake-lane.md

Design rules for a bot that may *file* new facts for human review but must never read them
back as knowledge. Applies to web-search intake, "pending submissions", self-authored fixes,
and any propose→approve→apply lane over a live corpus.

The risk is not bad content. It is the bot retrieving its own unreviewed filing as knowledge
on the next turn, which launders a guess into a fact — and does it invisibly, because a
retrieved page looks exactly like a vetted one.

### Storage

- **Put the pending store OUTSIDE the retrieval corpus.** The corpus is usually a directory
the agent loads at boot. Anything written under that tree becomes instantly retrievable.
  State the storage location explicitly in the design; "a pending status" is not a location.
- **Prefer a separate table over a `pending` value on the live article table.** Filtering the
  live table is safety that is *emergent* — it depends on every read path remembering
  `status='approved'`. It works today and breaks the day someone adds a tenth query that
  forgets the filter, at which point unreviewed scraped text is publicly served.

  Before choosing either, grep the read paths and count how many already filter status.
  Nine queries each remembering the filter is nine independent chances to forget; that count
  IS the fragility argument. A separate table makes the safe path structural instead of
  conventional.

### Provenance

Record on **every** item: source URL, fetch timestamp, the query or turn that produced it,
model and prompt version, confidence. Without it, "approve" is indistinguishable from
approving a hallucination, and there is no way to trace a wrong fact back months later.

### Dedupe

No read-back means the filer cannot see what it already filed. A search-driven tool will
re-learn the same fact from many queries, so dedupe **at write**: hash normalised title +
source URL on insert and return `duplicate_of: <id>`. Otherwise the pile is unbounded by
construction and the reviewer's queue is mostly repeats.

### Bounds (untrusted input driving a write)

Web pages are attacker-influenced. A crafted page can try to make the bot file arbitrary
text, and "file it" is a write. Enforce:

- cap byte/char length per item;
- refuse non-`http(s)` URLs;
- cap filings per turn;
- expire stale pending rows;
- render the stored text as escaped **data** in the review surface, so approving can never
  execute anything embedded in it.

### Review actions

- **Destructive actions are soft transitions.** "Toss" sets a status, not `DELETE`, so "what
  did I discard" stays answerable — same rule as a listing delete returning
  `history_retained: true`.
- **Per-item and bulk clear are the same transition.** The reviewer needs to clear the pile
  from their end, but bulk clear must also be soft and must report how many rows it moved.
- Keep approve / leave / toss as three distinct states. A two-state accept/reject loses the
  difference between "not yet read" and "read and deliberately kept pending".

## references/retrieval-index-engineering.md

Engine-agnostic mechanics for making a knowledge corpus search well. Measured on a
3,792-page / 17 MB support corpus (modpack quest chapters + mod pages). Applies to a
Python service, a Rust port, or a Postgres FTS table — the algorithm is the work, not the
language.

### 0. Language is almost never the latency problem

Before porting anything for speed, measure the existing ranker against the real corpus.
A linear scan ported from Python to Rust reimplements the same O(docs × terms) walk with a
smaller constant: measured **3.2–7.5 ms/query in release Rust** on 3,640 pages, i.e. no
better than the code it replaced. Changing the index took the same query to
**76–171 µs** — a **36–56×** improvement that no amount of language choice would reach.

State this plainly to an owner who asks for "ns response": a search that touches memory
proportional to posting lists lands in **microseconds**. Nanoseconds are for the
deterministic pre-LLM path (unicode fold, scope classify, hygiene strip — genuinely
**< 5 µs**), not for corpus recall. Claiming ns for search is a fabrication.

Load cost is one-time and should be quoted separately: **~0.73 s** for 3,792 pages,
**54 MB** steady-state RSS for the whole process.

### 1. Inverted postings, not a per-document scan

```
term -> [(doc_id, tf)]        postings, built once at load
doc   -> {path, title, lower_body, len, norm}
```

A query touches only documents that contain its terms. `lower_body` and `norm` are stored
precomputed — see §4 and §6.

### 2. Score with real IDF (the defect that actually breaks answers)

Flat additive scoring — `score = 10 * |overlap| + 8 * title_hit` — makes a term in 60% of
the corpus weigh the same as one in 0.1%. Measured consequences on the real corpus:

| Query | What flat scoring returned | What is correct |
|---|---|---|
| `"how do i get to <place>"` | unrelated quest chapters, because `do`/`to`/`get` matched everywhere | the page about that place |
| `"... <item> coins shop"` | a mod page repeating "shop" 5× | the page explaining the shop system |

BM25 with a real idf fixes this and is ~20 lines:

```rust
idf = ln((N - df + 0.5) / (df + 0.5) + 1.0)
contrib = idf * (tf * (K1 + 1.0)) / (tf + K1 * (1.0 - B + B * (len / avg_len)))
// K1 = 1.2, B = 0.75 are fine defaults; do not tune without a measurement
```

**Lead the diagnostic with df numbers.** `df(common_word) = 1414 / 3792` next to
`df(rare_proper_noun) = 8 / 3792` is the whole argument in two lines, and it survives a
reviewer who does not trust your prose. A working probe:

```bash
# computes document frequency per term over the real corpus, offline
python3 - <<'EOF'
import re, pathlib, math
W = re.compile(r"[a-z0-9][a-z0-9_-]{1,}", re.I)
docs = [set(w.lower() for w in W.findall(p.read_text(errors="replace")))
        for p in pathlib.Path("<corpus>").rglob("*.md")]
for t in ("ubiquitous", "distinctive"):
    df = sum(1 for d in docs if t in d)
    print(t, df, len(docs), math.log((len(docs) - df + .5)/(df + .5) + 1))
EOF
```

### 3. Weight headings as a separate field

A page whose `##` heading names the thing must outrank a page that repeats a common word
in body text. Fold a boost into the term frequency at load rather than scoring twice:

```rust
// title + every `##` line, counted at HEAD_BOOST extra tf units
const HEAD_BOOST: u16 = 4;   // a single heading mention outweighs a few body repeats
```

Do not keep the heading frequencies as a second stored map after folding them in — that is
pure resident memory for no scoring benefit.

### 4. Strip YAML frontmatter before indexing

Frontmatter keys become the highest-df terms in the entire corpus and crowd out content in
every query. Measured: `pack` df 3779, `updated` 3776, `slug` 3774 of 3792 documents — the
six most-common terms in the index were all metadata keys. Remove a block only when it
opens on line 1 and closes on its own `---`; leave documents with no frontmatter intact.

### 5. Skip stopwords by df RATIO, gated on corpus size

A term in most documents contributes ~0 after BM25 but still forces scoring of every
posting. Filter it — but **ratios are meaningless on a tiny corpus**: below ~50 documents
every term looks like a stopword, and an absolute idf floor silently disables search
entirely (three fixture tests went red on exactly this). Gate the filter on `docs.len()`.

### 6. Precompute length normalisation

`K1 * (1 - B + B * len / avg_len)` is constant per document. Computing it inside the
posting loop costs a division per (term × document) touched.

### 7. Anchor on the rarest term, with a fallback

Scoring every posting of every term is what makes natural-language questions slow: one
four-word question scored ~1,900 documents for words that carried no signal. Restrict
scoring to the candidate set of the rarest query term.

Two rules make this safe:

- **Fall back when the anchor set is smaller than `limit`** (or empty). A too-selective
  anchor returns nothing for odd queries; scoring normally keeps them working.
- **Membership must be a stamp array, not `Vec::contains`.** The obvious implementation is
  O(n) per posting and makes the optimisation slower than the code it replaced. Use a
  reusable `Vec<u32>` of generation marks, exactly like the score buffer.

### 8. Bound the excerpt scan

The excerpt builder is usually the largest remaining per-hit cost — measured, top-1 cost
31 µs against top-5 at 175 µs on the same query, i.e. the scoring was cheap and the
per-hit excerpt walk dominated. Cap the scan (`const SCAN: usize = 8000`) and search the
opening prose only; an appendix 40 KB down does not need to be walked to place a window.

### 9. UTF-8 slicing will panic — and this corpus is full of em dashes

A window built with `&lower[i..i + W]` panics with `byte index N is not a char boundary`
on any page with a multi-byte character at the edge. This is not an edge case: em dashes,
accented names and typographic quotes are the norm in hand-written prose. Use
floor/ceil char-boundary helpers and keep a regression test whose fixture contains a
multi-byte character inside the window.

```rust
fn floor_boundary(s: &str, mut i: usize) -> usize {
    if i >= s.len() { return s.len(); }
    while i > 0 && !s.is_char_boundary(i) { i -= 1; }
    i
}
```

### 10. Lowercase once, at the boundary

A `tokenize(&str) -> Iterator<&str>` that deliberately does no allocation must be fed
already-lowercased text. The failure is silent and total: documents are indexed from raw
text (`# Title` → `Title`) while queries are lowercased (`title`), so **every capitalised
heading word in the corpus is unfindable**. Fold case once per document at load and once
per query; test by querying a lowercase word for a fixture heading you wrote capitalised.

### 11. Deterministic ties

Sort by `(score desc, path asc)`. Hash order makes the same query return different
orderings between runs, which looks like flakiness in a live bot's citations.

### 12. What the tests must prove

Five tests cover the model above; each maps to a way the implementation can be inert:

| Test | Property |
|---|---|
| rare term outranks common term | idf is actually applied |
| skip dirs not indexed | metadata/raw trees stay out |
| empty / punctuation query returns empty | no panic, no full-corpus dump |
| ties break on path | determinism |
| excerpt never slices mid-codepoint | the UTF-8 guard fires |

**A fixture keyed on `process::id()` alone is shared between parallel tests.** Tests in one
binary share the pid, so whichever finishes first deletes the temp directory out from under
the survivor, which then fails on a file it just created. Add a per-call counter:

```rust
static N: AtomicU64 = AtomicU64::new(0);
let n = N.fetch_add(1, Ordering::Relaxed);
let dir = temp_dir().join(format!("idx-{}-{}", process::id(), n));
```

### 13. Check the corpus before blaming the ranker

When a query returns the wrong page, compute df for its terms **first**. Measured: three
queries ranked "badly" against an index whose ranking was correct — the terms (`elythia`,
`thoraxis`) appeared in **zero** of 3,640 pages because that subject had no content yet.
The index was fine; the corpus was empty for that topic. Two lines of df output distinguish
"ranker broken" from "nothing to find", and they lead to opposite work.

### 14. Wiring it in is a separate, gated change

A new index module that nothing calls changes nothing. Replacing the live ranker alters
what a public bot tells players, so it ships as a candidate with independent review and
owner authority — not as a drive-by import swap. State readiness honestly until then: a
`check` command that reports the corpus count as 0 because `NYX_WIKI_PATH` is unset on a
dev host is the gate working, not a defect.

---

# Scripts

## scripts/kb_export_zip.sh

```bash
#!/usr/bin/env bash
# Export a knowledge corpus to a verified zip for an outside consumer.
#
#   kb_export_zip.sh <ssh-host> <remote-corpus-dir> <local-out.zip> [scope-note.txt]
#
# Stages: tar on the host -> transfer -> hash compare -> extract -> leak scan
#         (FATAL on credential shapes, informational on private addresses)
#         -> zip with the scope note inside -> unzip -tq -> print sha256.
# Read-only against the source corpus; the host tarball is removed after transfer.
set -euo pipefail

host="${1:?usage: kb_export_zip.sh <ssh-host> <remote-dir> <out.zip> [note.txt]}"
remote="${2:?remote corpus dir missing}"
out="${3:?local out zip missing}"
note="${4:-}"

base="$(basename "$remote")"
work="$(mktemp -d)"
remote_tar="/tmp/${base}-export.$$.tar.gz"
trap 'rm -rf "$work"' EXIT

# 1. archive on the host, transfer, prove the bytes arrived intact
ssh "$host" "cd '$(dirname "$remote")' && tar czf '$remote_tar' '$base'"
remote_hash="$(ssh "$host" "sha256sum '$remote_tar'" | awk '{print $1}')"
scp -q "$host:$remote_tar" "$work/export.tar.gz"
ssh "$host" "rm -f '$remote_tar'"
local_hash="$(sha256sum "$work/export.tar.gz" | awk '{print $1}')"
[ "$remote_hash" = "$local_hash" ] || { echo "TRANSFER_HASH_MISMATCH"; exit 3; }
echo "TRANSFER_HASH_OK $local_hash"

mkdir -p "$work/src"
tar xzf "$work/export.tar.gz" -C "$work/src"

# 2. leak scan, tier 1: precise credential shapes -> FATAL
cred_re='sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(discord|discordapp)\.com/api/webhooks/[0-9]{17,}'
if grep -rIlE "$cred_re" "$work/src"; then
  echo "LEAK_SCAN_FAILED: credential-shaped strings in the files above; refusing to package"
  exit 2
fi
echo "LEAK_SCAN_CLEAN(credentials)"

# 3. leak scan, tier 2: private addresses -> INFORMATIONAL only.
#    Version strings such as the-1.2-10.7.19.85.jar match the 10.x branch.
echo "--- private-address candidates (read the containing line before judging):"
grep -rIoE '\b(192\.168|172\.(1[6-9]|2[0-9]|3[01])|10)\.[0-9]{1,3}\.[0-9]{1,3}(\.[0-9]{1,3})?\b' "$work/src" || echo "(none)"

# 4. scope note INSIDE the tree, then exactly one zip (never re-zip afterwards)
if [ -n "$note" ]; then
  cp "$note" "$work/src/$base/KB-README.txt"
fi
rm -f "$out"
(cd "$work/src" && zip -qr "$out" "$base")

# 5. integrity evidence to quote in the report
unzip -tq "$out" && echo "ZIP_OK"
echo "entries: $(unzip -l "$out" | tail -1 | awk '{print $2}')"
sha256sum "$out"
```

## scripts/recall_diag.py

```python
#!/usr/bin/env python3
"""Measure a support agent's keyword-recall ranking quality, read-only.

Reproduces the evidence for a rarity-blind-ranker finding: loads the agent's own
recall class against the live corpus and shows that rare, discriminative terms are
not weighted above ubiquitous ones.

Usage:
    python3 recall_diag.py <module_dir> <corpus_root> [RecallClass] [DocClass]

Example (Nyx):
    python3 recall_diag.py /opt/nyx /opt/veltsupport/wiki WikiRecall WikiHit

Run it with the interpreter the agent uses, and as a user that can read the corpus.
It only reads; it never writes to the corpus, DB, or service.

Edit TERMS/QUERIES below for the corpus under test — pick one ubiquitous word, one
mid-frequency word, and the most discriminative proper noun in the corpus.
"""
import math
import sys

TERMS = ["minecraft", "mod", "ring", "source", "gem"]
QUERIES = [
    "how do I tame a dragon",
    "where is <rare-noun> found",
    "why cant I craft steel",
]
PARAPHRASE = [("two words", "exact phrase of the same thing")]


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    module_dir, corpus_root = sys.argv[1], sys.argv[2]
    cls_name = sys.argv[3] if len(sys.argv) > 3 else "WikiRecall"
    sys.path.insert(0, module_dir)

    # Import the agent's own class so we measure the real ranker, not a reimplementation.
    WikiRecall = getattr(__import__("nyx.wiki", fromlist=[cls_name]), cls_name)
    wiki = WikiRecall(corpus_root)
    docs = getattr(wiki, "_docs", None)
    if docs is None:
        print("recall class exposes no _docs; adapt this script to its internals")
        return 1
    n = len(docs)
    print(f"docs loaded: {n}")

    df: dict = {}
    for _rel, _title, _text, words in docs:
        for w in words:
            df[w] = df.get(w, 0) + 1

    print("\n--- document frequency (rarity) ---")
    for t in TERMS:
        print(f"  df[{t}] = {df.get(t, 0)}")

    print("\n--- the defect: additive scoring is rarity-blind ---")
    for t in TERMS:
        d = df.get(t, 0)
        if not d:
            continue
        idf = math.log((n + 1) / (d + 1))
        print(f"  {t:20s} df={d:6d} ({100.0*d/n:5.1f}% of corpus)"
              f"  -> flat score today  |  true idf {idf:.2f}")

    print("\n--- real queries (do the right docs rank?) ---")
    for q in QUERIES:
        out = wiki.search(q, limit=5, excerpt_chars=300)
        if not out:
            print(f"\nq={q!r} -> NO HITS")
            continue
        print(f"\nq={q!r}")
        for line in out.split("\n"):
            if line.startswith("["):
                print("   ", line[:120])

    print("\n--- specificity inversion (longer exact phrase matching MORE docs) ---")
    tokenize = getattr(__import__("nyx.wiki", fromlist=["_WORDS"]), "_WORDS").findall
    for short, exact in PARAPHRASE:
        for q in (short, exact):
            qs = {w.lower() for w in tokenize(q)}
            hits = sum(1 for _r, _t, _x, words in docs if qs & words)
            print(f"  {q!r}: {hits} docs")

    print("\nInterpretation: if the documents containing the rare term are absent from the")
    print("top hits, ranking (not corpus coverage) is the defect. Fix IDF first.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

---

# Source index

| Section | Source |
|---|---|
| Knowledge Base (RAG) | `zeroclaw-registry:skills/knowledge-base/SKILL.md` |
| Karpathy's LLM Wiki | `hermes-default:research/llm-wiki/SKILL.md` |
| Training a support agent on a source corpus | `hermes-oro:hermes/support-agent-knowledge-base-training/SKILL.md` |
| references/modpack-corpus-extraction.md | `hermes-oro:hermes/support-agent-knowledge-base-training/references/modpack-corpus-extraction.md` |
| references/pending-intake-lane.md | `hermes-oro:hermes/support-agent-knowledge-base-training/references/pending-intake-lane.md` |
| references/retrieval-index-engineering.md | `hermes-oro:hermes/support-agent-knowledge-base-training/references/retrieval-index-engineering.md` |
| scripts/kb_export_zip.sh | `hermes-oro:hermes/support-agent-knowledge-base-training/scripts/kb_export_zip.sh` |
| scripts/recall_diag.py | `hermes-oro:hermes/support-agent-knowledge-base-training/scripts/recall_diag.py` |

## Source conflict (unresolved)

The sources disagree on the retrieval strategy and this skill keeps both positions rather than
silently reconciling them:

- **RAG section (zeroclaw-registry):** retrieval is semantic — embeddings in a vector index, chunks embedded and stored, top 5-10 chunks retrieved by cosine similarity, and "chunks with low similarity scores" are discarded.
- **LLM Wiki section (hermes-default) and Retrieval section (hermes-oro):** the markdown wiki exists *because* "traditional RAG (which rediscovers knowledge from scratch per query)" is inferior for compounding knowledge, and the index engineering is keyword/BM25 inverted postings with document-frequency IDF — no embeddings, no cosine similarity.

A deployment must pick one or run both as separate stores (which the support-corpus section in
fact describes: a markdown wiki plus a database tool lane). This is not a documentation
inconsistency; choosing wrongly determines what content is findable.

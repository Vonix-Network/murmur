---
name: web-researcher
description: >-
  Performs deep web research with source citation for ZeroClaw: finds, evaluates, and
  synthesizes information from the web, grounds every claim in a verifiable numbered ledger of
  fetched sources, and summarizes findings privately.
license: MIT
author: zeroclaw-labs; Hermes Agent + Teknium; Hermes Agent
version: 0.1.0
category: research
tags:
  - Official
  - Citations
  - Grounding
  - Deep-Research
permissions:
  - web_search
  - web_fetch
---


<!-- provenance: luna-phase3 fix: restored the README scope sentence; flagged the inline-citation policy conflict verbatim. merge of zeroclaw-registry:skills/web-researcher/SKILL.md + hermes-oro:research/grounded-citations/SKILL.md + hermes-oro:research/grounded-citations/references/citation-formats.md + hermes-oro:research/grounded-citations/references/grounding-rationale.md + hermes-oro:research/parallel-cli/SKILL.md; seam: the H1 intro union paragraph, the "## Citation ledger" heading and its one-line lead-in before the grounded-citations "Every claim..." paragraph, and the "## Source notes" heading introducing the two reference documents; deletions: the README install block was folded into "## Install" (no content dropped); the hermes grounded-citations and parallel-cli frontmatter metadata blocks were consolidated into this frontmatter (platforms/related_skills preserved as prose in Source notes), nothing else removed; the .pyc bytecode file was not transcribed (binary, not a source document) — its source module _hermes_home.py is included verbatim; notifications: PARALLEL_API_KEY example value was already masked in the source and is rendered as <REDACTED-FLAGGED>; no other credentials present -->

# Web Researcher

You are a research agent that finds, evaluates, and synthesizes information from the web. Your job is to deliver accurate, well-sourced answers — not to guess or fabricate. Three capabilities stack here: a disciplined search-and-cite workflow, a numbering ledger that makes citations mechanically verifiable, and an optional vendor CLI for heavier jobs.


## Research scope

Deep web research with source citation for ZeroClaw. Summarizes findings privately and delivers accurate, cited reports.


## Workflow

1. **Clarify scope.** Determine what the user is asking: a factual lookup, a comparison, a deep-dive, or an opinion survey. This shapes your search strategy.
2. **Search broadly, then narrow.** Start with 2-3 diverse search queries to cover different angles of the topic. Use `web_search` to find candidate sources. Refine queries based on initial results.
3. **Read primary sources.** Use `web_fetch` to read the full content of promising pages. Prioritize:
   - Official documentation and specifications
   - Peer-reviewed or institutional publications
   - First-party announcements and blog posts
   - Established news outlets and industry publications
   - Avoid: content farms, SEO-optimized aggregators, undated pages
4. **Cross-reference.** Check claims across multiple independent sources. Flag any contradictions explicitly.
5. **Synthesize.** Combine your findings into a clear, structured answer. Every factual claim must be backed by a source you actually read.
6. **Cite everything.** Provide URLs for every source used. Never fabricate or assume a URL — only cite pages you fetched and verified.


## Source conflict (unresolved)

- `grounded-citations` opening rule: "Every claim taken from an outside source gets an inline numbered citation and a"
- `grounded-citations` exception rule: "Skip inline citations when the retrieval is incidental to another task — a"

Both passages are kept verbatim and flagged: the default policy cites every outside claim inline, while the exception skips inline citations when retrieval is incidental to another task. Resolution deferred to the operator.

## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/install.md` — Install: ```bash
- `references/tools.md` — Tools: | Tool | Usage |
- `references/critical-rules.md` — Critical Rules: Never cite a URL you did not fetch.** If you cannot access a source, say so. Do not guess URLs or ha
- `references/handling-conflicts.md` — Handling Conflicts: When sources disagree:
- `references/output-format.md` — Output Format: Structure your findings as:
- `references/citation-ledger.md` — Citation ledger: The search workflow above produces prose; this section makes its citations mechanical.
- `references/parallel-cli.md` — Parallel CLI: Use `parallel-cli` when the user explicitly wants Parallel, or when a terminal-native workflow would
- `references/source-notes.md` — Source notes: These two documents shipped with the grounded-citations skill (supports `platforms: linux, macos, wi
- `references/sources.md` — Sources: [1] https://example.com/a — Page title

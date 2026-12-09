# Karpathy Wiki cold-plane pattern

## Purpose

Use this reference when Hermes has access to a Karpathy-style LLM Wiki and the goal is to reduce hot-prompt pressure without weakening procedural safety.

## Authority split

- **Canonical executable procedure:** the selected Hermes skill and its owned references under `/root/.hermes/skills/**`.
- **Canonical cold reference:** private interlinked Markdown pages with frontmatter, stable slugs, provenance, update log, and an index.
- **Search projection:** generated SQLite FTS5 or vector index. It is disposable, rebuildable, read-only at query time, and never the authority.
- **Live truth:** current repository/config/runtime evidence. Retrieved pages orient inspection; they do not authorize effects or acceptance.

Never place credentials, raw protected payloads, private tenant/player data, or deployment/effect authority in a general wiki.

## Root selection

1. Read the candidate root's `SCHEMA.md`, `README.md`, `index.md`, and `log.md` before writing.
2. Confirm the domain and exposure boundary. An existing domain/public wiki may be valid for that domain but unsafe for private Hermes control-plane material.
3. If the root is shared with public or operator-facing content, create a separate restricted Hermes namespace/root rather than mixing trust domains.
4. Record the selected root, source authority, update scope, and exposure classification in the candidate packet.

For the 2026-08-31 pilot, the existing `/opt/veltsupport/wiki` root was confirmed as the Nyx/VeltSupport Minecraft corpus. The pilot therefore used a private candidate namespace at `wiki/hermes/` instead of modifying the live root.

## Page pattern

Each private page should have:

- YAML frontmatter: title, created, updated, type, tags, sources, confidence;
- a stable lowercase/hyphenated slug;
- at least one link back to the index and links to related concepts where useful;
- a truth/provenance label such as `SOURCE_DOCUMENTED`, `CANDIDATE`, or `HISTORICAL`;
- no full executable skill body unless the page is explicitly a non-authoritative summary and points to the canonical skill.

Skill-reference pages should normally contain only the skill name, trigger description, category, canonical source path, and `body_indexed: false`. The model retrieves this page to discover a route, then loads the exact skill with `skill_view`.

## Broker contract

The Hermes-facing provider should expose only bounded read-only search/status tools during the first pilot:

- `cold_knowledge_search(query, limit)` returns source path, title, scope, truth label, digest, and bounded snippet;
- `cold_knowledge_status()` returns provider identity, allowed scopes, document count, and read-only/prefetch settings.

Default settings:

- `automatic_ingestion=false`;
- `prompt_prefetch=false`;
- no write or delete tool;
- no changing corpus body in the provider prompt hook;
- explicit project/version/scope allowlist;
- empty/ambiguous queries fail closed.

If one corpus contains multiple legitimate scopes, configure an explicit list and filter with `scope IN (...)`; do not silently collapse distinct domains into one label. Report the same scope list in status and search results.

## Validation gates

Before accepting a candidate namespace:

1. Count pages and skill-reference pages from the filesystem.
2. Validate frontmatter on every page.
3. Resolve every wikilink against the root or an explicitly supported relative-link rule.
4. Confirm every skill reference appears in `index.md`.
5. Scan page bodies and source paths for secret-like content.
6. Rebuild the search projection from Markdown, deleting stale rows first.
7. Search held-out terms and confirm provenance-bearing results.
8. Test the provider in an isolated Hermes home: discovery, availability, status, search, empty-query rejection, unknown-tool rejection, and empty prefetch.
9. Pin the full candidate tree. Any page, script, generated database, cleanup artifact, or report change creates a successor pin.

## Pilot lessons

- A metadata-only skill corpus can be useful without copying any executable skill bodies; this preserves on-demand procedure loading while making route discovery searchable.
- A naive credential regex such as `sk` plus arbitrary characters can false-positive on ordinary paths like `/skills/`. Require provider-specific prefixes and token boundaries, then keep a negative test.
- A provider configured for one scope will undercount a multi-scope corpus and can hide valid results. Scope mismatch is a test failure to repair, not a reason to weaken filtering.
- A successful isolated provider does not authorize live activation. Independent read-only review and exact owner approval remain separate gates.

## 2026-08-31 pilot evidence

Candidate: `memory-wiki-context-plane-20260831-r8`.

- Private Hermes Markdown namespace: 297 pages, including 292 skill-reference pages.
- Read-only SQLite/FTS5 projection: 299 documents.
- Isolated Hermes provider: `cold_knowledge_test`.
- Provider tests: PASS; 299 documents visible; 3 bounded search results; empty prefetch; two negative cases.
- Wiki validator: PASS; all 292 skill pages indexed; no broken links or secret-like content.
- Live default profile was unchanged: built-in memory only; no live provider, gateway, or skill mutation.

These counts are candidate evidence, not a permanent system invariant; regenerate them whenever the candidate changes.

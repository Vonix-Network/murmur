---
name: github-readme-documentation
description: Write GitHub READMEs and project documentation.
license: MIT
author: Hermes
version: 0.1.0
category: github
---

<!-- provenance: hermes-oro:github/github-readme-documentation sha256:3448619bf9ab2c40; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms; link-repair: SKILL.md example placeholder link rendered as code span (loader fails closed on broken links) -->
# GitHub README and Documentation Writing

This skill produces accurate, navigable GitHub `README.md` files and project documentation from repository evidence. It covers structure, GitHub Flavored Markdown (GFM), links, tables, code examples, setup, operations, troubleshooting, and documentation QA; it does not invent features, expose secrets, publish changes, or replace source-code verification. It uses repository tools and stdlib-style checks rather than requiring a documentation framework.

## When to Use

- “Write or rewrite the GitHub README.”
- “Document this repository from the source.”
- “Format the README with badges, tables, examples, or code blocks.”
- “Create a docs hub, getting-started guide, configuration reference, or troubleshooting page.”
- “Audit README links, commands, claims, and stale sections.”
- “Prepare release notes or migration documentation without publishing.”
- “Make the project understandable to a new contributor or operator.”

## Prerequisites

- Pin the repository root, branch or commit, target document paths, audience, and requested scope.
- Read repository-local `AGENTS.md`, `CLAUDE.md`, contribution rules, license, changelog, package manifests, entrypoints, configuration schemas, source registrations, tests, and existing docs with `read_file` and `search_files`.
- Treat source code, tests, schemas, manifests, and real command output as authoritative. Existing prose is evidence to reconcile, not proof.
- Use public documentation sources only when needed. The primary references used for this skill are GitHub’s README guidance, GitHub writing and formatting guidance, GitHub tables/code-block guidance, and the GFM specification.
- Never read, print, copy, or commit credential values. Document environment-variable names and placeholders only.
- For release, deployment, billing, security, or public claims, load the applicable evidence and owner-authority skill before acting.

## How to Run

Use `read_file` and `search_files` to inventory the repository and extract facts. Use `web_extract` for named primary GitHub documentation and `web_search` only to locate an authoritative GitHub page when a source URL is missing. Use `browser_navigate` and `vision_analyze` when rendered GitHub or UI appearance is part of the request. Use `patch` for scoped edits and `write_file` for a deliberate new document. Invoke validators, link checks, Markdown parsers, tests, and repository commands through the `terminal` tool. Use `execute_code` for deterministic inventories, link extraction, and claim checks. Use `delegate_task` for bounded draft candidates only; workers cannot accept or publish. Use `skill_view` for related procedures, `memory` for stable documentation preferences, `cronjob` for scheduled doc audits, and `image_generate` or `text_to_speech` only when explicitly requested for documentation media. `text_to_speech` is not a substitute for written instructions.

## Quick Reference

```text
README filename: README.md
GitHub Markdown: GFM
Relative link syntax: `[text]` plus `(path/to/file.md)` in parentheses — example, not a live link
Anchor link: [text](#heading)
Fenced code block: ```language
Table separator: | --- |
Task list: - [ ] item / - [x] item
Docs hub: docs/README.md
Source extraction: read_file, search_files
Scoped edit: patch
New file: write_file
Validation execution: terminal
```

## Procedure

1. **Pin scope and audience.** Record the repository root, exact document paths, audience, language, desired tone, and whether the result is a draft or candidate. Keep publication and pushing outside the skill unless separately authorized.

2. **Build a source inventory.** Inspect the root README, `AGENTS.md`, `CLAUDE.md`, license, changelog, package/build manifests, dependency files, executable entrypoints, configuration schemas, examples, tests, CI workflows, and `docs/`. Record each claim’s source path. Use `search_files` to find commands, environment-variable names, ports, endpoints, feature flags, permissions, and TODOs; use `read_file` to inspect the surrounding context.

3. **Classify every statement.** Mark facts as `source`, `observed`, `inferred`, `planned`, `deprecated`, `unknown`, or `owner-required`. Only source-backed or freshly observed behavior may be written as present-tense capability. Label incomplete features, mocked paths, optional dependencies, platform limits, and external blockers honestly.

4. **Design the information architecture.** Put the shortest useful project explanation first, followed by audience-specific paths. A practical README order is: title, one-sentence purpose, status/caveat, links or badges, key capabilities, screenshots only when useful, prerequisites, installation, quick start, configuration, usage/examples, architecture, development, tests, deployment/operations, troubleshooting, contributing, security, license, and links to deeper docs. Move long reference material to topical files under `docs/` and link it from a docs hub.

5. **Write the opening contract.** State what the project is, who it serves, the supported scope, and the most important limitation. Do not describe a scaffold as production-ready, a source-present feature as deployed, or a planned integration as available. Keep marketing language subordinate to verifiable product behavior.

6. **Write prerequisites and setup from real manifests.** List exact supported runtimes, package managers, services, operating systems, environment-variable names, ports, and required credentials by name only. Use placeholders such as `<tenant-id>` or `${DATABASE_URL}` where appropriate. Never copy values from `.env`, shell history, logs, private URLs, signed URLs, or credential stores.

7. **Write copy-paste-safe commands.** Derive commands from package scripts, Makefiles, Gradle tasks, Cargo metadata, Python entrypoints, container files, CI workflows, or operator runbooks. Preserve required working directories and ordering. Explain destructive or external commands as owner-authorized examples and do not execute them merely because they appear in documentation.

8. **Use GFM deliberately.** Use ATX headings with unique, concise labels; fenced code blocks with a language identifier; tables for stable comparisons; task lists for status checklists; blockquotes for cautions; and relative links for repository-local documents. Keep table cells short and avoid hiding essential instructions in hover text. Escape literal Markdown characters when the rendered meaning matters.

9. **Make links navigable.** Prefer relative links for files in the same repository. Check that every local target exists, heading anchors are plausible, image paths are valid, and external links use the intended canonical URL. Avoid links to temporary artifacts, private local paths, secret-bearing URLs, or historical files that are no longer current. A docs hub should link to current pages and clearly isolate archives.

10. **Document configuration and operations.** For every documented key, record its exact name, type or shape when source-backed, default only when verified, required/optional status, effect, and safe example. Separate local development, test mode, staging, production, and owner-only operations. State health/readiness checks and failure behavior without claiming live proof from configuration alone.

11. **Document examples and troubleshooting from evidence.** Examples must match current signatures, paths, response shapes, and output. Troubleshooting entries should have symptom → likely evidence → safe check → bounded remedy → escalation. Do not recommend deleting worlds, databases, credentials, or user data without a separate authorized operations procedure and rollback plan.

12. **Preserve project boundaries.** Keep README edits focused. Do not rewrite source, generated files, licenses, changelogs, or unrelated docs merely to make a narrative fit. Preserve existing user edits, current links, security warnings, and honest “not implemented” messaging unless the source proves they are stale.

13. **Run deterministic QA.** Invoke through the `terminal` tool a Markdown parser or repository-provided documentation check when available. Otherwise run the single verification check below, plus the project’s relevant tests or build only when the requested claim depends on them. Inspect the rendered result with `browser_navigate` or `vision_analyze` when visual layout, badges, tables, images, or code wrapping matters.

14. **Read back and report.** Re-open each changed document with `read_file`, re-run link and claim checks, and report exact changed paths, source evidence, commands, warnings, unresolved claims, and publication status. A successful file write is not proof that the documentation is accurate or rendered correctly.

## Pitfalls

- GitHub renders GFM, not every Markdown dialect; test tables, task lists, alerts, footnotes, HTML, and autolinks in the actual target context.
- A README’s relative link is resolved from the README location; a link copied from `docs/README.md` may be wrong at repository root.
- Heading text changes can break inbound anchor links; preserve stable headings or document the intentional break.
- Fenced code blocks need the closing fence and should identify the language when syntax highlighting helps.
- Tables become unreadable when cells contain long commands, nested lists, or unescaped pipes; use a subsection instead.
- Badges and screenshots can be stale, inaccessible, or misleading; do not treat their presence as build, release, or uptime evidence.
- Commands copied from old docs may reference removed scripts, frozen release paths, mock fixtures, or unavailable tools; verify against current manifests and source.
- “Supported” must be scoped to a version, platform, loader, provider, or feature cell when compatibility is not universal.
- Do not expose secrets through example URLs, webhook signatures, tokens, private hostnames, logs, or copied environment files.
- Do not claim a deployment, release, publication, live endpoint, or user-path success from source presence, a green build, a worker report, or a screenshot alone.
- Archive historical documentation instead of silently presenting it as current guidance.
- When a source and README conflict, fix the README or flag the conflict; never invent a compromise value.

## Verification

Invoke through the `terminal` tool from the repository root; this single check proves that the requested README exists, parses as UTF-8, contains a level-one title, and has no broken repository-local Markdown links:

```text
python3 -c "from pathlib import Path; import re; r=Path('.'); p=r/'README.md'; t=p.read_text(encoding='utf-8'); assert t.lstrip().startswith('# '), 'missing level-one title'; links=re.findall(r'!?\\[[^]]*\\]\\(([^)#]+)(?:#[^)]+)?\\)', t); bad=[x for x in links if not re.match(r'^(?:https?|mailto):',x) and not (r/x).exists() and not Path(x).exists()]; assert not bad, 'broken local links: '+str(bad); print('PASS GitHub README documentation gate')"
```

This gate is necessary but not sufficient for source accuracy, rendered appearance, release readiness, or publication authority.

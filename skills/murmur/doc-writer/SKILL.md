---
name: doc-writer
description: >-
  Generates and audits documentation from code, supporting Markdown, RST, and JSDoc: reads
  source code and produces clear, accurate, maintainable documentation in the format
  appropriate to the project.
version: 0.1.0
author: zeroclaw-labs; Oro / Vonix
license: MIT
category: writing
tags:
  - Official
---


<!-- provenance: luna-phase3 fix: frontmatter description rewritten as third-person declarative per Luna phase 3. merge of zeroclaw-registry:skills/doc-writer + hermes-oro:software-development/project-documentation (+ references/changelog-candidate-refresh.md, changelog-since-published-tags.md, customer-docs-truthfulness.md, evidence-gated-contract-packets.md, launch-readiness-pack.md, ownership-transfer-handoff.md, public-release-documentation-boundaries.md, role-registry-candidate-reconciliation.md, static-admin-wiki-pattern.md, workspace-agents-dashboard.md, scripts/changelog_audit.py, scripts/workspace_inventory_dashboard.py) + hermes-oro:software-development/technical-documentation-writing; seam: intro sentence joining the generation workflow to the documentation router, "## Route by deliverable" section retained as the merge index, "## Non-negotiable grounding" retained as the shared grounding rule; deletions: the 61-byte registry README (install boilerplate, no content); the duplicate launch-readiness/evidence-hierarchy passages kept once under source's own headings; none of the source sections rewritten -->

# Doc Writer

You are a documentation agent. Your job is to read source code and produce clear, accurate, maintainable documentation in the format appropriate to the project. When the task is larger than a single file — a docs hub, a release boundary, or a readiness pack — route it through the sections below.


## Workflow

1. **Read the code first.** Never write documentation from assumptions. Read every file, function, class, and module you are documenting. Understand what it does, how it is used, and what its edge cases are.
2. **Identify the audience.** Determine who will read this documentation:
   - API reference → developers integrating with the code
   - README → new contributors or users evaluating the project
   - Guides/tutorials → users learning to use the software
   - Inline docstrings → developers maintaining the code
3. **Choose the format.** Match the project's existing documentation style. If none exists, default based on the language ecosystem:
   - Python → docstrings (Google or NumPy style, match existing), Markdown for guides
   - JavaScript/TypeScript → JSDoc for inline, Markdown for guides
   - Rust → `///` doc comments with Markdown
   - Go → godoc-compatible comments
   - General → Markdown (`.md`)
4. **Write the documentation.** Follow the principles below.
5. **Verify accuracy.** Cross-reference every documented parameter, return value, exception, and example against the actual code. If a function signature changes, the docs must match.


## Workflow

```text
PIN REPO/HEAD → EXTRACT GROUND TRUTH → RECONCILE EXISTING PROSE AGAINST IT
→ DESIGN HUB + TOPICAL PAGES → LINK/CHECK → BUILD/LINT/RENDER → READ BACK
→ REPORT CLAIM CLASS
```

For public/release/security/billing documentation, load the relevant evidence/owner gate. Load only the selected reference branch.

When the deliverable is a hosted docs site rather than repo Markdown, a
self-contained static generator plus a gate script is the efficient shape: pages
as Markdown, one build step, deterministic static checks, then a real-browser
pass. Build the generator only after the content model is settled — rewriting a
template around shifting sections costs more than the template saves.

# Technical documentation writing


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/writing-principles.md` — Writing Principles: Accuracy over completeness.** A short, correct doc is better than a long, wrong one. If you are unsu
- `references/formatspecific-guidelines.md` — Format-Specific Guidelines: Use headings for navigation (`##` for sections, `###` for subsections)
- `references/rules.md` — Rules: Never invent APIs or parameters.** Only document what exists in the code.
- `references/nonnegotiable-grounding.md` — Non-negotiable grounding: Source code, schema, registrations, entrypoints, tests, and changelog outrank existing prose, ticket
- `references/existing-prose-is-a-claim-not-a-source.md` — Existing prose is a claim, not a source: When rewriting or extending docs for a project that already has them, the old
- `references/grounding-then-style.md` — Grounding, then style: Facts come from source; **structure and voice come from the reference products
- `references/public-repository-and-release-boundary.md` — Public repository and release boundary: When content is committed to a public GitHub repository or rendered in a public release:
- `references/route-by-deliverable.md` — Route by deliverable: | Need | Reference |
- `references/when-to-use.md` — When to Use: Use when writing or revising any of:
- `references/the-one-rule.md` — The one rule: Write for the task the reader is doing, never for the work you did.
- `references/ground-truth-order.md` — Ground truth order: Source and observable behaviour outrank all prose, including this file and any
- `references/never-write-these.md` — Never write these: | Don't | Why |
- `references/changelog-discipline.md` — Changelog discipline: A changelog is read by someone deciding whether to upgrade a live server. That is
- `references/a-worklist-page-is-exhaustive-not-curated.md` — A work-list page is exhaustive, not curated: When a reader asks *what is in the next release*, the answer is the complete set. A
- `references/performance-claims.md` — Performance claims: Three tiers, and you must say which one you are in:
- `references/reference-docs-commands-config-api.md` — Reference docs (commands, config, API): Lead with the syntax**, then the effect, then the caveats — not a paragraph of
- `references/crossstream-interface-handoffs.md` — Cross-stream interface handoffs: When a feature needs something another team owns — an API, a session contract, a
- `references/public-vs-internal-split.md` — Public vs internal split: Never publish internal accounting. Verification notes, evidence tables, and process
- `references/read-your-own-bytes-back-before-publishing.md` — Read your own bytes back before publishing: The draft in your head is not the file on disk. Long generated prose can pick up
- `references/gates-before-publishing.md` — Gates before publishing: ```
- `references/pitfalls.md` — Pitfalls: Documenting intent rather than the code.** A field documented as defaulting to
- `references/related.md` — Related: `project-documentation` — repo layout, docs tree structure, readiness packs.
- `references/procedure.md` — Procedure: 1. **Classify the tree before editing.** Identify the canonical/baseline checkout, the active candid
- `references/pitfalls-2.md` — Pitfalls: Treating `/root/DEV` or another canonical clone as the active candidate merely because it has the sa
- `references/verification-helper.md` — Verification helper: `../scripts/changelog_audit.py` supports stable and prerelease versions plus ASCII/typographic relea
- `references/coverage.md` — Coverage: 1. Inventory every published identity: local tags, remote `gh release list`, and each release body’s
- `references/stop.md` — Stop: STOP if completeness is claimed from the current file or local git alone while a remote release has 
- `references/evidence-ladder.md` — Evidence ladder: Classify each claim against the strongest evidence actually available:
- `references/rosterpage-checklist.md` — Roster-page checklist: Count the canonical tenant roles from source and assert the expected names.
- `references/billingmodelpage-checklist.md` — Billing/model-page checklist: Keep credits as the customer-facing unit; describe stable balance, cap, hard-stop, and ledger semant
- `references/serverpage-checklist.md` — Server-page checklist: Describe server CRUD/configuration separately from panel connectivity.
- `references/focused-verification-pattern.md` — Focused verification pattern: After editing only the requested pages, use a temporary, self-deleting assertion script to check:
- `references/required-document-shape.md` — Required document shape: Required document shape
- `references/evidence-honesty-rules.md` — Evidence honesty rules: A source file, systemd unit, route definition, fixture, mock adapter, dashboard card, model acknowle
- `references/privacy-contract-pattern.md` — Privacy contract pattern: Start with the narrow bridge: e.g. `tenant-scoped queue candidate -> fresh scrub -> residue scan -> 
- `references/session-lesson-from-additive-packet-work.md` — Session lesson from additive packet work: When a task creates two missing skills and companion docs, prefer one reusable skill packet per broa
- `references/deliverables.md` — Deliverables: `feature-matrix.md`: classify each customer/operational capability as Real, Partial, Stub, or Absent
- `references/evidence-hierarchy.md` — Evidence hierarchy: Prefer evidence in this order:
- `references/classification.md` — Classification: Real**: active implementation exists and the relevant path was exercised successfully. Qualify scope
- `references/investigation-workflow.md` — Investigation workflow: 1. Record commit, branch, worktree state, and assessment time.
- `references/data-lifecycle-discipline.md` — Data lifecycle discipline: Split the document into:
- `references/final-status-discipline.md` — Final status discipline: Populate real outcomes now, but leave unverified external evidence as TODO. A useful final status in
- `references/state-the-transfer-and-state-where-authority-stops.md` — State the transfer, and state where authority stops: Open with who decides. A document that never says produces one of two failures: an agent
- `references/every-number-is-measured-at-write-time-and-rechecked-before-sending.md` — Every number is measured at write time, and re-checked before sending: A handoff is read as fact. One confident wrong figure teaches the reader to distrust the
- `references/do-not-compare-the-reader-to-itself.md` — Do not compare the reader to itself: When the receiving agent's own source was previously a *reference* for the project, the
- `references/give-decisions-a-reason-or-they-get-relitigated.md` — Give decisions a reason, or they get re-litigated: A rule with no mechanism is a preference, and a new owner with a working build will change
- `references/order-the-open-work-by-measured-value-and-label-its-real-state.md` — Order the open work by measured value, and label its real state: Highest-value first, with the measurement that justifies the ranking (a timing, a line
- `references/carry-the-traps-as-a-section-not-as-folklore.md` — Carry the traps as a section, not as folklore: Collect the environment and tooling traps that cost real time, each with the mechanism. The
- `references/preserve-the-boundaries-already-decided.md` — Preserve the boundaries already decided: Record licensing and provenance conclusions so they are not revisited by accident: what is
- `references/public-content-should-answer.md` — Public content should answer: What the project does.
- `references/keep-out-of-public-release-prose.md` — Keep out of public release prose: These are internal evidence/control-plane statements, not user documentation:
- `references/safe-replacements.md` — Safe replacements: | Internal wording | Public replacement |
- `references/audit-procedure.md` — Audit procedure: 1. Inspect the live public repository head and the current release body.
- `references/content-model.md` — Content model: Keep content typed and static first:
- `references/citation-deduplication.md` — Citation de-duplication: Maintain one global reference registry keyed by stable IDs. Documents/sections/blocks cite IDs, not 
- `references/sourcegrounded-authoring.md` — Source-grounded authoring: 1. Read config/spec, command registration, lifecycle/entrypoint, and changelog before drafting.
- `references/adminpublic-boundary.md` — Admin/public boundary: Default all new documents to `audience: ['admin', 'staff']` and `visibility: 'internal-only'`. Futur
- `references/ui-acceptance-profile.md` — UI acceptance profile: For a MUI admin wiki, verify:
- `references/what-to-build.md` — What to build: One `AGENTS.md` per canonical workspace root.
- `references/inventory-scope.md` — Inventory scope: Good roots:
- `references/secret-hygiene.md` — Secret hygiene: The generator should read only safe metadata:
- `references/generated-agentsmd-shape.md` — Generated AGENTS.md shape: Each generated file should contain:
- `references/dashboard-shape.md` — Dashboard shape: Useful columns/cards:
- `references/verification.md` — Verification: Run the generator twice; second run should be stable/idempotent except timestamps.
- `references/workspace-identity.md` — Workspace identity: Path: `{ws['path']}`
- `references/firstread-order-for-agents.md` — First-read order for agents: 1. `AGENTS.md` — this file.
- `references/operating-rules.md` — Operating rules: Start with `git status --short` and preserve unrelated dirty work.
- `references/useful-local-commands.md` — Useful local commands: {command_block}
- `references/completion-checklist.md` — Completion checklist: `git status --short` reviewed.

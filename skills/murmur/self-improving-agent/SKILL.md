---
name: self-improving-agent
description: >-
  Evaluates agent outputs against defined criteria, diagnoses root causes, and
  iterates on prompts with scored before/after evidence; also designs and
  operates self-maintaining multi-tenant SaaS control loops — health checks,
  bounded autonomous repair candidates, privacy-safe shared learning, metered
  effectors, leases, rollback, and verification gates.
license: MIT
author: community, Hermes
version: 0.1.0
category: agents
tags:
  - Community
  - Experimental
  - SaaS
  - Autonomy
  - Health
  - Maintenance
  - Tenancy
---


<!-- provenance: merge of zeroclaw-registry:skills/self-improving-agent (+ its README) + hermes-oro:autonomous-ai-agents/self-maintaining-saas-agents; seam: the page title, the "What each part of this skill is for", "How the parts fit: the improvement loops", and "Source heading index" sections are new join text, and each source is introduced by its own part heading plus a one-line seam sentence (the zeroClaw `# Self-Improving Agent` title is kept verbatim as the first heading of Part A; the Hermes `# Agentic Self-Maintaining SaaS Platforms` title is kept verbatim as the first heading of Part B); deletions: the zeroClaw README (`# self-improving-agent` + the `zeroclaw skills install self-improving-agent` block) is install boilerplate whose install command is folded into the part index line instead of kept as a separate section; no other content deduplicated — the two sources cover different loops (prompt evaluation/iteration vs. platform self-maintenance) and share no repeated passages; source conflict: none detected (no contradictory behavioural claims; the union constraint is that Part A's prompt-iteration licence is bounded by Part B's rule that self-improvement is never authority to self-modify); secrets: none found. -->

# Self-Improving Agent

Union skill: improving an agent's own prompts from measured evidence, and running an agentic service that maintains itself without silently changing its own authority. Source: zeroclaw-registry:skills/self-improving-agent (evaluation scoring, prompt iteration, safety rules) and hermes-oro:autonomous-ai-agents/self-maintaining-saas-agents (control loops, tenant isolation, leases, metering, privacy-safe learning, industry overlays, verification).

What each part of this skill is for:

- **Improving one prompt against tasks** (evaluate, diagnose, rewrite, re-score, keep a changelog): use Part A.
- **Designing or auditing a self-maintaining service** (health checks, reapers, autonomous repair candidates, tenant learning, billing loops, rollout rings): use Part B.
- **Combine them** when an agent is both prompted and deployed: Part A governs the prompt artifact, Part B governs the deployed loop that carries it — a prompt change that lands in production is a candidate change under Part B step 7, and Part A's "never auto-apply prompt changes" is the same rule as Part B's "never allow a worker to accept its own lineage".
- **Install via the ZeroClaw registry:** `zeroclaw skills install self-improving-agent`.


## Core Capabilities

1. **Evaluate** — Score agent outputs against defined criteria.
2. **Diagnose** — Identify why an agent underperformed on specific tasks.
3. **Iterate** — Propose prompt modifications to address diagnosed weaknesses.
4. **Test** — Run the modified prompt against the same tasks to measure improvement.
5. **Report** — Document what changed, why, and the measured impact.


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/source-heading-index.md` — Source heading index: The sources use they own heading hierarchies; this index says which source each heading in the body 
- `references/how-the-parts-fit-the-improvement-loops.md` — How the parts fit: the improvement loops: Both sources describe the same control-loop skeleton at different scopes. Part A's loop is per promp
- `references/evaluation-workflow.md` — Evaluation Workflow: 1. **Define the task and criteria.** Before evaluating, establish:
- `references/scoring-framework.md` — Scoring Framework: Rate each criterion 1-5:
- `references/prompt-iteration.md` — Prompt Iteration: When a weakness is diagnosed as a prompt issue:
- `references/output-format.md` — Output Format: ```
- `references/safety-rules.md` — Safety Rules: Never auto-apply prompt changes.** Always present changes to the user for review before applying.
- `references/when-to-use.md` — When to Use: “Design a self-maintaining agentic SaaS.”
- `references/prerequisites.md` — Prerequisites: Product boundary: tenant-owned agents versus platform-owned services.
- `references/how-to-run.md` — How to Run: Use `read_file`, `search_files`, and `write_file` to inventory and author files; use `patch` for tar
- `references/quick-reference.md` — Quick Reference: ```text
- `references/procedure.md` — Procedure: 1. **Define the maintenance contract.** State what the platform may observe, propose, mutate, repair
- `references/industrygrade-overlay.md` — Industry-Grade Overlay: Use these primary sources as review anchors; they guide controls but do not replace repository-speci
- `references/pitfalls.md` — Pitfalls: “Self-maintaining” is not permission for self-modifying authority, unrestricted shell access, silent
- `references/verification.md` — Verification: Run a source- and contract-level check through the `terminal` tool:

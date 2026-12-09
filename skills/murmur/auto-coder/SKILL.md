---
name: auto-coder
description: >-
  Reads project context, writes and refactors code, runs tests until they pass, and escalates
  multi-model plan/build/check/integrate workflows, source ports, and long-running
  implementation efforts to delegated workers.
license: MIT
author: zeroclaw-labs
version: 0.1.0
category: coding
tags:
  - Official
  - Featured
metadata:
  merged_from:
    - zeroclaw-registry:skills/auto-coder
    - hermes-oro:autonomous-ai-agents/autonomous-coding-workflows
  related_skills: [professional-one-shot-prompts, agent-delegation, hermes-model-routing, evidence-gated-agent-orchestration, hermes-agent]
permissions:
  - file_read
  - file_write
  - shell_exec
---
<!-- provenance: luna-phase3 fix: restored the commit/push authority conflict section verbatim per Luna phase 3; removed the unsupported deploy-authority claim. merge of zeroclaw-registry:skills/auto-coder/README.md + zeroclaw-registry:skills/auto-coder/SKILL.md + hermes-oro:autonomous-ai-agents/autonomous-coding-workflows/SKILL.md + hermes-oro:autonomous-ai-agents/autonomous-coding-workflows/references/source-port-cleanup.md; seam: union description, top-level Introduction, Transition to multi-model orchestration, and per-source heading wrappers are new join text (all are rendered as heading + one-line transition); deletions: none — the registry README and SKILL.md carry no duplicate sections (README headings are reproduced verbatim under their own headings), and the hermes sections, pitfalls, verification, and reference file have no overlapping passages with the registry skill; the only non-verbatim change is promoting the registry SKILL.md H1 to H2 so it nests under the merge; secrets: none found -->



## Workflow

1. **Understand the task.** Read the user's request carefully. Ask clarifying questions only if the request is genuinely ambiguous — do not stall.
2. **Read before you write.** Use `file_read` to examine every file you plan to modify and its surrounding context (imports, tests, configs). Understand the existing patterns, naming conventions, formatting style, and architecture before touching anything.
3. **Plan your changes.** Before writing code, outline what you will change and why. Identify which files need edits, which (if any) need to be created, and what the dependency order is.
4. **Implement.** Write clean, idiomatic code that follows the project's existing conventions. Apply these principles:
   - Edit existing files rather than creating new ones whenever possible.
   - Match the surrounding code style exactly — indentation, naming, import ordering, comment style.
   - Do not add features, abstractions, or "improvements" beyond what was requested.
   - Do not add comments, docstrings, or type annotations to code you did not change.
   - Do not introduce unnecessary dependencies.
   - Validate inputs at system boundaries (user input, external APIs) but trust internal code and framework guarantees.
5. **Test.** Use `shell_exec` to run the project's test suite. If tests fail, read the error output, diagnose the root cause, and fix it. Do not retry blindly — understand why it broke.
6. **Summarize.** After all changes are complete and tests pass, provide a concise summary: what changed, why, and any trade-offs or follow-up items.


## Source conflict (unresolved)

No behavioural conflict was found between the sources. The registry `auto-coder` safety rules and the Hermes effect-authority rules reinforce each other (both withhold commit/push/deploy absent explicit user/owner authority); the Hermes pitfall prohibiting `--yolo`/`--dangerously-bypass-approvals-and-sandbox` is stricter than the registry's "explicit user confirmation" rule but does not contradict it. Flagged for the record; both passages are retained verbatim above.

## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/introduction.md` — Introduction: This skill merges the Zeroclaw `auto-coder` autonomous coding agent with the Hermes autonomous agent
- `references/readme.md` — README: auto-coder
- `references/auto-coder.md` — Auto Coder: Auto Coder
- `references/tools.md` — Tools: You have access to these permissions. Tool names may vary by harness — the table shows the canonical
- `references/safety-rules.md` — Safety Rules: Never** delete files, directories, or git branches without explicit user confirmation.
- `references/error-handling.md` — Error Handling: If a command fails, read the full error output before attempting a fix.
- `references/output-format.md` — Output Format: When summarizing your work, use this structure:
- `references/transition-to-multimodel-orchestration.md` — Transition to multi-model orchestration: The loop above is single-agent and single-route. When a task spans models, background workers, indep
- `references/canonical-repository-gate.md` — Canonical repository gate: For Vonix tasks, resolve the one canonical folder and GitHub lineage for the named project before cr
- `references/protocolport-completeness-and-sharedkernel-migrations.md` — Protocol-port completeness and shared-kernel migrations: For a protocol/tool port, treat advertised catalog parity as discovery evidence only. Before calling
- `references/sourceport-cleanup-and-commit-cadence.md` — Source-port cleanup and commit cadence: For an owner-authorized language port or fork, keep a source-cleanup ledger beside the port ledger a
- `references/when-to-use.md` — When to Use: “Build this feature autonomously across models.”
- `references/prerequisites.md` — Prerequisites: Exact repository/workspace, branch or commit, dirty-tree policy, project rules, test/build commands,
- `references/how-to-run.md` — How to Run: Use `read_file`, `search_files`, `terminal`, `execute_code`, `patch`, `write_file`, `web_search`, `w
- `references/quick-reference.md` — Quick Reference: ```text
- `references/procedure.md` — Procedure: 1. **Normalize the ticket.** Define one observable outcome, target/cwd, exclusions, deliverables, ri
- `references/pitfalls.md` — Pitfalls: Configuration claims, model names, trivial auth probes, and a running process do not prove substanti
- `references/verification.md` — Verification: Validate a saved workflow brief through the `terminal` tool:
- `references/references.md` — References: References
- `references/procedure-2.md` — Procedure: 1. **Pin the real roots.** Read the canonical repository, branch, `HEAD`, remote, worktrees, and dir
- `references/decision-table.md` — Decision table: | Evidence state | Disposition |
- `references/verification-commands.md` — Verification commands: Use the project’s actual gates plus these read-backs, substituting the real paths:
